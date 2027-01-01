/**
 * Collection JSON & per-title detail loader helpers extracted from App.svelte.
 */

/**
 * Fetch lite collection JSON, falling back transparently to full collection JSON.
 * @param {string} liteUrl
 * @param {string} fullUrl
 * @returns {Promise<Array<any>>}
 */
export function fetchLiteOrFullCollection(liteUrl, fullUrl) {
  return fetch(liteUrl)
    .then((res) => (res.ok ? res : fetch(fullUrl)))
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    });
}

/**
 * Fetch `/api/v1/anime/{mid}.json` for modal hydration.
 * @param {string} basePrefix
 * @param {string} mid
 * @returns {Promise<any>}
 */
export function fetchAnimeDetailJson(basePrefix, mid) {
  return fetch(`${basePrefix}/api/v1/anime/${mid}.json`)
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
}
