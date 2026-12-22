/**
 * Pure 5D cosine & shared-picks helpers for comparing two watchlists side-by-side.
 */

const ASPECT_KEYS = ['plot', 'animation', 'sound', 'characters', 'pacing'];

/**
 * Extracts a numeric aspect score (supports plain number or { score } object).
 * @param {any} item
 * @param {string} key
 * @returns {number | null}
 */
export function getAspectScore(item, key) {
  const v = item?.aspects?.[key];
  if (v == null) return null;
  const n = Number(typeof v === 'object' ? v.score : v);
  return Number.isFinite(n) ? n : null;
}

/**
 * Builds a user's average 5D preference vector from titles rated >= 8.
 * @param {Array<any>} allItems
 * @param {Record<string, any>} entries
 * @returns {Array<number | null>}
 */
export function buildFiveDimProfile(allItems, entries) {
  const sums = [0, 0, 0, 0, 0];
  const cnts = [0, 0, 0, 0, 0];
  for (const it of allItems || []) {
    const e = entries?.[String(it.mal_id ?? it.id)];
    if (!e || e.status === 'Plan to Watch' || Number(e.score || 0) < 8) continue;
    ASPECT_KEYS.forEach((k, idx) => {
      const v = getAspectScore(it, k);
      if (v != null) {
        sums[idx] += v;
        cnts[idx] += 1;
      }
    });
  }
  return ASPECT_KEYS.map((_, idx) => (cnts[idx] > 0 ? sums[idx] / cnts[idx] : null));
}

/**
 * Computes centered 5D cosine similarity mapped to [0, 1] (0.5 neutral fallback).
 * @param {Array<number | null>} prof
 * @param {any} item
 * @returns {number}
 */
export function cosine5D(prof, item) {
  let dot = 0;
  let na = 0;
  let nb = 0;
  let used = 0;
  ASPECT_KEYS.forEach((k, idx) => {
    const p = prof?.[idx];
    const v = getAspectScore(item, k);
    if (p != null && v != null) {
      const pc = p - 7.0;
      const vc = v - 7.0;
      dot += pc * vc;
      na += pc * pc;
      nb += vc * vc;
      used += 1;
    }
  });
  if (used < 2 || na === 0 || nb === 0) return 0.5;
  return Math.max(0, Math.min(1, (dot / (Math.sqrt(na) * Math.sqrt(nb)) + 1) / 2));
}

/**
 * Computes taste overlap, shared favorites, disputes, and Top-10 unwatched shared picks.
 * @param {Array<any>} allItems
 * @param {{ entries: Record<string, any>, count?: number }} w1
 * @param {{ entries: Record<string, any>, count?: number }} w2
 * @param {number} [limit]
 */
export function computeSharedPicksFromLists(allItems, w1, w2, limit = 10) {
  const e1 = w1?.entries || {};
  const e2 = w2?.entries || {};
  const prof1 = buildFiveDimProfile(allItems, e1);
  const prof2 = buildFiveDimProfile(allItems, e2);
  /** @type {Array<{ it: any, s1: number, s2: number, diff: number }>} */
  const overlap = [];

  for (const it of allItems || []) {
    const mid = String(it.mal_id ?? it.id);
    const r1 = e1[mid];
    const r2 = e2[mid];
    if (r1 && r2 && Number(r1.score) >= 1 && Number(r2.score) >= 1) {
      overlap.push({
        it,
        s1: Number(r1.score),
        s2: Number(r2.score),
        diff: Math.abs(Number(r1.score) - Number(r2.score)),
      });
    }
  }

  const compatPct =
    overlap.length > 0
      ? Math.round(Math.max(0, 100 - (overlap.reduce((s, x) => s + x.diff, 0) / overlap.length) * 18))
      : null;
  const sharedFavs = [...overlap]
    .filter((x) => x.s1 >= 8 && x.s2 >= 8)
    .sort((x, y) => y.s1 + y.s2 - (x.s1 + x.s2))
    .slice(0, 5);
  const disputes = [...overlap]
    .sort((x, y) => y.diff - x.diff)
    .filter((x) => x.diff >= 2)
    .slice(0, 5);

  const picks = (allItems || [])
    .filter((it) => {
      const mid = String(it.mal_id ?? it.id);
      const s1 = e1[mid]?.status;
      const s2 = e2[mid]?.status;
      return (!s1 || s1 === 'Plan to Watch') && (!s2 || s2 === 'Plan to Watch');
    })
    .map((it) => {
      const c1 = cosine5D(prof1, it);
      const c2 = cosine5D(prof2, it);
      const cqi = Number(it.cqi_rank ?? it.cqi ?? 7.5);
      const joint = 0.35 * c1 + 0.35 * c2 + 0.3 * Math.max(0, Math.min(1, (cqi - 6.8) / 2.6));
      return { it, c1, c2, joint, matchPct: Math.round(Math.min(99, 52 + joint * 46)) };
    })
    .sort((x, y) => y.joint - x.joint)
    .slice(0, limit);

  return {
    count1: w1?.count ?? Object.keys(e1).length,
    count2: w2?.count ?? Object.keys(e2).length,
    overlapCount: overlap.length,
    compatPct,
    sharedFavs,
    disputes,
    picks,
  };
}
