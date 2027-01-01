/**
 * Pure bootstrap helpers extracted from App.svelte (v1.74.0).
 * Keeps URL/localStorage parsing and fallback metadata outside component reactivity.
 */

export const DEFAULT_COLLECTION_FALLBACK = {
  id: '2026-summer',
  label: 'Лето 2026',
  group: 'season_2026',
  status_badge: 'Канонический аудит',
  description:
    'Сезонный аудит Лета 2026: Re:ZERO 4, Steel Ball Run, Блич ТКВ: Бедствие, Неправильная память, Реинкарнация безработного 3 и Агент времени 3.',
};

export function loadSavedBookmarks() {
  try {
    const saved = localStorage.getItem('animetop_bookmarks');
    if (saved) {
      const parsed = JSON.parse(saved);
      if (Array.isArray(parsed)) return parsed;
    }
  } catch {
    // ignore storage errors
  }
  return [];
}

export function resolveInitialLang(initialLang = 'en') {
  if (typeof window !== 'undefined') {
    const qLangParam = new URLSearchParams(window.location.search).get('lang');
    if (qLangParam === 'ru' || qLangParam === 'en') return qLangParam;
  }
  return initialLang === 'ru' ? 'ru' : 'en';
}

/**
 * @param {any} initial
 * @param {() => any} loadSavedFn
 * @param {(cw: { wRev: number, wCur: number, wSeq: number }) => void} saveFn
 */
export function resolveInitialCustomWeights(initial, loadSavedFn, saveFn) {
  if (initial.wRev != null || initial.wCur != null || initial.wSeq != null) {
    const cw = {
      wRev: initial.wRev ?? 1.0,
      wCur: initial.wCur ?? 1.0,
      wSeq: initial.wSeq ?? 1.0,
    };
    saveFn(cw);
    return cw;
  }
  return loadSavedFn() || null;
}

export function buildEmptyFilterState() {
  return {
    searchQuery: '',
    selectedGenre: 'all',
    selectedStudio: 'all',
    selectedOrigin: 'all',
    selectedTier: 'all',
    selectedConf: 'all',
    newOnly: false,
    hideMvShorts: false,
  };
}
