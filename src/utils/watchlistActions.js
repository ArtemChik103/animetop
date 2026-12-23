/**
 * Pure taste analytics, backlog prioritization, and full backup helpers
 * extracted from WatchlistDrawer.svelte.
 */

/**
 * @param {Array<any>} analysisPool
 * @param {Record<string, any>} entries
 * @param {string} lang
 */
export function computeTasteExtra(analysisPool, entries = {}, lang = 'ru') {
  /** @type {Map<string, number>} */
  const genreCounts = new Map();
  /** @type {Map<string, { sum: number, n: number }>} */
  const studioStats = new Map();
  let deltaSum = 0;
  let deltaN = 0;
  for (const it of analysisPool) {
    const e = entries[String(it.mal_id ?? it.id)];
    if (!e || e.status === 'Plan to Watch') continue;
    const sc = Number(e.score || 0);
    const mal = Number(it.mal_score || 0);
    const weight = sc >= 8 ? 2 : 1;
    for (const g of it.genres || []) {
      genreCounts.set(g, (genreCounts.get(g) || 0) + weight);
    }
    const st = String(it.studio || '').trim();
    if (st && st !== 'Unknown') {
      const cur = studioStats.get(st) || { sum: 0, n: 0 };
      cur.sum += sc > 0 ? sc : Number(it.cqi_rank ?? it.cqi ?? 8);
      cur.n += 1;
      studioStats.set(st, cur);
    }
    if (sc >= 1 && mal > 0) {
      deltaSum += sc - mal;
      deltaN += 1;
    }
  }
  const topGenres = Array.from(genreCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 3);
  const rankedStudios = Array.from(studioStats.entries())
    .filter(([, v]) => v.n >= 2)
    .sort((a, b) => b[1].sum / b[1].n + Math.min(0.6, b[1].n * 0.08) - (a[1].sum / a[1].n + Math.min(0.6, a[1].n * 0.08)));
  const favoriteStudio = rankedStudios[0]?.[0] || Array.from(studioStats.entries()).sort((a, b) => b[1].sum - a[1].sum)[0]?.[0] || '';
  return {
    topGenres,
    favoriteStudio,
    avgDeltaVsMal: deltaN > 0 ? deltaSum / deltaN : null,
    lang,
  };
}

/**
 * @param {Array<any>} analysisPool
 * @param {Record<string, any>} entries
 * @param {Array<any>} fiveDimRecList
 */
export function computeBacklogAdvice(analysisPool, entries = {}, fiveDimRecList = []) {
  const recMap = new Map(fiveDimRecList.map((r) => [String(r.mal_id ?? r.id), r.matchPct]));
  const planned = analysisPool
    .filter((it) => entries[String(it.mal_id ?? it.id)]?.status === 'Plan to Watch')
    .map((it) => {
      const mid = String(it.mal_id ?? it.id);
      const cqi = Number(it.cqi_rank ?? it.cqi ?? 0);
      const matchPct = recMap.has(mid) ? recMap.get(mid) : null;
      const gz = Number(it.genre_z ?? 0);
      const priority = cqi + (matchPct != null ? (matchPct - 50) * 0.012 : 0) + Math.max(-0.2, Math.min(0.3, gz * 0.08));
      return { ...it, matchPct, priority };
    });
  planned.sort((a, b) => b.priority - a.priority);
  return planned;
}

/**
 * @param {any} watchlist
 * @param {string} lang
 */
export function buildFullBackupPayload(watchlist, lang) {
  return {
    app: 'animetop',
    schema: 1,
    exportedAt: new Date().toISOString(),
    watchlist: watchlist || { entries: {}, updatedAt: null },
    bookmarks: JSON.parse(localStorage.getItem('animetop_bookmarks') || '[]'),
    lang: localStorage.getItem('animetop_lang') || lang,
    versusBestStreak: Number(localStorage.getItem('animetop_versus_best_streak') || '0'),
  };
}

/**
 * @param {any} data
 * @param {(wl: any) => void} onUpdateWatchlist
 */
export function applyFullBackupPayload(data, onUpdateWatchlist) {
  if (data?.app !== 'animetop' && !data?.watchlist) return false;
  if (data.watchlist?.entries && typeof data.watchlist.entries === 'object') {
    onUpdateWatchlist({ entries: data.watchlist.entries, updatedAt: data.watchlist.updatedAt || new Date().toISOString() });
  }
  if (Array.isArray(data.bookmarks)) {
    localStorage.setItem('animetop_bookmarks', JSON.stringify(data.bookmarks));
  }
  if (data.lang === 'en' || data.lang === 'ru') {
    localStorage.setItem('animetop_lang', data.lang);
  }
  if (Number.isFinite(Number(data.versusBestStreak)) && Number(data.versusBestStreak) > 0) {
    localStorage.setItem('animetop_versus_best_streak', String(Math.floor(Number(data.versusBestStreak))));
  }
  return true;
}
