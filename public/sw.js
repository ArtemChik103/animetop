const CACHE_NAME = 'animetop-v1.46.0';

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) =>
        cache
          .addAll(['./', './en/', './catalog/', './en/catalog/', './reading/', './en/reading/', './reading/creators/', './en/reading/creators/', './dna/', './en/dna/', './retro-2026/', './en/retro-2026/', './winter-2027/', './en/winter-2027/', './winter-2027.ics', './methodology/', './en/methodology/', './movers/', './en/movers/', './insights/', './en/insights/', './franchises/', './en/franchises/', './creators/', './en/creators/', './lab/', './en/lab/', './versus/', './en/versus/', './tierlist/', './en/tierlist/', './explore/', './en/explore/', './developers/', './en/developers/', './privacy/', './en/privacy/', './favicon.svg'])
          .catch(() => {})
      )
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Cache-first for static immutable assets (posters, OG cards, fonts, _astro chunks)
  if (
    url.pathname.includes('/posters/') ||
    url.pathname.includes('/og/') ||
    url.pathname.includes('/_astro/') ||
    url.pathname.endsWith('.woff2') ||
    url.pathname.endsWith('.svg')
  ) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) return cached;
        return fetch(req).then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, copy)).catch(() => {});
          }
          return res;
        });
      })
    );
    return;
  }

  // Stale-while-revalidate for API v1 endpoints (fast overlay/API + fresh background updates)
  if (url.pathname.includes('/api/v1/')) {
    event.respondWith(
      caches.match(req).then((cached) => {
        const net = fetch(req)
          .then((res) => {
            if (res.ok) {
              const copy = res.clone();
              caches.open(CACHE_NAME).then((c) => c.put(req, copy)).catch(() => {});
            }
            return res;
          })
          .catch(() => cached);
        return cached || net;
      })
    );
    return;
  }

  // Network-first for HTML pages and JSON datasets (fresh updates with offline fallback)
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() => caches.match(req))
  );
});
