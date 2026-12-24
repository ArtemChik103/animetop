/**
 * Pure client-side cross-media recommender:
 * Builds a weighted genre+tag profile from the user's watched/highly-rated anime
 * (or defaults to high-CQI genre weights when watchlist is empty) and ranks
 * Reading Edition titles (manga, light novels, manhwa, manhua, web novels).
 */

/**
 * @param {Array<any>} animePool
 * @param {Record<string, any>} watchlistEntries
 * @param {Array<any>} readingItems
 * @param {{ unadaptedOnly?: boolean, category?: string, limit?: number }} [opts]
 */
export function recommendReadingFromAnimeDna(animePool, watchlistEntries, readingItems, opts = {}) {
  const unadaptedOnly = Boolean(opts.unadaptedOnly);
  const category = opts.category || 'all';
  const limit = opts.limit || 8;

  /** @type {Map<string, number>} */
  const genreW = new Map();
  /** @type {Map<string, number>} */
  const tagW = new Map();
  /** @type {Set<string>} */
  const watchedAnimeIds = new Set();

  let matchedAnime = 0;
  for (const a of animePool || []) {
    const mid = String(a.mal_id || a.id || '');
    const ev = watchlistEntries?.[mid];
    if (!ev || ev.status === 'Plan to Watch') continue;
    watchedAnimeIds.add(mid);
    const sc = Number(ev.score || 0);
    // Positive preference weight: strong boost for 8+, neutral 1.0 for unrated Completed/Watching
    const w = sc >= 9 ? 2.4 : sc >= 8 ? 1.6 : sc >= 7 ? 1.0 : sc > 0 ? 0.3 : 1.0;
    matchedAnime++;
    for (const g of a.genres || []) {
      const k = String(g).toLowerCase();
      genreW.set(k, (genreW.get(k) || 0) + w);
    }
    for (const t of a.tags_top || []) {
      const k = String(t).toLowerCase();
      tagW.set(k, (tagW.get(k) || 0) + w * 0.8);
    }
  }

  const personalized = matchedAnime >= 3;
  const maxG = Math.max(1, ...genreW.values());
  const maxT = Math.max(1, ...tagW.values());

  const scored = (readingItems || [])
    .filter((r) => category === 'all' || r.reading_category === category)
    .filter((r) => !unadaptedOnly || !r.anime_adaptation)
    .map((r) => {
      let gScore = 0;
      let tScore = 0;
      /** @type {string[]} */
      const reasons = [];
      if (personalized) {
        for (const g of r.genres || []) {
          const w = genreW.get(String(g).toLowerCase()) || 0;
          if (w > 0) {
            gScore += w / maxG;
            if (reasons.length < 2) reasons.push(String(g));
          }
        }
        for (const t of r.tags_top || []) {
          const w = tagW.get(String(t).toLowerCase()) || 0;
          if (w > 0) {
            tScore += w / maxT;
            if (reasons.length < 3) reasons.push(String(t));
          }
        }
      }
      const cqi = Number(r.cqi_rank ?? r.cqi ?? 7.5);
      const cqiNorm = Math.max(0, Math.min(1, (cqi - 6.8) / 2.6));
      // Slight bonus if the user already watched and enjoyed the anime adaptation
      const adaptMid = String(r.anime_adaptation?.mal_id || '');
      const adaptBonus = adaptMid && watchedAnimeIds.has(adaptMid) && Number(watchlistEntries?.[adaptMid]?.score || 0) >= 8 ? 0.35 : 0;
      const total = personalized
        ? 0.42 * Math.min(1.5, gScore / 1.8) + 0.30 * Math.min(1.2, tScore / 1.5) + 0.35 * cqiNorm + adaptBonus
        : cqiNorm;
      return {
        ...r,
        _recScore: Number(total.toFixed(3)),
        _matchPct: personalized ? Math.max(55, Math.min(99, Math.round(50 + total * 42))) : null,
        _reasons: reasons,
        _watchedAdaptation: Boolean(adaptMid && watchedAnimeIds.has(adaptMid)),
      };
    });

  scored.sort((a, b) => b._recScore - a._recScore || Number(b.cqi_rank ?? 0) - Number(a.cqi_rank ?? 0));
  return { personalized, matchedAnime, items: scored.slice(0, limit) };
}
