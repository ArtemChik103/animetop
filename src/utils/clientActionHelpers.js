/**
 * Helper actions extracted from App.svelte and GlobalCatalogView.svelte to keep
 * top-level components compact and focused on reactivity/layout.
 */

/**
 * Copy a URL string to clipboard if available (non-fatal).
 * @param {string} url
 */
export function copyTextSafe(url) {
  try {
    if (url && typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(url).catch(() => {});
    }
  } catch {
    // ignore clipboard restrictions
  }
}

/**
 * Trigger a browser download for a JSON object payload.
 * @param {any} payload
 * @param {string} filename
 */
export function downloadJsonFile(payload, filename) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Compute era-bucket completion progress for the GlobalCatalog archive bars.
 * @param {Array<any>} allItems
 * @param {Array<{ id: string, label?: string, [k: string]: any }>} eraBuckets
 * @param {Set<string>} watchedSet
 */
export function computeEraProgress(allItems, eraBuckets, watchedSet) {
  return eraBuckets
    .map((b) => {
      let total = 0;
      let seen = 0;
      for (const it of allItems) {
        const cols = Array.isArray(it.collections) ? it.collections : [];
        if (cols.includes(b.id)) {
          total++;
          if (watchedSet.has(String(it.mal_id || it.id))) seen++;
        }
      }
      return { ...b, total, seen, pct: total > 0 ? Math.round((seen / total) * 100) : 0 };
    })
    .filter((b) => b.total > 0);
}
