/**
 * Robust image fallback and SVG poster generator for AnimeTop.
 * Ensures zero broken images across all tables, grids, and modals.
 */

/** @type {Record<string, [string, string, string]>} */
const GENRE_GRADIENTS = {
  Action: ['#1e1b4b', '#431407', '#ef4444'],
  Adventure: ['#0f172a', '#14532d', '#22c55e'],
  Comedy: ['#1e1b4b', '#713f12', '#eab308'],
  Drama: ['#0f172a', '#3b0764', '#a855f7'],
  Fantasy: ['#1e1b4b', '#2e1065', '#8b5cf6'],
  Romance: ['#1e1b4b', '#701a75', '#ec4899'],
  'Sci-Fi': ['#082f49', '#1e1b4b', '#06b6d4'],
  Suspense: ['#09090b', '#27272a', '#71717a'],
  Default: ['#0f172a', '#1e1b4b', '#6366f1']
};

/**
 * Extracts up to 3 uppercase initials from an anime title.
 * @param {string} [title='']
 * @returns {string}
 */
export function getInitials(title = '') {
  if (!title) return 'AT';
  const words = title.replace(/[^a-zA-Z0-9\s]/g, '').trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return 'AT';
  if (words.length === 1) return words[0].slice(0, 3).toUpperCase();
  return words.slice(0, 3).map((w) => w[0]).join('').toUpperCase();
}

/**
 * Generates an encoded inline SVG data-URI poster fallback.
 * @param {string} [title='Anime']
 * @param {string} [genre='Default']
 * @param {string} [studio='']
 * @returns {string}
 */
export function getPosterPlaceholder(title = 'Anime', genre = 'Default', studio = '') {
  const [bgStart, bgMid, accent] = GENRE_GRADIENTS[genre] || GENRE_GRADIENTS.Default;
  const initials = getInitials(title);
  const cleanTitle = (title || 'Anime').slice(0, 28).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const cleanStudio = (studio || genre || 'AnimeTop').slice(0, 20).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="300" height="420" viewBox="0 0 300 420">
    <defs>
      <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="${bgStart}" />
        <stop offset="60%" stop-color="${bgMid}" />
        <stop offset="100%" stop-color="#05070c" />
      </linearGradient>
      <linearGradient id="glow" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="${accent}" stop-opacity="0.35" />
        <stop offset="100%" stop-color="${accent}" stop-opacity="0" />
      </linearGradient>
    </defs>
    <rect width="300" height="420" fill="url(#bg)" rx="12" />
    <circle cx="150" cy="170" r="110" fill="url(#glow)" />
    <rect x="15" y="15" width="270" height="390" fill="none" stroke="${accent}" stroke-opacity="0.25" stroke-width="1.5" rx="8" />
    <circle cx="150" cy="170" r="58" fill="#080c14" fill-opacity="0.75" stroke="${accent}" stroke-opacity="0.4" stroke-width="2" />
    <text x="150" y="182" font-family="system-ui, -apple-system, sans-serif" font-size="34" font-weight="900" fill="#ffffff" text-anchor="middle" letter-spacing="2">${initials}</text>
    <text x="150" y="325" font-family="system-ui, -apple-system, sans-serif" font-size="14" font-weight="800" fill="#f8fafc" text-anchor="middle">${cleanTitle}</text>
    <text x="150" y="348" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="600" fill="${accent}" text-anchor="middle" letter-spacing="1">${cleanStudio.toUpperCase()}</text>
    <rect x="95" y="372" width="110" height="18" rx="9" fill="#0f172a" fill-opacity="0.8" stroke="${accent}" stroke-opacity="0.3" stroke-width="1" />
    <text x="150" y="384.5" font-family="system-ui, -apple-system, sans-serif" font-size="8.5" font-weight="700" fill="#94a3b8" text-anchor="middle">HONEST CQI v1.7</text>
  </svg>`;

  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

/**
 * Idempotently resolves a local poster path under any deployment basePrefix.
 * Prevents double prefixing like `/animetop/animetop/posters/...`.
 * When `toWebp` is true, rewrites local `/posters/*.jpg` paths to `.webp` for production builds.
 * @param {string | undefined | null} raw
 * @param {string} [basePrefix='']
 * @param {boolean} [toWebp=false]
 * @returns {string}
 */
export function resolvePosterUrl(raw, basePrefix = '', toWebp = false) {
  const s = String(raw || '').trim();
  if (!s) return '';
  if (/^https?:\/\//i.test(s) || s.startsWith('data:')) return s;
  const cleanBase = String(basePrefix || '').replace(/\/+$/, '');
  const isLocalPoster =
    s.startsWith('/posters/') || (Boolean(cleanBase) && s.startsWith(`${cleanBase}/posters/`));
  const normalized = toWebp && isLocalPoster ? s.replace(/\.jpg$/i, '.webp') : s;
  if (!cleanBase) return normalized;
  if (normalized.startsWith(`${cleanBase}/`)) return normalized;
  if (normalized.startsWith('/posters/')) return `${cleanBase}${normalized}`;
  return normalized;
}

/**
 * Replaces broken <img> src with an SVG placeholder once per element.
 * @param {{ currentTarget?: HTMLImageElement | null }} e
 * @param {string} [title='Anime']
 * @param {string} [genre='Default']
 * @param {string} [studio='']
 */
export function handleImageError(e, title, genre, studio) {
  if (e && e.currentTarget) {
    e.currentTarget.onerror = null;
    e.currentTarget.src = getPosterPlaceholder(title, genre, studio);
  }
}
