/**
 * Bidirectional URL query-param state helper for shareable deep-links.
 * Format: ?col=all-time&preset=curator&dedup=1&view=analytics&anime=820&compare=820,5114
 */

/**
 * @returns {Record<string, any>}
 */
export function readUrlState() {
  if (typeof window === 'undefined') return {};
  const p = new URLSearchParams(window.location.search);
  /** @type {Record<string, any>} */
  const state = {};
  const col = p.get('col');
  if (col) state.col = col;
  const preset = p.get('preset');
  if (preset && ['curator', 'critics', 'hall_of_fame'].includes(preset)) state.preset = preset;
  const view = p.get('view');
  if (view && ['table', 'grid', 'topology', 'whatif', 'analytics'].includes(view)) state.view = view;
  if (p.get('dedup') === '1') state.dedup = true;
  if (p.get('dedup') === '0') state.dedup = false;
  if (p.get('hideWatched') === '1') state.hideWatched = true;
  const q = p.get('q');
  if (q) state.q = q;
  const genre = p.get('genre');
  if (genre) state.genre = genre;
  const studio = p.get('studio');
  if (studio) state.studio = studio;
  const origin = p.get('origin');
  if (origin) state.origin = origin;
  const anime = p.get('anime');
  if (anime) state.anime = anime;
  const compareRaw = p.get('compare');
  if (compareRaw) {
    state.compare = compareRaw.split(',').map((s) => s.trim()).filter(Boolean).slice(0, 2);
  }
  return state;
}

/**
 * @param {Record<string, any>} state
 * @returns {string}
 */
export function writeUrlState(state) {
  if (typeof window === 'undefined') return '';
  const p = new URLSearchParams();
  if (state.col && state.col !== '2026-summer') p.set('col', state.col);
  if (state.preset && state.preset !== 'curator') p.set('preset', state.preset);
  if (state.view && state.view !== 'table') p.set('view', state.view);
  if (state.dedup) p.set('dedup', '1');
  if (state.hideWatched) p.set('hideWatched', '1');
  if (state.q) p.set('q', state.q);
  if (state.genre && state.genre !== 'all') p.set('genre', state.genre);
  if (state.studio && state.studio !== 'all') p.set('studio', state.studio);
  if (state.origin && state.origin !== 'all') p.set('origin', state.origin);
  if (state.anime) p.set('anime', String(state.anime));
  if (Array.isArray(state.compare) && state.compare.length === 2) p.set('compare', state.compare.join(','));
  const qs = p.toString();
  const nextUrl = `${window.location.pathname}${qs ? `?${qs}` : ''}${window.location.hash}`;
  if (nextUrl !== `${window.location.pathname}${window.location.search}${window.location.hash}`) {
    window.history.replaceState({}, '', nextUrl);
  }
  return window.location.href;
}
