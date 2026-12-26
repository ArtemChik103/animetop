import fs from 'node:fs';
import path from 'node:path';

interface SimEntry {
  cid: string;
  item: any;
  c0: number;
  c1: number;
  c2: number;
  c3: number;
  c4: number;
  norm: number;
  genres: Uint32Array;
  genreCount: number;
  enLower: string;
  cqiBoost: number;
}

interface SimCache {
  entries: SimEntry[];
  byCid: Map<string, SimEntry>;
  top6: Map<string, Array<any>>;
  genreIdx: Map<string, number>;
  words: number;
}

function popcount32(v: number): number {
  let x = v >>> 0;
  x -= (x >>> 1) & 0x55555555;
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  x = (x + (x >>> 4)) & 0x0f0f0f0f;
  return (Math.imul(x, 0x01010101) >>> 24) | 0;
}

function buildSimCache(): SimCache {
  const catalogPath = path.resolve('public/data/catalog_index.json');
  if (!fs.existsSync(catalogPath)) {
    return { entries: [], byCid: new Map(), top6: new Map(), genreIdx: new Map(), words: 1 };
  }
  const allItems: Array<any> = JSON.parse(fs.readFileSync(catalogPath, 'utf-8'));
  const genreIdx = new Map<string, number>();
  for (const c of allItems) {
    for (const g of c.genres || []) {
      if (!genreIdx.has(g)) genreIdx.set(g, genreIdx.size);
    }
  }
  const words = Math.max(1, Math.ceil(genreIdx.size / 32));
  const dims = ['plot', 'animation', 'sound', 'characters', 'pacing'];
  const entries: SimEntry[] = [];
  const byCid = new Map<string, SimEntry>();

  for (const c of allItems) {
    const cid = String(c.mal_id || c.id || '');
    if (!cid) continue;
    let c0 = 0, c1 = 0, c2 = 0, c3 = 0, c4 = 0, norm = 0;
    const asp = c?.aspects;
    if (asp) {
      const vals = dims.map((k) => asp[k]);
      const valid = vals.filter((v: any) => v != null && Number.isFinite(Number(v)));
      if (valid.length >= 3) {
        const avg = valid.reduce((a: number, b: number) => a + Number(b), 0) / valid.length;
        const v0 = vals[0] != null && Number.isFinite(Number(vals[0])) ? Number(vals[0]) : avg;
        const v1 = vals[1] != null && Number.isFinite(Number(vals[1])) ? Number(vals[1]) : avg;
        const v2 = vals[2] != null && Number.isFinite(Number(vals[2])) ? Number(vals[2]) : avg;
        const v3 = vals[3] != null && Number.isFinite(Number(vals[3])) ? Number(vals[3]) : avg;
        const v4 = vals[4] != null && Number.isFinite(Number(vals[4])) ? Number(vals[4]) : avg;
        const mean = (v0 + v1 + v2 + v3 + v4) * 0.2;
        c0 = v0 - mean; c1 = v1 - mean; c2 = v2 - mean; c3 = v3 - mean; c4 = v4 - mean;
        norm = Math.sqrt(c0 * c0 + c1 * c1 + c2 * c2 + c3 * c3 + c4 * c4);
      }
    }
    const genres = new Uint32Array(words);
    let genreCount = 0;
    for (const g of new Set<string>(c.genres || [])) {
      const gi = genreIdx.get(g);
      if (gi != null) {
        genres[gi >>> 5] |= 1 << (gi & 31);
        genreCount++;
      }
    }
    const ent: SimEntry = {
      cid,
      item: c,
      c0, c1, c2, c3, c4,
      norm,
      genres,
      genreCount,
      enLower: String(c.en || '').toLowerCase(),
      cqiBoost: (Number(c.cqi_rank ?? c.cqi ?? 7.5) - 7.5) * 0.08,
    };
    entries.push(ent);
    byCid.set(cid, ent);
  }
  return { entries, byCid, top6: new Map(), genreIdx, words };
}

/**
 * Returns top-6 similar titles by 5D aspect cosine + genre Jaccard + LLM hints.
 * Bitmask genre overlap + flat 5D scalars + shared globalThis RU/EN cache.
 */
export function getSimilarTitles(mid: string, anime: any): Array<any> {
  const g = globalThis as any;
  if (!g.__animeSimCacheV2) {
    try {
      g.__animeSimCacheV2 = buildSimCache();
    } catch {
      g.__animeSimCacheV2 = { entries: [], byCid: new Map(), top6: new Map(), genreIdx: new Map(), words: 1 };
    }
  }
  const cache: SimCache = g.__animeSimCacheV2;
  if (!cache.entries.length) return [];
  const memo = cache.top6.get(mid);
  if (memo) return memo;

  const selfEnt = cache.byCid.get(mid);
  const t0 = selfEnt ? selfEnt.c0 : 0;
  const t1 = selfEnt ? selfEnt.c1 : 0;
  const t2 = selfEnt ? selfEnt.c2 : 0;
  const t3 = selfEnt ? selfEnt.c3 : 0;
  const t4 = selfEnt ? selfEnt.c4 : 0;
  const tNorm = selfEnt ? selfEnt.norm : 0;
  let tGenres = selfEnt ? selfEnt.genres : new Uint32Array(cache.words);
  let tGenreCount = selfEnt ? selfEnt.genreCount : 0;
  if (!selfEnt && Array.isArray(anime?.genres)) {
    tGenres = new Uint32Array(cache.words);
    for (const gn of new Set<string>(anime.genres)) {
      const gi = cache.genreIdx.get(gn);
      if (gi != null) {
        tGenres[gi >>> 5] |= 1 << (gi & 31);
        tGenreCount++;
      }
    }
  }
  const hasHints = Array.isArray(anime?.similar_to) && anime.similar_to.length > 0;
  const tHints = hasHints ? new Set<string>(anime.similar_to.map((s: string) => String(s).toLowerCase())) : null;
  const { entries, words } = cache;

  // Keep only top-6 inline without allocating/sorting thousands of candidate objects
  const topE: Array<SimEntry | null> = [null, null, null, null, null, null];
  const topS: Float64Array = new Float64Array(6).fill(-1);

  for (let i = 0; i < entries.length; i++) {
    const e = entries[i];
    if (e.cid === mid) continue;
    let cos = 0;
    if (tNorm > 1e-4 && e.norm > 1e-4) {
      cos = (e.c0 * t0 + e.c1 * t1 + e.c2 * t2 + e.c3 * t3 + e.c4 * t4) / (e.norm * tNorm);
    }
    let overlap = 0;
    if (words === 1) {
      overlap = popcount32(e.genres[0] & tGenres[0]);
    } else {
      for (let w = 0; w < words; w++) {
        overlap += popcount32(e.genres[w] & tGenres[w]);
      }
    }
    const union = tGenreCount + e.genreCount - overlap || 1;
    const jaccard = overlap / union;
    const llmHit = tHints && tHints.has(e.enLower) ? 0.45 : 0;
    const total = 0.5 * (cos > 0 ? cos : 0) + 0.4 * jaccard + llmHit + e.cqiBoost;
    if (total <= 0.25 || total <= topS[5]) continue;
    let pos = 5;
    while (pos > 0 && total > topS[pos - 1]) {
      topS[pos] = topS[pos - 1];
      topE[pos] = topE[pos - 1];
      pos--;
    }
    topS[pos] = total;
    topE[pos] = e;
  }

  const out: Array<any> = [];
  for (let k = 0; k < 6; k++) {
    const ent = topE[k];
    if (!ent) break;
    const sim = topS[k];
    out.push({
      ...ent.item,
      _matchPct: Math.max(55, Math.min(98, Math.round(52 + sim * 45))),
      _sim: sim,
    });
  }
  cache.top6.set(mid, out);
  return out;
}
