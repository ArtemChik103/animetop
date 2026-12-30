/**
 * Cached server-side helpers for AnimeDetailPage.astro (build-time only).
 * Avoids re-reading JSON catalogs across 7,600+ static RU/EN anime detail pages.
 */
import fs from 'node:fs';
import path from 'node:path';

export interface DecayInfo {
  drift: number;
  band: string;
}

export interface StudioAdaptInfo {
  n: number;
  uplift: number;
  name: string;
}

export interface StaffEntry {
  directors?: string[];
  composers?: string[];
  writers?: string[];
}

export function slugifyCreator(name: string): string {
  return String(name || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

const g = globalThis as Record<string, any>;

export function getAnimeVerLabel(): string {
  if (!g.__animetopVerLabel) {
    const pkgP = path.resolve('package.json');
    const rawV = fs.existsSync(pkgP)
      ? String(JSON.parse(fs.readFileSync(pkgP, 'utf-8')).version || '1.53.0')
      : '1.53.0';
    g.__animetopVerLabel = `v${rawV.split('.').slice(0, 2).join('.')}`;
  }
  return g.__animetopVerLabel as string;
}

function ensureReadingCaches(): void {
  if (g.__readingSourceByMal) return;
  const mp = new Map<string, any>();
  const rPath = path.resolve('public/data/reading_catalog.json');
  let allItems: Array<any> = [];
  if (fs.existsSync(rPath)) {
    try {
      const rArr = JSON.parse(fs.readFileSync(rPath, 'utf-8'));
      if (Array.isArray(rArr)) {
        allItems = rArr;
        for (const r of rArr) {
          const am = String(r?.anime_adaptation?.mal_id || '');
          if (am && (!mp.has(am) || Number(r.cqi_rank ?? 0) > Number(mp.get(am).cqi_rank ?? 0))) {
            mp.set(am, r);
          }
        }
      }
    } catch {
      // ignore missing/invalid reading catalog
    }
  }
  g.__readingSourceByMal = mp;
  g.__readingAllItems = allItems;
}

export function getSourceWorkForAnime(mid: string): any | null {
  ensureReadingCaches();
  return (g.__readingSourceByMal as Map<string, any>).get(mid) || null;
}

export function getReadNextPicks(sourceWork: any | null, animeGenres: string[]): Array<any> {
  ensureReadingCaches();
  const aGenres = new Set<string>(animeGenres);
  return ((g.__readingAllItems as Array<any>) || [])
    .filter((r) => (!sourceWork || String(r.id) !== String(sourceWork.id)) && (r.genres || []).some((gn: string) => aGenres.has(gn)))
    .map((r) => ({
      r,
      sc:
        (r.genres || []).filter((gn: string) => aGenres.has(gn)).length * 2 +
        Number(r.cqi_rank ?? 0) * 0.25 +
        (r.anime_adaptation ? 0 : 0.4),
    }))
    .sort((a, b) => b.sc - a.sc)
    .slice(0, 3)
    .map((x) => x.r);
}

export function getDecayInfo(mid: string): DecayInfo | null {
  if (!g.__decayByMal) {
    const dp = path.resolve('public/data/rating_decay_report.json');
    g.__decayByMal = fs.existsSync(dp) ? JSON.parse(fs.readFileSync(dp, 'utf-8')).by_mal_id || {} : {};
  }
  return (g.__decayByMal as Record<string, DecayInfo>)[mid] || null;
}

export function getStudioAdaptInfo(studioName: string): StudioAdaptInfo | null {
  if (!g.__studioAdaptByKey) {
    const sp2 = path.resolve('public/data/studio_adaptation_index.json');
    const sMap: Record<string, StudioAdaptInfo> = {};
    if (fs.existsSync(sp2)) {
      const sDoc = JSON.parse(fs.readFileSync(sp2, 'utf-8'));
      for (const row of sDoc.studios_franchise_dedup || sDoc.studios || []) {
        sMap[String(row.name || '').toLowerCase()] = {
          n: Number(row.n || 0),
          uplift: Number(row.eb_uplift_vs_avg || 0),
          name: String(row.name || ''),
        };
      }
    }
    g.__studioAdaptByKey = sMap;
  }
  return (g.__studioAdaptByKey as Record<string, StudioAdaptInfo>)[String(studioName || '').trim().toLowerCase()] || null;
}

export function getStaffAndCreatorSlugs(): { staffMap: Record<string, StaffEntry>; validCreatorSlugs: Set<string> } {
  if (!g.__staffCache) {
    const sp = path.resolve('data/anilist_staff_cache.json');
    g.__staffCache = fs.existsSync(sp) ? JSON.parse(fs.readFileSync(sp, 'utf-8')) : {};
  }
  const staffMap = g.__staffCache as Record<string, StaffEntry>;
  if (!g.__creatorSlugs) {
    const catP = path.resolve('public/data/catalog_index.json');
    const catArr = fs.existsSync(catP) ? JSON.parse(fs.readFileSync(catP, 'utf-8')) : [];
    const valid = new Set<string>();
    for (const role of ['directors', 'composers', 'writers'] as const) {
      const counts = new Map<string, number[]>();
      for (const it of catArr) {
        const st = staffMap[String(it.mal_id || it.id || '')] || staffMap[String(it.id || '')];
        if (!st) continue;
        for (const nm of st[role] || []) {
          if (!counts.has(nm)) counts.set(nm, []);
          counts.get(nm)!.push(Number(it.cqi_rank ?? it.cqi ?? 0));
        }
      }
      Array.from(counts.entries())
        .filter(([, arr]) => arr.length >= 2)
        .map(([nm, arr]) => [nm, arr.reduce((a, b) => a + b, 0) / arr.length] as const)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 48)
        .forEach(([nm]) => valid.add(slugifyCreator(nm)));
    }
    g.__creatorSlugs = valid;
  }
  return { staffMap, validCreatorSlugs: g.__creatorSlugs as Set<string> };
}
