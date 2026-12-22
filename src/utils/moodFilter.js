/**
 * Pure Mood Picker filtering and MV/PV/promo short-form detector.
 * Keeps real feature films (Spirited Away, End of Evangelion, Revue Starlight Movie)
 * visible while flagging music videos, trailers, teaser PVs, and promo shorts.
 */

const MV_TITLE_RE =
  /\b(music video|mv|pv|teaser|trailer|official trailer|short film|cm|commercial|anniversary.*trailer|opening|ending)\b/i;

const KNOWN_MUSIC_SHORTS = new Set([
  '55016',    // Idol (YOASOBI MV)
  '42984',    // GOTCHA! (BUMP OF CHICKEN MV)
  '39112',    // Kawaki wo Ameku (MV)
  '47904',    // HOLOLIVE ALTERNATIVE Teaser PVs
  '60048',    // BLEACH 20th Anniversary Official Trailer
  '60988',    // Heaven Official's Blessing Short Film
  '58477',    // Honkai: Star Rail - Rondo Across Countless Kalpas
  '10204080', // IRIS OUT (MV)
  '58689',    // Genshin Impact: The Song Burning in the Embers
  '10184750', // Honkai: Star Rail - The Embers of Glamoth
  '10186618', // Zenless Zone Zero: The Path to Becoming a Hero
  '58930',    // Genshin Impact: The Road Not Taken
  '56471',    // Honkai: Star Rail - Ichor of Two Dragons
  '55303',    // Honkai: Star Rail - A Flash
  '64403',    // Genshin Impact: "The Final Gift"
]);

/**
 * Returns true if the title is a music video, PV/trailer, game promo short, or micro-short.
 * Never flags real full-length movies or standard TV/ONA series.
 * @param {any} item
 * @returns {boolean}
 */
export function isMvOrPromoShort(item) {
  if (!item) return false;
  if (typeof item.is_mv_or_short === 'boolean') return item.is_mv_or_short;
  const mid = String(item.mal_id ?? item.id ?? '');
  if (KNOWN_MUSIC_SHORTS.has(mid)) return true;
  const fmt = String(item.format_type || item.category || '').toLowerCase();
  if (fmt === 'music' || fmt === 'pv' || fmt === 'cm' || fmt === 'music_video') return true;
  const title = String(item.en || item.title || '');
  if (/\bmovie\b|\bfilm\b/i.test(title) && !/\bshort film\b/i.test(title)) {
    return false;
  }
  if (MV_TITLE_RE.test(title)) return true;
  const genres = Array.isArray(item.genres) ? item.genres.map((/** @type {any} */ g) => String(g).toLowerCase()) : [];
  if (genres.length === 1 && genres[0] === 'music' && Number(item.episodes ?? item.episodes_total ?? 0) === 1) {
    return true;
  }
  if (/honkai:\s*star\s*rail|genshin impact|zenless zone zero|arknights:\s*\d{4}.*donghua/i.test(title)) {
    const eps = Number(item.episodes ?? item.episodes_total ?? 0);
    if (eps <= 1) return true;
  }
  return false;
}

/**
 * Filters a catalog array according to Mood Picker selections.
 * @param {Array<any>} allItems
 * @param {{
 *   format?: string,
 *   era?: string,
 *   vibe?: string,
 *   minCqi?: boolean,
 *   hideWatched?: boolean,
 *   hideMvShorts?: boolean,
 *   watchedSet?: Set<string>,
 * }} opts
 * @returns {Array<any>}
 */
export function filterMoodPool(allItems, opts = {}) {
  const {
    format = 'any',
    era = 'any',
    vibe = 'any',
    minCqi = false,
    hideWatched = false,
    hideMvShorts = false,
    watchedSet = new Set(),
  } = opts;
  return (allItems || []).filter((it) => {
    const mid = String(it.mal_id ?? it.id);
    if (hideWatched && watchedSet.has(mid)) return false;
    if (hideMvShorts && isMvOrPromoShort(it)) return false;
    if (minCqi && Number(it.cqi_rank ?? it.cqi ?? 0) < 8.2) return false;
    const ft = String(it.format_type || '').toLowerCase();
    const eps = Number(it.episodes ?? it.episodes_total ?? 0);
    if (format === 'movie' && !ft.includes('movie')) return false;
    if (format === 'short' && (ft.includes('movie') || (eps > 0 && eps > 13))) return false;
    if (format === 'series' && ft.includes('movie')) return false;
    const yr = Number(it.year || 0);
    if (era === 'classic' && !(yr > 0 && yr < 2010)) return false;
    if (era === '2010s' && !(yr >= 2010 && yr <= 2019)) return false;
    if (era === '2020s' && !(yr >= 2020)) return false;
    if (vibe !== 'any' && !(it.tropes || []).includes(vibe)) return false;
    return true;
  });
}
