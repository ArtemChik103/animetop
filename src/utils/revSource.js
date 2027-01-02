/**
 * Compact review-source provenance metadata for Honest CQI transparency pills.
 * Codes come from public/data/rev_source_map.json:
 *   S = legacy Jikan supplement only
 *   B = both legacy Jikan supplement & live MAL sort=newest
 *   N = live MAL sort=newest only
 *   "" / undefined = no cached MAL review supplement
 */
/**
 * @param {string | null | undefined} code
 * @param {'en' | 'ru'} [lang]
 */
export function describeRevSource(code, lang = 'en') {
  const isEn = lang === 'en';
  if (code === 'N') {
    return {
      code: 'N',
      label: isEn ? 'Rev: Live newest' : 'Отзывы: живые newest',
      short: 'Rev: Newest',
      tone: 'amber',
      title: isEn
        ? 'Reviews sourced solely from live MAL HTML sort=newest cache (zero legacy Jikan archive).'
        : 'Отзывы только из живого HTML-кэша MAL sort=newest (без старого архива Jikan).',
    };
  }
  if (code === 'B') {
    return {
      code: 'B',
      label: isEn ? 'Rev: Mixed (Jikan+Live)' : 'Отзывы: Jikan+Live',
      short: 'Rev: Mixed',
      tone: 'cyan',
      title: isEn
        ? 'Both legacy Jikan archive and live MAL sort=newest cache are present for this title.'
        : 'Для тайтла есть и старый архив Jikan, и живой кэш MAL sort=newest.',
    };
  }
  if (code === 'S') {
    return {
      code: 'S',
      label: isEn ? 'Rev: Legacy Jikan' : 'Отзывы: архив Jikan',
      short: 'Rev: Jikan',
      tone: 'emerald',
      title: isEn
        ? 'Reviews sourced from the warmer legacy Jikan archive (see v1.82–v1.83 scraper-era confound audit).'
        : 'Отзывы из старого более тёплого архива Jikan (см. аудит артефакта v1.82–v1.83).',
    };
  }
  return {
    code: '0',
    label: isEn ? 'Rev: None cached' : 'Отзывы: нет кэша',
    short: 'Rev: None',
    tone: 'slate',
    title: isEn
      ? 'No cached MAL review supplement; rev_adj is not driven by supplement reviews.'
      : 'Нет кэшированных отзывов MAL; поправка rev_adj не опирается на дополнение.',
  };
}
