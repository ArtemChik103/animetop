/**
 * Shared constants and pure backup/progress helpers extracted from GlobalCatalogView.svelte.
 */

export const ERA_BUCKETS = [
  { id: 'all-time', ru: 'Топ-250', en: 'Top-250' },
  { id: 'era-classic', ru: 'Классика', en: 'Classic' },
  { id: 'era-2000s', ru: '2000-е', en: '2000s' },
  { id: 'era-2010s', ru: '2010-е', en: '2010s' },
  { id: '2026-year', ru: '2026', en: '2026' },
  { id: 'movies-top', ru: 'Фильмы', en: 'Movies' },
  { id: 'niche-gems', ru: 'Ниша', en: 'Niche' },
  { id: 'donghua-top', ru: 'Дунхуа', en: 'Donghua' },
];

export const TROPE_LABELS = {
  time_loop: 'Таймлуп',
  political_drama: 'Политика и интриги',
  coming_of_age: 'Взросление',
  iyashikei_comfort: 'Уют / ияшикей',
  philosophical: 'Философия',
  found_family: 'Обретённая семья',
  historical_epic: 'Исторический эпос',
  anti_hero: 'Антигерой',
  mystery_detective: 'Детектив',
  grounded_sports: 'Реалистичный спорт',
  workplace_adult: 'Взрослые герои / работа',
  surreal_comedy: 'Сюрреализм / мета-юмор',
  war_military: 'Военная драма',
  cultivation_donghua: 'Культивация',
  isekai_cheat: 'Исекай',
  harem_fanservice: 'Гарем / этти',
  magic_school: 'Магическая академия',
  edgy_grimdark: 'Гримдарк',
  dense_protagonist: 'Наивный ГГ',
};

export const TROPE_LABELS_EN = {
  time_loop: 'Time Loop',
  political_drama: 'Politics & Intrigue',
  coming_of_age: 'Coming of Age',
  iyashikei_comfort: 'Iyashikei / Comfort',
  philosophical: 'Philosophical',
  found_family: 'Found Family',
  historical_epic: 'Historical Epic',
  anti_hero: 'Anti-Hero',
  mystery_detective: 'Mystery / Detective',
  grounded_sports: 'Grounded Sports',
  workplace_adult: 'Adult Cast / Workplace',
  surreal_comedy: 'Surreal / Meta Comedy',
  war_military: 'War / Military',
  cultivation_donghua: 'Cultivation',
  isekai_cheat: 'Isekai',
  harem_fanservice: 'Harem / Fanservice',
  magic_school: 'Magic School',
  edgy_grimdark: 'Grimdark',
  dense_protagonist: 'Dense Protagonist',
};

/**
 * Builds the local-first JSON backup payload from localStorage.
 * @param {string} lang
 */
export function buildCatalogBackupPayload(lang) {
  return {
    app: 'animetop',
    schema: 1,
    exportedAt: new Date().toISOString(),
    watchlist: JSON.parse(localStorage.getItem('animetop_watchlist') || '{"entries":{}}'),
    bookmarks: JSON.parse(localStorage.getItem('animetop_bookmarks') || '[]'),
    lang: localStorage.getItem('animetop_lang') || lang,
    versusBestStreak: Number(localStorage.getItem('animetop_versus_best_streak') || '0'),
  };
}

/**
 * Parses and persists a backup JSON string into localStorage, returning the restored watched Set.
 * @param {string} rawText
 * @returns {{ ok: true, watchedSet: Set<string> } | { ok: false, reason: 'invalid' | 'parse' }}
 */
export function restoreCatalogBackup(rawText) {
  try {
    const data = JSON.parse(String(rawText || '{}'));
    if (data?.app !== 'animetop' && !data?.watchlist) {
      return { ok: false, reason: 'invalid' };
    }
    const entries = data.watchlist?.entries || {};
    localStorage.setItem(
      'animetop_watchlist',
      JSON.stringify({ entries, updatedAt: data.watchlist?.updatedAt || new Date().toISOString() })
    );
    if (Array.isArray(data.bookmarks)) localStorage.setItem('animetop_bookmarks', JSON.stringify(data.bookmarks));
    if (data.lang === 'en' || data.lang === 'ru') localStorage.setItem('animetop_lang', data.lang);
    if (Number.isFinite(Number(data.versusBestStreak)) && Number(data.versusBestStreak) > 0) {
      localStorage.setItem('animetop_versus_best_streak', String(Math.floor(Number(data.versusBestStreak))));
    }
    const next = new Set();
    for (const [k, v] of Object.entries(entries)) {
      if (v && v.status !== 'Plan to Watch') next.add(String(k));
    }
    return { ok: true, watchedSet: next };
  } catch {
    return { ok: false, reason: 'parse' };
  }
}
