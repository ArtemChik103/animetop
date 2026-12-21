/**
 * Lightweight RU/EN i18n dictionary for AnimeTop UI chrome.
 * Zero heavy dependencies; persisted in localStorage under `animetop_lang`.
 */

export const I18N = {
  ru: {
    brandSubtitle: 'Аудит сезонов и Топ-250',
    catalog: 'Каталог',
    franchises: 'Франшизы',
    creators: 'Создатели',
    lab: 'Лаборатория',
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
    allGenres: 'Все жанры',
    allStudios: 'Все студии',
    allTiers: 'Все тиры',
    onePerFranchise: '1 запись на франшизу',
    newOnly: 'Только новинки сезона',
    presetCurator: 'Кураторский',
    presetCritics: 'Выбор критиков',
    presetReviews: 'Голос критиков',
    presetHof: 'Зал славы',
    viewTable: 'Таблица',
    viewGrid: 'Карточки',
    exportJson: 'JSON',
    exportXml: 'XML Экспорт',
    backToDashboard: '← В дашборд',
  },
  en: {
    brandSubtitle: 'Season Audit & Top-250',
    catalog: 'Catalog',
    franchises: 'Franchises',
    creators: 'Creators',
    lab: 'Open Lab',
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
    allGenres: 'All genres',
    allStudios: 'All studios',
    allTiers: 'All tiers',
    onePerFranchise: '1 per franchise',
    newOnly: 'New only',
    presetCurator: 'Curator',
    presetCritics: 'Critics Choice',
    presetReviews: 'Reviews First',
    presetHof: 'Hall of Fame',
    viewTable: 'Table',
    viewGrid: 'Grid',
    exportJson: 'JSON',
    exportXml: 'XML Export',
    backToDashboard: '← Dashboard',
  },
};

/** @param {'ru'|'en'} lang @param {keyof typeof I18N['ru']} key */
export function tr(lang, key) {
  return I18N[lang]?.[key] ?? I18N.ru[key] ?? key;
}

/** @returns {'ru'|'en'} */
export function loadLang() {
  try {
    if (typeof window !== 'undefined') {
      const qLang = new URLSearchParams(window.location.search).get('lang');
      if (qLang === 'en' || qLang === 'ru') {
        document.documentElement.lang = qLang;
        return qLang;
      }
    }
    const v = localStorage.getItem('animetop_lang');
    const resolved = v === 'en' ? 'en' : 'ru';
    if (typeof document !== 'undefined') document.documentElement.lang = resolved;
    return resolved;
  } catch {
    return 'ru';
  }
}

/** @param {'ru'|'en'} lang */
export function saveLang(lang) {
  const resolved = lang === 'en' ? 'en' : 'ru';
  try {
    localStorage.setItem('animetop_lang', resolved);
    if (typeof document !== 'undefined') document.documentElement.lang = resolved;
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      url.searchParams.set('lang', resolved);
      window.history.replaceState({}, '', url.toString());
    }
  } catch {
    // ignore storage errors
  }
}
