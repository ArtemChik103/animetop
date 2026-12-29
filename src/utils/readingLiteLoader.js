/** Shared singleton client loader for reading_lite.json + lazy reading_text.json sidecar across Reading Edition islands. */

/** @type {Map<string, Promise<any[]>>} */
const _cache = new Map();
/** @type {Map<string, Promise<Record<string, { w?: string, we?: string }>>>} */
const _textCache = new Map();

/**
 * Fetch reading_text.json once per basePrefix.
 * @param {string} [basePrefix]
 * @returns {Promise<Record<string, { w?: string, we?: string }>>}
 */
export function loadReadingText(basePrefix = '') {
  const url = `${basePrefix}/data/reading_text.json`;
  const existing = _textCache.get(url);
  if (existing) return existing;
  const p = fetch(url)
    .then((r) => (r.ok ? r.json() : {}))
    .then((d) =>
      d && typeof d === 'object' && !Array.isArray(d)
        ? /** @type {Record<string, { w?: string, we?: string }>} */ (d)
        : {}
    )
    .catch(() => /** @type {Record<string, { w?: string, we?: string }>} */ ({}));
  _textCache.set(url, p);
  return p;
}

/**
 * Merge lazy reading_text.json (`w` -> `why_loved`, `we` -> `why_loved_en`) into reading rows.
 * @param {any[]} rows
 * @param {Record<string, { w?: string, we?: string }>} textMap
 * @returns {any[]}
 */
export function mergeReadingText(rows, textMap) {
  if (!Array.isArray(rows) || !textMap || typeof textMap !== 'object') return rows;
  return rows.map((row) => {
    const t = textMap[String(row?.id ?? '')];
    if (!t) return row;
    if (row.why_loved && row.why_loved_en) return row;
    return {
      ...row,
      ...(t.w && !row.why_loved ? { why_loved: t.w } : {}),
      ...(t.we && !row.why_loved_en ? { why_loved_en: t.we } : {}),
    };
  });
}

/**
 * Fetch reading_lite.json once per basePrefix, lazily hydrate prose from reading_text.json,
 * and share the resolved array across islands.
 * @param {string} [basePrefix]
 * @returns {Promise<any[]>}
 */
export function loadReadingLite(basePrefix = '') {
  const url = `${basePrefix}/data/reading_lite.json`;
  const existing = _cache.get(url);
  if (existing) return existing;
  const p = Promise.all([
    fetch(url)
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => (Array.isArray(d) ? d : []))
      .catch(() => []),
    loadReadingText(basePrefix),
  ]).then(([rows, textMap]) => mergeReadingText(rows, textMap));
  _cache.set(url, p);
  return p;
}
