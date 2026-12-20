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
  /** @type {number[]} */ const reviewsFirstScores = [];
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
      reviewsFirstScores.push(Number(item.preset_scores?.reviews_first?.cqi_rank ?? item.cqi_rank ?? item.cqi ?? 0));
      hofScores.push(Number(item.preset_scores?.hall_of_fame?.cqi_rank ?? item.cqi_rank ?? item.cqi ?? 0));
    }
  }

  const alignments = [
    { id: 'curator', label: 'Кураторский', corr: pearson(userScores, curatorScores) },
    { id: 'critics', label: 'Выбор критиков', corr: pearson(userScores, criticsScores) },
    { id: 'reviews_first', label: 'Голос критиков', corr: pearson(userScores, reviewsFirstScores) },
    { id: 'hall_of_fame', label: 'Зал славы', corr: pearson(userScores, hofScores) },
    { id: 'mal', label: 'MAL', corr: pearson(userScores, malScores) },
  ]
    .filter((x) => x.corr !== null)
    .map((x) => ({ ...x, corr: /** @type {number} */ (x.corr) }))
    .sort((a, b) => b.corr - a.corr);

  return { matchedRated: userScores.length, matchedWatched, alignments };
}

const ASPECT_DIMS = ['plot', 'animation', 'sound', 'characters', 'pacing'];

/**
 * Computes user's preferred 5D aspect profile from their top-rated titles (9-10, fallback >=8)
 * and ranks unwatched catalog titles by cosine similarity + CQI quality tiebreak.
 * @param {Array<any>} animePool
 * @param {Record<string, WatchlistEntry>} entries
 * @param {number} [limit=8]
 */
export function computeFiveDimRecommendations(animePool, entries, limit = 8) {
  if (!entries || !animePool?.length) return { profile: null, favCount: 0, recs: [] };

  /** @param {any} it */
  const extractVec = (it) => {
    const asp = it?.aspects;
    if (!asp || typeof asp !== 'object') return null;
    const vals = ASPECT_DIMS.map((k) => asp[k]);
    const valid = vals.filter((v) => v != null && Number.isFinite(Number(v)));
    if (valid.length < 3) return null;
    const fallback = valid.reduce((a, b) => a + Number(b), 0) / valid.length;
    return vals.map((v) => (v != null && Number.isFinite(Number(v)) ? Number(v) : fallback));
  };

  let favorites = animePool.filter((it) => {
    const e = entries[String(it.mal_id ?? it.id)];
    return e && e.score >= 9 && extractVec(it) !== null;
  });
  if (favorites.length < 2) {
    favorites = animePool.filter((it) => {
      const e = entries[String(it.mal_id ?? it.id)];
      return e && e.score >= 8 && extractVec(it) !== null;
    });
  }
  if (favorites.length === 0) return { profile: null, favCount: 0, recs: [] };

  const sums = [0, 0, 0, 0, 0];
  let wSum = 0;
  for (const fav of favorites) {
    const vec = /** @type {number[]} */ (extractVec(fav));
    const w = (entries[String(fav.mal_id ?? fav.id)]?.score || 9) - 6;
    for (let i = 0; i < 5; i++) sums[i] += vec[i] * w;
    wSum += w;
  }
  const centroid = sums.map((s) => s / Math.max(1e-6, wSum));
  // Mean-center profile so cosine measures distinctive aspect preferences, not flat ~8.5 levels
  const cMean = centroid.reduce((a, b) => a + b, 0) / 5;
  const cCentered = centroid.map((v) => v - cMean);
  const cNorm = Math.sqrt(cCentered.reduce((a, b) => a + b * b, 0));

  /** @type {Record<string, number>} */
  const profile = {};
  ASPECT_DIMS.forEach((k, i) => {
    profile[k] = Number(centroid[i].toFixed(2));
  });

  const recs = [];
  for (const it of animePool) {
    const e = entries[String(it.mal_id ?? it.id)];
    if (e && e.status !== 'Plan to Watch') continue;
    const vec = extractVec(it);
    if (!vec) continue;
    const vMean = vec.reduce((a, b) => a + b, 0) / 5;
    const vCentered = vec.map((v) => v - vMean);
    const vNorm = Math.sqrt(vCentered.reduce((a, b) => a + b * b, 0));
    const cosSim = (cNorm > 1e-4 && vNorm > 1e-4)
      ? vCentered.reduce((a, b, i) => a + b * cCentered[i], 0) / (cNorm * vNorm)
      : 0;
    const cqiVal = Number(it.cqi_rank ?? it.cqi ?? 7.5);
    const matchPct = Math.max(50, Math.min(99, Math.round(74 + cosSim * 22 + (cqiVal - 8.0) * 6)));
    const score = 0.65 * cosSim + 0.35 * ((cqiVal - 7.5) / 1.5);
    recs.push({ ...it, matchPct, matchScore: score });
  }

  recs.sort((a, b) => b.matchScore - a.matchScore);
  return { profile, favCount: favorites.length, recs: recs.slice(0, limit) };
}

/**
 * Finds similar titles to a given anime using centered 5D aspect cosine similarity + genre overlap.
 * @param {any} target
 * @param {Array<any>} pool
 * @param {number} [limit=6]
 */
export function computeSimilarTitles(target, pool, limit = 6) {
  if (!target || !pool?.length) return [];
  const tId = String(target.mal_id ?? target.id);
  const tGenres = new Set(target.genres || []);
  const tSimHints = new Set((target.similar_to || []).map((/** @type {string} */ s) => String(s).toLowerCase()));

  /** @param {any} it */
  const vecOf = (it) => {
    const asp = it?.aspects;
    if (!asp || typeof asp !== 'object') return null;
    const vals = ASPECT_DIMS.map((k) => asp[k]);
    const valid = vals.filter((v) => v != null && Number.isFinite(Number(v)));
    if (valid.length < 3) return null;
    const avg = valid.reduce((a, b) => a + Number(b), 0) / valid.length;
    return vals.map((v) => (v != null && Number.isFinite(Number(v)) ? Number(v) : avg));
  };

  const tVec = vecOf(target);
  const tMean = tVec ? tVec.reduce((a, b) => a + b, 0) / 5 : 0;
  const tCent = tVec ? tVec.map((v) => v - tMean) : null;
  const tNorm = tCent ? Math.sqrt(tCent.reduce((a, b) => a + b * b, 0)) : 0;

  const scored = [];
  for (const cand of pool) {
    const cId = String(cand.mal_id ?? cand.id);
    if (cId === tId) continue;

    let cos = 0;
    if (tCent && tNorm > 1e-4) {
      const cVec = vecOf(cand);
      if (cVec) {
        const cMean = cVec.reduce((a, b) => a + b, 0) / 5;
        const cCent = cVec.map((v) => v - cMean);
        const cNorm = Math.sqrt(cCent.reduce((a, b) => a + b * b, 0));
        if (cNorm > 1e-4) {
          cos = cCent.reduce((a, b, i) => a + b * tCent[i], 0) / (cNorm * tNorm);
        }
      }
    }

    const cGenres = new Set(cand.genres || []);
    let overlap = 0;
    for (const g of cGenres) if (tGenres.has(g)) overlap++;
    const union = new Set([...tGenres, ...cGenres]).size || 1;
    const jaccard = overlap / union;

    const llmHit = tSimHints.has(String(cand.en || '').toLowerCase()) ? 0.45 : 0;
    const cqiBoost = (Number(cand.cqi_rank ?? cand.cqi ?? 7.5) - 7.5) * 0.08;
    const total = 0.50 * Math.max(0, cos) + 0.40 * jaccard + llmHit + cqiBoost;
    if (total > 0.25) {
      const matchPct = Math.max(55, Math.min(98, Math.round(52 + total * 45)));
      scored.push({ ...cand, matchPct, _sim: total });
    }
  }
  scored.sort((a, b) => b._sim - a._sim);
  return scored.slice(0, limit);
}

/**
 * Parses a Shikimori anime_rates JSON export array.
 * @param {string} jsonText
 */
export function parseShikimoriRatesJson(jsonText) {
  /** @type {Record<string, string>} */
  const statusMap = {
    completed: 'Completed',
    watching: 'Watching',
    rewatching: 'Completed',
    on_hold: 'On-Hold',
    dropped: 'Dropped',
    planned: 'Plan to Watch',
  };
  const arr = JSON.parse(jsonText);
  if (!Array.isArray(arr)) throw new Error('Ожидается JSON-массив из экспорта Shikimori');
  /** @type {Record<string, WatchlistEntry>} */
  const entries = {};
  for (const row of arr) {
    const id = row?.target_id ?? row?.anime?.id ?? row?.mal_id;
    if (!id) continue;
    const rawSt = String(row?.status || 'completed').toLowerCase();
    const score = Number(row?.score || 0);
    entries[String(id)] = {
      status: statusMap[rawSt] || 'Completed',
      score: Number.isFinite(score) ? Math.min(10, Math.max(0, score)) : 0,
      title: String(row?.anime?.russian || row?.anime?.name || row?.title || ''),
    };
  }
  return { entries, count: Object.keys(entries).length, updatedAt: new Date().toISOString() };
}

/**
 * Fetches a user's public anime list from Shikimori REST API by nickname.
 * @param {string} nickname
 */
export async function fetchShikimoriWatchlist(nickname) {
  const clean = String(nickname || '').trim();
  if (!clean) throw new Error('Введите никнейм на Shikimori');
  const url = `https://shikimori.one/api/users/${encodeURIComponent(clean)}/anime_rates?limit=5000`;
  const res = await fetch(url, { headers: { Accept: 'application/json' } });
  if (res.status === 404) throw new Error(`Пользователь «${clean}» не найден на Shikimori`);
  if (!res.ok) throw new Error(`Ошибка Shikimori API (HTTP ${res.status}). Возможно список приватный.`);
  const text = await res.text();
  return parseShikimoriRatesJson(text);
}

/**
 * Fetches a user's public anime list from AniList GraphQL API by username.
 * @param {string} username
 */
export async function fetchAniListWatchlist(username) {
  const clean = String(username || '').trim();
  if (!clean) throw new Error('Введите никнейм на AniList');
  /** @type {Record<string, string>} */
  const statusMap = {
    COMPLETED: 'Completed',
    CURRENT: 'Watching',
    REPEATING: 'Completed',
    PAUSED: 'On-Hold',
    DROPPED: 'Dropped',
    PLANNING: 'Plan to Watch',
  };
  const query = `query ($userName: String) {
    MediaListCollection(userName: $userName, type: ANIME) {
      lists {
        entries {
          status
          score(format: POINT_10)
          media { idMal title { romaji english } }
        }
      }
    }
  }`;
  const res = await fetch('https://graphql.anilist.co', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ query, variables: { userName: clean } }),
  });
  if (res.status === 404) throw new Error(`Пользователь «${clean}» не найден на AniList`);
  if (!res.ok) throw new Error(`Ошибка AniList API (HTTP ${res.status})`);
  const payload = await res.json();
  if (payload?.errors?.length) throw new Error(payload.errors[0].message || 'Не удалось загрузить профиль AniList');
  /** @type {Record<string, WatchlistEntry>} */
  const entries = {};
  for (const lst of payload?.data?.MediaListCollection?.lists || []) {
    for (const row of lst?.entries || []) {
      const idMal = row?.media?.idMal;
      if (!idMal) continue;
      const sc = Number(row?.score || 0);
      entries[String(idMal)] = {
        status: statusMap[String(row?.status || '').toUpperCase()] || 'Completed',
        score: Number.isFinite(sc) ? Math.min(10, Math.max(0, Math.round(sc))) : 0,
        title: String(row?.media?.title?.english || row?.media?.title?.romaji || ''),
      };
    }
  }
  return { entries, count: Object.keys(entries).length, updatedAt: new Date().toISOString() };
}
