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
    compare1v1: 'Сравнить 1v1',
    embedHeading: 'Встроить карточку / SVG-бейдж',
    catalogHeading: 'Глобальный каталог',
    catalogSubtitle: 'Все тайтлы из Топ-250 всех времён, классических эпох (1970–2019), годовых топов (2020–2026) и сезонов 2026 года в одном фильтруемом архиве с мульти-тегами и вайбами AniList.',
    creatorsHeading: 'Режиссёры, композиторы и сценаристы',
    creatorsSubtitle: 'Средний Honest CQI, дельта к MAL и «автор vs медиана студии» для создателей с минимум 2 тайтлами в архиве AnimeTop.',
    duosHeading: 'Дуэты «Режиссёр × Студия»',
    topDirectors: 'Топ режиссёров',
    topComposers: 'Топ композиторов',
    topWriters: 'Топ сценаристов / Series Composition',
    franchisesHeading: 'Франшизы и порядок просмотра',
    labHeading: 'Открытая лаборатория Honest CQI',
    labSubtitle: 'Честная статистическая проверка без подгонки под константу: где текстовые рецензии дают доказанный прирост (p < 0.05 на нише <400K), где редакционная надбавка осознанно уводит ранг от восточного среднего и как оценки выживают спустя 5+ лет.',
    bootstrapHeading: '95% доверительные интервалы Δρ (2000x paired bootstrap)',
    biggestLifts: 'Недооценённые на MAL (макс. +Δ)',
    biggestDrops: 'Переоценённые на MAL (макс. −Δ)',
    winterRadarTitle: 'Предсезонный радар: Зима 2027 (по авторам, студиям и приквелам)',
    winterRadarDesc: 'Прогноз не является Honest CQI — это индекс ожиданий по трек-рекорду команды и воронки сиквелов.',
    showRadar: 'Показать радар Зимы 2027',
    hideRadar: 'Скрыть радар',
    checklistProgress: 'Прогресс просмотра по архиву',
    shareSelection: 'Поделиться подборкой',
    modalTabOverview: 'Обзор и Водопад CQI',
    modalTabAspects: '5-Осевой профиль (ABSA)',
    modalTabStats: 'Гистограмма 1–10 и Удержание',
    modalTabFranchise: 'Франшиза и Ожидания (EDT)',
    modalTabCultural: 'Кросс-платформа и Отзывы',
    closeLabel: 'Закрыть',
    compareTitle: 'Сравнение тайтлов 1v1 (Head-to-Head)',
    compareSubtitle: 'Сравните метрики Honest CQI, удержание аудитории и аспекты.',
    watchlistTitle: 'Мои просмотры (100% локально)',
    formulaTitle: 'Математическая спецификация Honest CQI',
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
    compare1v1: 'Compare 1v1',
    embedHeading: 'Embed Widget / SVG Badge',
    catalogHeading: 'Global Catalog',
    catalogSubtitle: 'All titles across All-Time Top-250, classic eras (1970–2019), annual rankings (2020–2026), and 2026 seasons in one filterable archive with AniList tags and vibes.',
    creatorsHeading: 'Directors, Composers & Writers',
    creatorsSubtitle: 'Average Honest CQI, Δ vs MAL, and creator vs studio median across staff with at least 2 archived titles.',
    duosHeading: 'Director × Studio Duos',
    topDirectors: 'Top Directors',
    topComposers: 'Top Composers',
    topWriters: 'Top Writers / Series Composition',
    franchisesHeading: 'Franchises & Watch Order',
    labHeading: 'Honest CQI Open Validation Lab',
    labSubtitle: 'Transparent zero-leakage validation: where text reviews prove statistically significant lift (p < 0.05 on niche <400K), where editorial tilt deliberately shifts away from eastern averages, and 5-year rating survival.',
    bootstrapHeading: '95% Confidence Intervals Δρ (2000x paired bootstrap)',
    biggestLifts: 'Undervalued on MAL (max +Δ)',
    biggestDrops: 'Overvalued on MAL (max −Δ)',
    winterRadarTitle: 'Pre-Season Radar: Winter 2027 (Staff, Studio & Prequel Pedigree)',
    winterRadarDesc: 'Not an Honest CQI score — summarizes historical pedigree only before airing.',
    showRadar: 'Show Winter 2027 Radar',
    hideRadar: 'Hide Radar',
    checklistProgress: 'Archive Watch Progress',
    shareSelection: 'Share selection',
    modalTabOverview: 'Overview & CQI Waterfall',
    modalTabAspects: '5D Aspects (ABSA)',
    modalTabStats: '1–10 Histogram & Retention',
    modalTabFranchise: 'Franchise & EDT',
    modalTabCultural: 'Cross-Platform & Reviews',
    closeLabel: 'Close',
    compareTitle: 'Head-to-Head 1v1 Comparison',
    compareSubtitle: 'Compare Honest CQI metrics, audience retention, and 5D aspects.',
    watchlistTitle: 'My Watchlist (100% local)',
    formulaTitle: 'Honest CQI Methodology & Formulas',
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
