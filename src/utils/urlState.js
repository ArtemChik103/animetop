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
  if (preset && ['curator', 'critics', 'reviews_first', 'hall_of_fame'].includes(preset)) state.preset = preset;
  const view = p.get('view');
  if (view && ['table', 'grid', 'topology', 'whatif', 'analytics', 'gems', 'clash', 'timetest', 'hyperadar'].includes(view)) state.view = view;
  if (p.get('dedup') === '1') state.dedup = true;
  if (p.get('dedup') === '0') state.dedup = false;
  if (p.get('newOnly') === '1') state.newOnly = true;
  if (p.get('hideWatched') === '1') state.hideWatched = true;
  if (p.get('hideMv') === '1') state.hideMv = true;
  if (p.get('rev') === '0') state.includeRevAdj = false;
  const wRev = p.get('w_rev');
  if (wRev !== null && Number.isFinite(Number(wRev))) state.wRev = Math.max(0, Math.min(2.5, Number(wRev)));
  const wCur = p.get('w_cur');
  if (wCur !== null && Number.isFinite(Number(wCur))) state.wCur = Math.max(0, Math.min(1.5, Number(wCur)));
  const wSeq = p.get('w_seq');
  if (wSeq !== null && Number.isFinite(Number(wSeq))) state.wSeq = Math.max(0, Math.min(1.5, Number(wSeq)));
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
  const lang = p.get('lang');
  if (lang === 'en' || lang === 'ru') state.lang = lang;
  return state;
}

/**
 * @param {Record<string, any>} state
 * @returns {string}
 */
export function writeUrlState(state) {
  if (typeof window === 'undefined') return '';
  const curParams = new URLSearchParams(window.location.search);
  const p = new URLSearchParams();
  const langVal = state.lang || curParams.get('lang');
  if (langVal === 'en') p.set('lang', 'en');
  if (state.col && state.col !== '2026-summer') p.set('col', state.col);
  if (state.preset && state.preset !== 'curator') p.set('preset', state.preset);
  if (state.view && state.view !== 'table') p.set('view', state.view);
  if (state.dedup) p.set('dedup', '1');
  if (state.newOnly) p.set('newOnly', '1');
  if (state.hideWatched) p.set('hideWatched', '1');
  if (state.hideMv) p.set('hideMv', '1');
  if (state.includeRevAdj === false) p.set('rev', '0');
  if (state.wRev != null && Math.abs(Number(state.wRev) - 1.0) > 0.01) p.set('w_rev', Number(state.wRev).toFixed(2));
  if (state.wCur != null && Math.abs(Number(state.wCur) - 1.0) > 0.01) p.set('w_cur', Number(state.wCur).toFixed(2));
  if (state.wSeq != null && Math.abs(Number(state.wSeq) - 1.0) > 0.01) p.set('w_seq', Number(state.wSeq).toFixed(2));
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
