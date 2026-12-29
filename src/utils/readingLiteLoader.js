/** Shared singleton client loader for reading_lite.json across Reading Edition islands. */

/** @type {Map<string, Promise<any[]>>} */
const _cache = new Map();

/**
 * Fetch reading_lite.json once per basePrefix and share the resolved array across islands.
 * @param {string} [basePrefix]
 * @returns {Promise<any[]>}
 */
export function loadReadingLite(basePrefix = '') {
  const url = `${basePrefix}/data/reading_lite.json`;
  const existing = _cache.get(url);
  if (existing) return existing;
  const p = fetch(url)
    .then((r) => (r.ok ? r.json() : []))
    .then((d) => (Array.isArray(d) ? d : []))
    .catch(() => []);
  _cache.set(url, p);
  return p;
}
