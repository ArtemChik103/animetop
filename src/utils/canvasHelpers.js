/**
 * Shared Canvas 2D & Blob download helpers extracted from exportCard.js.
 */

/** @param {Blob} blob @param {string} filename */
export function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** @param {CanvasRenderingContext2D} ctx @param {string} text @param {number} maxW */
export function fitText(ctx, text, maxW) {
  const s = String(text || '');
  if (ctx.measureText(s).width <= maxW) return s;
  let out = s;
  while (out.length > 3 && ctx.measureText(`${out}…`).width > maxW) {
    out = out.slice(0, -1);
  }
  return `${out}…`;
}

/**
 * Loads a same-origin poster image cleanly for Canvas 2D rendering.
 * @param {any} item
 * @returns {Promise<HTMLImageElement | null>}
 */
export function loadPosterImage(item) {
  return new Promise((resolve) => {
    const raw = item?.poster || item?.image || '';
    if (!raw || typeof Image === 'undefined') {
      resolve(null);
      return;
    }
    const metaEnv = /** @type {any} */ (import.meta)?.env;
    const base = metaEnv?.BASE_URL ? String(metaEnv.BASE_URL).replace(/\/+$/, '') : '';
    const src = raw.startsWith('/') && base && !raw.startsWith(`${base}/`) ? `${base}${raw}` : raw;
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.referrerPolicy = 'no-referrer';
    const timer = setTimeout(() => resolve(null), 2500);
    img.onload = () => {
      clearTimeout(timer);
      resolve(img);
    };
    img.onerror = () => {
      clearTimeout(timer);
      resolve(null);
    };
    img.src = src;
  });
}
