const API_BASE = 'https://artemchik103.github.io/animetop/api/v1';
const READING_LOOKUP_URL = 'https://artemchik103.github.io/animetop/data/reading_lookup.json';
const CACHE_TTL_MS = 12 * 60 * 60 * 1000;
const SCHEMA_VERSION = 16;

async function fetchAndCacheData(force = false) {
  const stored = await chrome.storage.local.get([
    'cqiLookup',
    'alLookup',
    'eastLookup',
    'readingLookup',
    'winterLookup',
    'arbLookup',
    'decayLookup',
    'updatedAt',
    'schemaVersion',
    'preset',
    'lang',
    'hideLowConf',
    'hideMv',
    'minDelta',
  ]);
  const preset = stored.preset || 'c';
  const lang = stored.lang === 'ru' ? 'ru' : 'en';
  const hideLowConf = Boolean(stored.hideLowConf);
  const hideMv = Boolean(stored.hideMv);
  const minDelta = Number(stored.minDelta || 0);
  const now = Date.now();
  const hasValidAl = stored.alLookup && Object.keys(stored.alLookup).length > 50;
  const hasValidEast = stored.eastLookup && stored.eastLookup.bangumi && Object.keys(stored.eastLookup.bangumi).length > 50;
  const hasValidReading = stored.readingLookup && stored.readingLookup.mal && Object.keys(stored.readingLookup.mal).length > 20 && stored.readingLookup.mangadex && stored.readingLookup.by_slug && stored.readingLookup.by_anime;
  if (
    !force &&
    stored.schemaVersion === SCHEMA_VERSION &&
    stored.cqiLookup &&
    hasValidAl &&
    hasValidEast &&
    hasValidReading &&
    stored.winterLookup &&
    stored.arbLookup &&
    stored.decayLookup &&
    stored.updatedAt &&
    now - stored.updatedAt < CACHE_TTL_MS
  ) {
    return {
      lookup: stored.cqiLookup,
      alLookup: stored.alLookup,
      eastLookup: stored.eastLookup,
      readingLookup: stored.readingLookup,
      winterLookup: stored.winterLookup,
      arbLookup: stored.arbLookup,
      decayLookup: stored.decayLookup,
      updatedAt: stored.updatedAt,
      preset,
      lang,
      hideLowConf,
      hideMv,
      minDelta,
      count: Object.keys(stored.cqiLookup).length,
    };
  }

  const [lookupRes, alRes, eastRes, readingRes, winterRes, arbRes, decayRes] = await Promise.all([
    fetch(`${API_BASE}/lookup.json`, { cache: 'no-store' }),
    fetch(`${API_BASE}/anilist-lookup.json`, { cache: 'no-store' }),
    fetch(`${API_BASE}/east-lookup.json`, { cache: 'no-store' }),
    fetch(READING_LOOKUP_URL, { cache: 'no-store' }),
    fetch(`${API_BASE}/winter-2027-lookup.json`, { cache: 'no-store' }).catch(() => ({ ok: false })),
    fetch(`${API_BASE}/absa-arbitration-lookup.json`, { cache: 'no-store' }).catch(() => ({ ok: false })),
    fetch(`${API_BASE}/rating-decay-report.json`, { cache: 'no-store' }).catch(() => ({ ok: false })),
  ]);
  if (!lookupRes.ok) {
    throw new Error(`API HTTP ${lookupRes.status}`);
  }
  const lookup = await lookupRes.json();
  const alLookup = alRes.ok ? await alRes.json() : {};
  const eastLookup = eastRes.ok ? await eastRes.json() : { bangumi: {}, anidb: {}, filmarks: {} };
  const readingLookup = readingRes.ok ? await readingRes.json() : { mal: {}, anilist: {}, mangadex: {}, by_slug: {} };
  const winterLookup = winterRes.ok ? await winterRes.json() : { mal: {}, anilist: {} };
  const arbLookup = arbRes.ok ? await arbRes.json() : {};
  const decayJson = decayRes.ok ? await decayRes.json() : {};
  const decayLookup = decayJson && decayJson.by_mal_id ? decayJson.by_mal_id : {};
  await chrome.storage.local.set({
    cqiLookup: lookup,
    alLookup,
    eastLookup,
    readingLookup,
    winterLookup,
    arbLookup,
    decayLookup,
    updatedAt: now,
    schemaVersion: SCHEMA_VERSION,
  });
  return {
    lookup,
    alLookup,
    eastLookup,
    readingLookup,
    winterLookup,
    arbLookup,
    decayLookup,
    updatedAt: now,
    preset,
    lang,
    hideLowConf,
    hideMv,
    minDelta,
    count: Object.keys(lookup).length,
  };
}

chrome.runtime.onInstalled.addListener(async () => {
  const { enabled, preset, lang, hideLowConf, hideMv, minDelta } = await chrome.storage.local.get([
    'enabled', 'preset', 'lang', 'hideLowConf', 'hideMv', 'minDelta',
  ]);
  if (enabled === undefined) await chrome.storage.local.set({ enabled: true });
  if (!preset) await chrome.storage.local.set({ preset: 'c' });
  if (!lang) await chrome.storage.local.set({ lang: 'en' });
  if (hideLowConf === undefined) await chrome.storage.local.set({ hideLowConf: false });
  if (hideMv === undefined) await chrome.storage.local.set({ hideMv: false });
  if (minDelta === undefined) await chrome.storage.local.set({ minDelta: 0 });
  try {
    await fetchAndCacheData(true);
  } catch (err) {
    console.warn('[AnimeTop CQI] Initial cache sync skipped:', err?.message || err);
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  (async () => {
    try {
      if (message?.type === 'GET_CQI_DATA') {
        const { enabled = true } = await chrome.storage.local.get(['enabled']);
        if (!enabled) {
          sendResponse({ ok: true, enabled: false, lookup: {}, alLookup: {}, eastLookup: {}, preset: 'c' });
          return;
        }
        const data = await fetchAndCacheData(false);
        sendResponse({ ok: true, enabled: true, ...data });
        return;
      }
      if (message?.type === 'GET_DETAIL' && message.malId) {
        const res = await fetch(`${API_BASE}/anime/${encodeURIComponent(String(message.malId))}.json`);
        if (!res.ok) {
          sendResponse({ ok: false, error: `HTTP ${res.status}` });
          return;
        }
        const detail = await res.json();
        sendResponse({ ok: true, detail });
        return;
      }
      if (message?.type === 'REFRESH_DATA') {
        const data = await fetchAndCacheData(true);
        sendResponse({ ok: true, count: data.count, updatedAt: data.updatedAt });
        return;
      }
      sendResponse({ ok: false, error: 'Unknown message type' });
    } catch (err) {
      sendResponse({ ok: false, error: err?.message || String(err) });
    }
  })();
  return true;
});
