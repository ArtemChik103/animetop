const API_BASE = 'https://artemchik103.github.io/animetop/api/v1';
const CACHE_TTL_MS = 12 * 60 * 60 * 1000;

async function fetchAndCacheData(force = false) {
  const stored = await chrome.storage.local.get(['cqiLookup', 'alLookup', 'updatedAt']);
  const now = Date.now();
  if (!force && stored.cqiLookup && stored.alLookup && stored.updatedAt && now - stored.updatedAt < CACHE_TTL_MS) {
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
  await chrome.storage.local.set({ cqiLookup: lookup, alLookup, updatedAt: now });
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
    await fetchAndCacheData(false);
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
