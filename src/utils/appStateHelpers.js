/**
 * Pure state-merging and URL-resolution helpers extracted from App.svelte
 * to eliminate duplicated preset/modal hydration logic and enable unit testing.
 */

import { rebuildShapWaterfall } from './formatters.js';

const DEFAULT_PRESETS = new Set(['curator', 'curator_eb', 'safe_lcb']);

/**
 * Applies active preset scores and rebuilds SHAP waterfall when switching away from default curator lenses.
 * Preserves collection-scoped rank and kemeny_rank so global detail payloads do not clobber seasonal ranks.
 * @param {any} baseItem
 * @param {any} detailItem
 * @param {string} activePreset
 * @returns {any}
 */
export function mergeModalDetailWithPreset(baseItem, detailItem, activePreset) {
  const merged = {
    ...baseItem,
    ...detailItem,
    _detailHydrated: true,
    rank: baseItem?.rank ?? detailItem?.rank,
    kemeny_rank: baseItem?.kemeny_rank ?? detailItem?.kemeny_rank,
  };
  const ps = merged.preset_scores?.[activePreset];
  if (ps && !DEFAULT_PRESETS.has(activePreset)) {
    return {
      ...merged,
      ...ps,
      cultural: {
        ...(merged.cultural || {}),
        west_share: ps.west_share ?? merged.cultural?.west_share,
        east_share: ps.east_share ?? merged.cultural?.east_share,
      },
      shap: rebuildShapWaterfall(merged, ps),
    };
  }
  return merged;
}

/**
 * Resolves compact lite & full JSON URLs for a collection ID using manifest metadata and base prefix.
 * @param {Array<any>} manifest
 * @param {string} id
 * @param {string} basePrefix
 * @returns {{ liteUrl: string, fullUrl: string }}
 */
export function resolveCollectionUrls(manifest, id, basePrefix) {
  const meta = manifest.find((c) => c.id === id);
  const rawUrl = meta?.url || `/data/collections/${id}.json`;
  const liteRawUrl = rawUrl.replace('/data/collections/', '/data/collections_lite/');
  const liteUrl = liteRawUrl.startsWith('/') ? `${basePrefix}${liteRawUrl}` : liteRawUrl;
  const fullUrl = rawUrl.startsWith('/') ? `${basePrefix}${rawUrl}` : rawUrl;
  return { liteUrl, fullUrl };
}
