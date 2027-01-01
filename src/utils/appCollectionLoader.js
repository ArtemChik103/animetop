/**
 * Collection JSON & per-title detail loader helpers extracted from App.svelte.
 */

/**
 * Fetch lite collection JSON, falling back transparently to full collection JSON.
 * @param {string} liteUrl
 * @param {string} fullUrl
 * @returns {Promise<Array<any>>}
 */
export async function fetchLiteOrFullCollection(liteUrl, fullUrl) {
  const res = await fetch(liteUrl);
  const finalRes = res.ok ? res : await fetch(fullUrl);
  if (!finalRes.ok) throw new Error(`HTTP ${finalRes.status}`);
  return finalRes.json();
}

/**
 * Fetch `/api/v1/anime/{mid}.json` for modal hydration.
 * @param {string} basePrefix
 * @param {string} mid
 * @returns {Promise<any>}
 */
export async function fetchAnimeDetailJson(basePrefix, mid) {
  try {
    const r = await fetch(`${basePrefix}/api/v1/anime/${mid}.json`);
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}
