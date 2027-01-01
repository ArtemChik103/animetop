/**
 * Browser-local MAL XML / watchlist shelf audit (zero server upload).
 * Mirrors `scripts/animetop_mcp.py audit`: E-W taste lean, biggest rev_adj
 * impacts on watched titles, mean user-minus-CQI calibration, and unwatched gems.
 */

/**
 * @param {Array<any>} catalog
 * @param {Record<string, { status?: string, score?: number }>} entries
 * @param {number} [limit]
 */
export function computeMalShelfAudit(catalog, entries, limit = 6) {
  if (!Array.isArray(catalog) || !entries || typeof entries !== 'object') {
    return null;
  }
  const byId = new Map();
  for (const it of catalog) {
    const mid = String(it?.mal_id ?? it?.id ?? '');
    if (mid) byId.set(mid, it);
  }

  const watchedIds = new Set();
  /** @type {Array<number>} */
  const ewDiffs = [];
  /** @type {Array<number>} */
  const userMinusCqi = [];
  /** @type {Map<string, number>} */
  const genreCounts = new Map();
  /** @type {Array<any>} */
  const revImpacts = [];

  for (const [mid, info] of Object.entries(entries)) {
    const st = String(info?.status || '');
    if (st && st !== 'Plan to Watch') watchedIds.add(String(mid));
    const it = byId.get(String(mid));
    if (!it || st === 'Plan to Watch') continue;

    const genres = Array.isArray(it.genres) ? it.genres : (it.primary_genre ? [it.primary_genre] : []);
    for (const g of genres) {
      if (g) genreCounts.set(g, (genreCounts.get(g) || 0) + 1);
    }
    const ze = it.cultural?.z_east ?? it.z_east;
    const zw = it.cultural?.z_west ?? it.z_west;
    if (ze != null && zw != null) ewDiffs.push(Number(ze) - Number(zw));

    const cqi = Number(it.cqi_rank ?? it.cqi ?? 0);
    const uScore = Number(info?.score || 0);
    if (uScore >= 1 && cqi > 0) userMinusCqi.push(uScore - cqi);

    const ra = Number(it.rev_adj ?? 0);
    if (Number.isFinite(ra) && Math.abs(ra) >= 0.05) {
      revImpacts.push({
        id: it.id ?? mid,
        mal_id: mid,
        en: String(it.en || mid),
        year: it.year,
        cqi_rank: Number(cqi.toFixed(3)),
        rev_adj: Number(ra.toFixed(3)),
        cqi_no_rev_adj: Number((cqi - ra).toFixed(3)),
        raw: it,
      });
    }
  }

  if (watchedIds.size === 0) return null;

  const topGenres = [...genreCounts.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, 3)
    .map(([g]) => g);

  revImpacts.sort((a, b) => Math.abs(b.rev_adj) - Math.abs(a.rev_adj));

  const unwatchedGems = catalog
    .filter((it) => {
      const mid = String(it?.mal_id ?? it?.id ?? '');
      if (watchedIds.has(mid) || !it?.is_hidden_gem) return false;
      if (topGenres.length === 0) return true;
      const gs = Array.isArray(it.genres) ? it.genres : [];
      return gs.some((/** @type {string} */ g) => topGenres.includes(g));
    })
    .sort((a, b) => Number(b.cqi_rank ?? b.cqi ?? 0) - Number(a.cqi_rank ?? a.cqi ?? 0))
    .slice(0, limit);

  const avgEw = ewDiffs.length > 0 ? Number((ewDiffs.reduce((s, v) => s + v, 0) / ewDiffs.length).toFixed(3)) : null;
  const meanUserDelta = userMinusCqi.length > 0
    ? Number((userMinusCqi.reduce((s, v) => s + v, 0) / userMinusCqi.length).toFixed(3))
    : null;
  const leanKey = avgEw == null ? 'unknown' : avgEw > 0.1 ? 'east' : avgEw < -0.1 ? 'west' : 'balanced';

  return {
    watchedCount: watchedIds.size,
    matchedCount: ewDiffs.length || revImpacts.length || userMinusCqi.length,
    avgEw,
    leanKey,
    meanUserDelta,
    topGenres,
    revImpacts: revImpacts.slice(0, limit),
    unwatchedGems,
  };
}
