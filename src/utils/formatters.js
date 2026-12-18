/**
 * Shared formatting and localization helpers for the AnimeTop UI.
 */

/**
 * Returns the grammatically correct Russian plural form for "тайтл".
 * @param {number} n
 * @returns {string}
 */
export function pluralizeTitles(n) {
  const num = Math.abs(Math.trunc(Number(n) || 0));
  const mod100 = num % 100;
  const mod10 = num % 10;
  if (mod100 >= 11 && mod100 <= 19) return 'тайтлов';
  if (mod10 === 1) return 'тайтл';
  if (mod10 >= 2 && mod10 <= 4) return 'тайтла';
  return 'тайтлов';
}

/**
 * Formats an audience/member count cleanly for compact UI display.
 * @param {number | null | undefined} count
 * @returns {string}
 */
export function formatMembers(count) {
  const n = Number(count);
  if (!Number.isFinite(n) || n <= 0) return '—';
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${Math.round(n / 1_000)}K`;
  return String(Math.round(n));
}

/**
 * Strips decorative emoji characters and fixes orphaned spacing before closing parens.
 * @param {string | null | undefined} text
 * @returns {string}
 */
export function cleanBadgeText(text) {
  if (!text) return '';
  return String(text)
    .replace(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE0F]/gu, '')
    .replace(/\s+\)/g, ')')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

/** @type {Record<string, string>} */
export const ASPECT_LABELS_RU = {
  plot: 'Сюжет',
  story: 'Сюжет',
  animation: 'Анимация',
  sound: 'Звук',
  characters: 'Персонажи',
  pacing: 'Темп',
};

/**
 * Translates an aspect key to its Russian display label.
 * @param {string} key
 * @returns {string}
 */
export function formatAspectLabel(key) {
  return ASPECT_LABELS_RU[String(key || '').toLowerCase()] || key;
}
