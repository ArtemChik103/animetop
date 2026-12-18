/**
 * Browser-local Watchlist & Taste Alignment utilities.
 * Supports MyAnimeList XML export (<myanimelist>) and JSON ID lists without any backend.
 */

const STORAGE_KEY = 'animetop_watchlist_v1';

/**
 * @typedef {{ status: string, score: number, title: string }} WatchlistEntry
 * @typedef {{ entries: Record<string, WatchlistEntry>, updatedAt: string | null }} WatchlistState
 */

/**
 * Parses a MyAnimeList XML export string into { entries, count, updatedAt }.
 * @param {string} xmlText
 */
export function parseMalXmlExport(xmlText) {
  /** @type {Record<string, WatchlistEntry>} */
  const entries = {};
  if (!xmlText || typeof xmlText !== 'string') return { entries, count: 0, updatedAt: new Date().toISOString() };

  if (typeof DOMParser !== 'undefined') {
    const doc = new DOMParser().parseFromString(xmlText, 'application/xml');
    const parseError = doc.querySelector('parsererror');
    if (parseError) throw new Error('Неверный формат MAL XML файла');
    const nodes = doc.querySelectorAll('anime');
    for (const node of nodes) {
      const id = node.querySelector('series_animedb_id')?.textContent?.trim();
      if (!id) continue;
      const status = node.querySelector('my_status')?.textContent?.trim() || 'Completed';
      const score = Number(node.querySelector('my_score')?.textContent?.trim() || 0);
      const title = node.querySelector('series_title')?.textContent?.trim() || '';
      entries[String(id)] = { status, score: Number.isFinite(score) ? score : 0, title };
    }
  } else {
    const blocks = xmlText.match(/<anime>[\s\S]*?<\/anime>/gi) || [];
    for (const b of blocks) {
      const id = (b.match(/<series_animedb_id>\s*(\d+)\s*<\/series_animedb_id>/i) || [])[1];
      if (!id) continue;
      const status = (b.match(/<my_status>\s*([^<]+?)\s*<\/my_status>/i) || [])[1] || 'Completed';
      const score = Number((b.match(/<my_score>\s*(\d+)\s*<\/my_score>/i) || [])[1] || 0);
      const title = (b.match(/<series_title>\s*(?:<!\[CDATA\[)?([\s\S]*?)(?:\]\]>)?\s*<\/series_title>/i) || [])[1] || '';
      entries[String(id)] = { status, score: Number.isFinite(score) ? score : 0, title };
    }
  }

  return { entries, count: Object.keys(entries).length, updatedAt: new Date().toISOString() };
}

/**
 * Parses comma/whitespace-separated MAL IDs or a JSON array of IDs/objects.
 * @param {string} raw
 */
export function parseQuickIds(raw) {
  /** @type {Record<string, WatchlistEntry>} */
  const entries = {};
  const trimmed = (raw || '').trim();
  if (!trimmed) return { entries, count: 0, updatedAt: new Date().toISOString() };
  if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
    const parsed = JSON.parse(trimmed);
    const arr = Array.isArray(parsed) ? parsed : Object.values(parsed);
    for (const item of arr) {
      const id = typeof item === 'object' && item !== null ? (item.mal_id || item.id) : item;
      if (id != null && String(id).match(/^\d+$/)) {
        entries[String(id)] = {
          status: (typeof item === 'object' && item !== null && item.status) || 'Completed',
          score: Number((typeof item === 'object' && item !== null && item.score) || 0),
          title: (typeof item === 'object' && item !== null && item.title) || '',
        };
      }
    }
  } else {
    const ids = trimmed.match(/\d+/g) || [];
    for (const id of ids) {
      entries[String(id)] = { status: 'Completed', score: 0, title: '' };
    }
  }
  return { entries, count: Object.keys(entries).length, updatedAt: new Date().toISOString() };
}

/** @returns {WatchlistState} */
export function loadWatchlist() {
  if (typeof localStorage === 'undefined') return { entries: {}, updatedAt: null };
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { entries: {}, updatedAt: null };
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed.entries === 'object' ? parsed : { entries: {}, updatedAt: null };
  } catch {
    return { entries: {}, updatedAt: null };
  }
}

/** @param {WatchlistState} wl */
export function saveWatchlist(wl) {
  if (typeof localStorage === 'undefined') return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(wl));
  } catch {
    // ignore quota errors
  }
}

/**
 * @param {number[]} xs
 * @param {number[]} ys
 * @returns {number | null}
 */
function pearson(xs, ys) {
  const n = xs.length;
  if (n < 3) return null;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let num = 0;
  let dx = 0;
  let dy = 0;
  for (let i = 0; i < n; i++) {
    const a = xs[i] - mx;
    const b = ys[i] - my;
    num += a * b;
    dx += a * a;
    dy += b * b;
  }
  if (dx < 1e-8 || dy < 1e-8) return null;
  return num / Math.sqrt(dx * dy);
}

/**
 * Computes correlation between user's rated titles and each ranking lens.
 * @param {Array<any>} animeList
 * @param {Record<string, WatchlistEntry>} entries
 */
export function computePresetAlignment(animeList, entries) {
  if (!entries || !animeList?.length) return { matchedRated: 0, matchedWatched: 0, alignments: [] };
  /** @type {number[]} */ const userScores = [];
  /** @type {number[]} */ const malScores = [];
  /** @type {number[]} */ const curatorScores = [];
  /** @type {number[]} */ const criticsScores = [];
  /** @type {number[]} */ const hofScores = [];
  let matchedWatched = 0;

  for (const item of animeList) {
    const key = String(item.mal_id ?? item.id);
    const e = entries[key];
    if (!e) continue;
    if (e.status !== 'Plan to Watch') matchedWatched++;
    if (e.score > 0) {
      userScores.push(e.score);
      malScores.push(Number(item.mal_score ?? item.cqi ?? 0));
      curatorScores.push(Number(item.preset_scores?.curator?.cqi_rank ?? item.cqi_rank ?? item.cqi ?? 0));
      criticsScores.push(Number(item.preset_scores?.critics?.cqi_rank ?? item.cqi_rank ?? item.cqi ?? 0));
      hofScores.push(Number(item.preset_scores?.hall_of_fame?.cqi_rank ?? item.cqi_rank ?? item.cqi ?? 0));
    }
  }

  const alignments = [
    { id: 'curator', label: 'Кураторский', corr: pearson(userScores, curatorScores) },
    { id: 'critics', label: 'Выбор критиков', corr: pearson(userScores, criticsScores) },
    { id: 'hall_of_fame', label: 'Зал славы', corr: pearson(userScores, hofScores) },
    { id: 'mal', label: 'MAL', corr: pearson(userScores, malScores) },
  ]
    .filter((x) => x.corr !== null)
    .map((x) => ({ ...x, corr: /** @type {number} */ (x.corr) }))
    .sort((a, b) => b.corr - a.corr);

  return { matchedRated: userScores.length, matchedWatched, alignments };
}
