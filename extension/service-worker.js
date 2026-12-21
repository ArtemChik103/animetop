const API_BASE = 'https://artemchik103.github.io/animetop/api/v1';
const CACHE_TTL_MS = 12 * 60 * 60 * 1000;
const SCHEMA_VERSION = 2;

async function fetchAndCacheData(force = false) {
  const stored = await chrome.storage.local.get(['cqiLookup', 'alLookup', 'updatedAt', 'schemaVersion']);
  const now = Date.now();
  const hasValidAl = stored.alLookup && Object.keys(stored.alLookup).length > 50;
  if (
    !force &&
    stored.schemaVersion === SCHEMA_VERSION &&
    stored.cqiLookup &&
    hasValidAl &&
    stored.updatedAt &&
    now - stored.updatedAt < CACHE_TTL_MS
  ) {
    return {
      lookup: stored.cqiLookup,
      alLookup: stored.alLookup,
      updatedAt: stored.updatedAt,
      count: Object.keys(stored.cqiLookup).length,
    };
  }

  const [lookupRes, alRes] = await Promise.all([
    fetch(`${API_BASE}/lookup.json`, { cache: 'no-store' }),
    fetch(`${API_BASE}/anilist-lookup.json`, { cache: 'no-store' }),
  ]);
  if (!lookupRes.ok) {
    throw new Error(`API HTTP ${lookupRes.status}`);
  }
  const lookup = await lookupRes.json();
  const alLookup = alRes.ok ? await alRes.json() : {};
  await chrome.storage.local.set({
    cqiLookup: lookup,
    alLookup,
    updatedAt: now,
    schemaVersion: SCHEMA_VERSION,
  });
  return {
    lookup,
    alLookup,
    updatedAt: now,
    count: Object.keys(lookup).length,
  };
}

chrome.runtime.onInstalled.addListener(async () => {
  const { enabled } = await chrome.storage.local.get(['enabled']);
  if (enabled === undefined) {
    await chrome.storage.local.set({ enabled: true });
  }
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
          sendResponse({ ok: true, enabled: false, lookup: {}, alLookup: {} });
          return;
        }
        const data = await fetchAndCacheData(false);
        sendResponse({ ok: true, enabled: true, ...data });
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
