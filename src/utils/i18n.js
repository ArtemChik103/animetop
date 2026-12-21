/**
 * Lightweight RU/EN i18n dictionary for AnimeTop UI chrome.
 * Zero heavy dependencies; persisted in localStorage under `animetop_lang`.
 */

export const I18N = {
  ru: {
    brandSubtitle: 'Аудит сезонов и Топ-250',
    catalog: 'Каталог',
    franchises: 'Франшизы',
    formula: 'Методология CQI',
    weeklyMovers: 'Изменения недели',
    shareLink: 'Поделиться',
    copied: 'Ссылка скопирована!',
    analyzed: 'Проанализировано',
    leader: '#1 Лидер коллекции',
    dppPick: 'DPP-подборка',
    avgCqi: 'Средний Honest CQI',
    rank: 'Ранг',
    titleStudio: 'Тайтл / Студия',
    delta: 'Δ Дельта',
    retention: 'Удержание',
    cri: 'CRI Резонанс',
    verdict: 'Вердикт / EDT',
    actions: 'Действия',
    searchPlaceholder: 'Быстрый поиск по названию, студии или жанру...',
    resetFilters: 'Сбросить все фильтры',
    noResults: 'По выбранным фильтрам тайтлы не найдены',
    tasteMatch: 'Совпадение вкусов',
    copyTasteLink: 'Ссылка на мой вкус',
  },
  en: {
    brandSubtitle: 'Season Audit & Top-250',
    catalog: 'Catalog',
    franchises: 'Franchises',
    formula: 'Methodology',
    weeklyMovers: 'Weekly Movers',
    shareLink: 'Share',
    copied: 'Link copied!',
    analyzed: 'Analyzed',
    leader: '#1 Collection Leader',
    dppPick: 'DPP Picks',
    avgCqi: 'Avg Honest CQI',
    rank: 'Rank',
    titleStudio: 'Title / Studio',
    delta: 'Δ Delta',
    retention: 'Retention',
    cri: 'CRI Resonance',
    verdict: 'Verdict / EDT',
    actions: 'Actions',
    searchPlaceholder: 'Quick search by title, studio, or genre...',
    resetFilters: 'Reset all filters',
    noResults: 'No titles match the current filters',
    tasteMatch: 'Taste Match',
    copyTasteLink: 'Share My Taste',
  },
};

/** @param {'ru'|'en'} lang @param {keyof typeof I18N['ru']} key */
export function tr(lang, key) {
  return I18N[lang]?.[key] ?? I18N.ru[key] ?? key;
}

/** @returns {'ru'|'en'} */
export function loadLang() {
  try {
    const v = localStorage.getItem('animetop_lang');
    return v === 'en' ? 'en' : 'ru';
  } catch {
    return 'ru';
  }
}

/** @param {'ru'|'en'} lang */
export function saveLang(lang) {
  try {
    localStorage.setItem('animetop_lang', lang === 'en' ? 'en' : 'ru');
  } catch {
    // ignore storage errors
  }
}
