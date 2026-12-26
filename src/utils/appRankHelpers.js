/** Pure ranking and indexing helpers extracted from App.svelte for maintainability. */

/**
 * Build lowercase search index map keyed by item id.
 * @param {Array<Record<string, any>>} animeList
 * @returns {Map<any, string>}
 */
export function buildAnimeSearchIndex(animeList) {
  const map = new Map();
  for (const item of animeList || []) {
    map.set(
      item.id,
      `${item.en || ''} ${item.ru || ''} ${item.jp || ''} ${item.studio || ''} ${(item.genres || []).join(' ')}`.toLowerCase()
    );
  }
  return map;
}

/**
 * Build reference rank map by MAL score descending.
 * @param {Array<Record<string, any>>} animeList
 * @returns {Map<any, number>}
 */
export function buildMalRankMap(animeList) {
  const sorted = [...(animeList || [])].sort(
    (a, b) => (b.mal_score ?? 0) - (a.mal_score ?? 0) || (a.rank ?? 999) - (b.rank ?? 999)
  );
  return new Map(sorted.map((it, idx) => [it.id, idx + 1]));
}

/**
 * Build reference rank map by Hall of Fame CQI rank descending.
 * @param {Array<Record<string, any>>} animeList
 * @returns {Map<any, number>}
 */
export function buildHofRankMap(animeList) {
  const sorted = [...(animeList || [])].sort((a, b) => {
    const ra = a.preset_scores?.hall_of_fame?.cqi_rank ?? a.cqi_rank ?? 0;
    const rb = b.preset_scores?.hall_of_fame?.cqi_rank ?? b.cqi_rank ?? 0;
    return rb - ra;
  });
  return new Map(sorted.map((it, idx) => [it.id, idx + 1]));
}

/**
 * Return long-running carryovers hidden when seasonal newOnly is enabled.
 * @param {Array<Record<string, any>>} rankedList
 * @param {boolean} isSeasonal
 * @param {boolean} newOnly
 * @returns {Array<Record<string, any>>}
 */
export function filterSeasonalLongRunning(rankedList, isSeasonal, newOnly) {
  if (!isSeasonal || !newOnly) return [];
  return (rankedList || []).filter(
    (item) =>
      item.format_type === 'long_running' ||
      (item.airing_status === 'currently_airing' && Number(item.age_months ?? 0) >= 12)
  );
}
