/**
 * Unified localStorage profile backup/restore & "My Anime DNA" analytics.
 * Zero network calls, 100% browser-local.
 */

const WATCHLIST_KEY = 'animetop_watchlist';
const READING_KEY = 'animetop_reading_list';
const PRESET_KEY = 'animetop_custom_weights';
const LANG_KEY = 'animetop_lang';

export function exportUnifiedProfileJson() {
  if (typeof localStorage === 'undefined') return null;
  let watchlist = { entries: {}, updatedAt: null };
  let readingList = { entries: {}, updatedAt: null };
  let customWeights = null;
  let lang = 'ru';
  try {
    watchlist = JSON.parse(localStorage.getItem(WATCHLIST_KEY) || '{"entries":{},"updatedAt":null}');
  } catch { /* ignore */ }
  try {
    readingList = JSON.parse(localStorage.getItem(READING_KEY) || '{"entries":{},"updatedAt":null}');
  } catch { /* ignore */ }
  try {
    const raw = localStorage.getItem(PRESET_KEY);
    if (raw) customWeights = JSON.parse(raw);
  } catch { /* ignore */ }
  try {
    lang = localStorage.getItem(LANG_KEY) || 'ru';
  } catch { /* ignore */ }
  return {
    schema: 'animetop_profile_v2',
    exportedAt: new Date().toISOString(),
    lang,
    customWeights,
    watchlist,
    readingList,
  };
}

/** @param {any} data */
export function importUnifiedProfileJson(data) {
  if (typeof localStorage === 'undefined' || !data || typeof data !== 'object') {
    throw new Error('Invalid profile JSON');
  }
  const wl = data.watchlist && typeof data.watchlist === 'object'
    ? data.watchlist
    : (data.entries && typeof data.entries === 'object' ? { entries: data.entries, updatedAt: new Date().toISOString() } : null);
  if (!wl || typeof wl.entries !== 'object') {
    throw new Error('Missing watchlist.entries in JSON');
  }
  localStorage.setItem(WATCHLIST_KEY, JSON.stringify(wl));
  if (data.readingList && typeof data.readingList === 'object' && typeof data.readingList.entries === 'object') {
    localStorage.setItem(READING_KEY, JSON.stringify(data.readingList));
  }
  if (data.customWeights && typeof data.customWeights === 'object') {
    localStorage.setItem(PRESET_KEY, JSON.stringify(data.customWeights));
  }
  if (data.lang === 'en' || data.lang === 'ru') {
    localStorage.setItem(LANG_KEY, data.lang);
  }
  const rlCount = data.readingList?.entries ? Object.keys(data.readingList.entries).length : 0;
  return Object.keys(wl.entries).length + rlCount;
}

/**
 * Summarizes the user's Reading Edition list (formats & mean adaptation delta).
 * @param {Record<string, any>} readingEntries
 * @param {Record<string, any>} animeToReading
 */
export function computeReadingDna(readingEntries = {}, animeToReading = {}) {
  const vals = Object.values(readingEntries || {}).filter((v) => v && typeof v === 'object');
  /** @type {Map<string, number>} */
  const fmtCounts = new Map();
  let completed = 0;
  for (const ev of vals) {
    const cat = String(ev.category || 'manga');
    fmtCounts.set(cat, (fmtCounts.get(cat) || 0) + 1);
    if (ev.status === 'Completed' || ev.status === 'Reading') completed += 1;
  }
  const topFormat = Array.from(fmtCounts.entries()).sort((a, b) => b[1] - a[1])[0]?.[0] || '';
  const deltas = Object.values(animeToReading || {})
    .filter((v) => v && vals.some((ev) => String(ev.id || '') === String(v.id || '')))
    .map((v) => Number(v.d || 0))
    .filter((n) => Number.isFinite(n));
  const avgAdaptDelta = deltas.length ? deltas.reduce((s, x) => s + x, 0) / deltas.length : null;
  return {
    trackedCount: vals.length,
    activeCount: completed,
    topFormat,
    avgAdaptDelta,
  };
}

/**
 * Computes the user's "Anime DNA" fingerprint from their local watchlist & the catalog pool.
 * @param {Array<any>} pool
 * @param {Record<string, any>} entries
 */
export function computeAnimeDna(pool, entries = {}) {
  let watchedCount = 0;
  let ratedCount = 0;
  let gemsCount = 0;
  let eastSum = 0;
  let westSum = 0;
  let ewN = 0;
  let deltaSum = 0;
  let deltaN = 0;
  /** @type {Map<string, number>} */
  const eraCounts = new Map();
  /** @type {Map<string, number>} */
  const genreCounts = new Map();
  /** @type {Map<string, number>} */
  const studioCounts = new Map();
  /** @type {Map<string, { total: number, seen: number }>} */
  const franchiseCounts = new Map();

  for (const it of pool) {
    const mid = String(it.mal_id ?? it.id ?? '');
    const fk = String(it.sequel_info?.franchise_id || it.franchise_id || '');
    if (fk) {
      const fcur = franchiseCounts.get(fk) || { total: 0, seen: 0 };
      fcur.total += 1;
      const ev = entries[mid];
      if (ev && ev.status !== 'Plan to Watch') fcur.seen += 1;
      franchiseCounts.set(fk, fcur);
    }
    const e = entries[mid];
    if (!e || e.status === 'Plan to Watch') continue;
    watchedCount += 1;
    if (it.is_hidden_gem) gemsCount += 1;

    const yr = Number(it.year || 0);
    if (yr > 0) {
      const bucket = yr < 2000 ? '<2000' : yr < 2010 ? '2000s' : yr < 2017 ? '2010–16' : yr < 2021 ? '2017–20' : '2021–26';
      eraCounts.set(bucket, (eraCounts.get(bucket) || 0) + 1);
    }
    const sc = Number(e.score || 0);
    const weight = sc >= 8 ? 2 : 1;
    for (const g of it.genres || []) {
      genreCounts.set(g, (genreCounts.get(g) || 0) + weight);
    }
    const st = String(it.studio || '').trim();
    if (st && st !== 'Unknown') {
      studioCounts.set(st, (studioCounts.get(st) || 0) + weight);
    }
    if (sc >= 1) {
      ratedCount += 1;
      const mal = Number(it.mal_score || 0);
      if (mal > 0) {
        deltaSum += sc - mal;
        deltaN += 1;
      }
      const ez = it.east_z ?? it.cultural?.z_east;
      const wz = it.west_z ?? it.cultural?.z_west;
      if (ez != null && wz != null && sc >= 8) {
        eastSum += Number(ez);
        westSum += Number(wz);
        ewN += 1;
      }
    }
  }

  let completedFranchises = 0;
  for (const [, v] of franchiseCounts.entries()) {
    if (v.total >= 2 && v.seen === v.total) completedFranchises += 1;
  }

  const topEra = Array.from(eraCounts.entries()).sort((a, b) => b[1] - a[1])[0] || null;
  const topGenres = Array.from(genreCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 4);
  const topStudio = Array.from(studioCounts.entries()).sort((a, b) => b[1] - a[1])[0]?.[0] || '';
  const eastAffinity = ewN >= 3 ? (eastSum / ewN) - (westSum / ewN) : 0;
  const eastPct = Math.max(10, Math.min(90, Math.round(50 + eastAffinity * 35)));

  return {
    watchedCount,
    ratedCount,
    gemsCount,
    gemsPct: watchedCount > 0 ? Math.round((gemsCount / watchedCount) * 100) : 0,
    completedFranchises,
    topEra: topEra ? topEra[0] : '—',
    topGenres,
    topStudio,
    avgDeltaVsMal: deltaN > 0 ? deltaSum / deltaN : null,
    eastPct,
    westPct: 100 - eastPct,
    hasEastSignal: ewN >= 3,
  };
}
