/**
 * Zero-dependency shareable PNG card & Plan-to-Watch MAL XML exporters.
 * Uses Canvas 2D directly for crisp 1200x630 social cards (Telegram/Discord/Reddit).
 */

/**
 * Generates and downloads a valid MyAnimeList <myanimelist> Plan-to-Watch XML file.
 * @param {Array<any>} items
 * @param {string} [filename]
 */
export function downloadPlanToWatchXml(items, filename = 'animetop_plan_to_watch.xml') {
  /** @param {any} s */
  const esc = (s) => String(s ?? '').replace(/[<>&'"]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' }[c] || c));
  const blocks = items.map((it) => `  <anime>
    <series_animedb_id>${esc(it.mal_id ?? it.id)}</series_animedb_id>
    <series_title><![CDATA[${String(it.en ?? it.title ?? '').replace(/\]\]>/g, '')}]]></series_title>
    <series_type>${esc(it.format_type || it.category || 'TV')}</series_type>
    <my_watched_episodes>0</my_watched_episodes>
    <my_score>0</my_score>
    <my_status>Plan to Watch</my_status>
    <my_comments><![CDATA[Honest CQI v1.3: ${(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)} (MAL ${(it.mal_score ?? 0).toFixed(2)})]]></my_comments>
    <update_on_import>1</update_on_import>
  </anime>`).join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8" ?>
<myanimelist>
  <myinfo>
    <user_export_type>1</user_export_type>
    <user_total_anime>${items.length}</user_total_anime>
  </myinfo>
${blocks}
</myanimelist>\n`;
  const blob = new Blob([xml], { type: 'application/xml;charset=utf-8' });
  triggerDownload(blob, filename);
}

/** @param {Blob} blob @param {string} filename */
function triggerDownload(blob, filename) {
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
function fitText(ctx, text, maxW) {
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
function loadPosterImage(item) {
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

/**
 * Draws a rounded-rect image cover on Canvas 2D.
 * @param {CanvasRenderingContext2D} ctx
 * @param {HTMLImageElement} img
 * @param {number} x
 * @param {number} y
 * @param {number} w
 * @param {number} h
 * @param {number} r
 */
function drawRoundedPoster(ctx, img, x, y, w, h, r) {
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
  ctx.clip();
  const scale = Math.max(w / img.naturalWidth, h / img.naturalHeight);
  const sw = w / scale;
  const sh = h / scale;
  const sx = (img.naturalWidth - sw) / 2;
  const sy = (img.naturalHeight - sh) / 2;
  ctx.drawImage(img, sx, sy, sw, sh, x, y, w, h);
  ctx.restore();
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.35)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.stroke();
}

/**
 * Renders and downloads a 1200x630 dark-mode 1v1 comparison PNG card with real posters.
 * @param {any} a
 * @param {any} b
 */
export async function downloadComparePng(a, b) {
  const [imgA, imgB] = await Promise.all([loadPosterImage(a), loadPosterImage(b)]);
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#090d1a');
  grad.addColorStop(1, '#111834');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  // Header
  ctx.fillStyle = '#818cf8';
  ctx.font = 'bold 20px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText('ANIMETOP • HONEST CQI 1V1', 56, 56);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.fillText('MAL + AniList + Bangumi + AniDB + Filmarks', 740, 56);

  // VS divider
  ctx.strokeStyle = '#334155';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(600, 96);
  ctx.lineTo(600, 550);
  ctx.stroke();

  /** @param {any} item @param {HTMLImageElement | null} img @param {number} x @param {string} accent */
  const drawSide = (item, img, x, accent) => {
    const score = Number(item.cqi_rank ?? item.cqi ?? 0);
    const mal = Number(item.mal_score ?? 0);
    const delta = score - mal;

    const pw = 126;
    const ph = 182;
    if (img) {
      drawRoundedPoster(ctx, img, x, 108, pw, ph, 14);
    } else {
      ctx.fillStyle = '#1e293b';
      ctx.beginPath();
      ctx.roundRect(x, 108, pw, ph, 14);
      ctx.fill();
    }

    const tx = x + pw + 24;
    const maxTw = 365;
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 26px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, item.en || item.title, maxTw), tx, 142);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '16px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, `${item.studio || 'Unknown'} • ${item.year || ''}`, maxTw), tx, 172);

    ctx.fillStyle = accent;
    ctx.font = '900 72px monospace';
    ctx.fillText(score.toFixed(2), tx, 248);

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '17px monospace';
    ctx.fillText(`MAL: ${mal.toFixed(2)}  Δ: ${delta >= 0 ? '+' : ''}${delta.toFixed(2)}`, tx, 282);

    const asp = item.aspects || {};
    const rows = [
      ['Сюжет', asp.plot],
      ['Анимация', asp.animation],
      ['Звук', asp.sound],
      ['Персонажи', asp.characters],
      ['Темп', asp.pacing],
    ];
    let ry = 358;
    for (const [lbl, val] of rows) {
      ctx.fillStyle = '#94a3b8';
      ctx.font = '17px "Plus Jakarta Sans", system-ui, sans-serif';
      ctx.fillText(lbl, x, ry);
      ctx.fillStyle = '#e2e8f0';
      ctx.font = 'bold 17px monospace';
      ctx.fillText(val != null ? Number(val).toFixed(1) : 'Н/Д', x + 130, ry);
      if (val != null) {
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(x + 195, ry - 13, 300, 12);
        ctx.fillStyle = accent;
        ctx.fillRect(x + 195, ry - 13, Math.max(8, (Number(val) / 10) * 300), 12);
      }
      ry += 38;
    }
  };

  drawSide(a, imgA, 56, '#34d399');
  drawSide(b, imgB, 636, '#818cf8');

  ctx.fillStyle = '#64748b';
  ctx.font = 'bold 15px monospace';
  ctx.fillText('VS', 589, 325);
  ctx.fillText('animetop • honest-cqi v1.3', 56, 594);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_1v1_${a.id}_vs_${b.id}.png`);
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 Personal Taste Card PNG.
 * @param {{ alignments: Array<{label: string, corr: number}>, matchedRated: number, matchedWatched: number }} stats
 * @param {Array<any>} topUnwatched
 */
export function downloadTasteCardPng(stats, topUnwatched) {
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#07131d');
  grad.addColorStop(1, '#131636');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  ctx.fillStyle = '#34d399';
  ctx.font = 'bold 20px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText('МОЯ КАРТОЧКА ВКУСА • ANIMETOP', 64, 66);

  const best = stats.alignments?.[0];
  ctx.fillStyle = '#ffffff';
  ctx.font = '900 46px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(best ? `Ближе всего: ${best.label}` : 'Карточка просмотров AnimeTop', 64, 140);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '20px monospace';
  ctx.fillText(`Совпало в базе: ${stats.matchedWatched} просмотренных • ${stats.matchedRated} оценок`, 64, 180);

  let ay = 250;
  for (const al of (stats.alignments || []).slice(0, 4)) {
    const pct = Math.max(4, Math.min(100, Math.round(((al.corr + 1) / 2) * 100)));
    ctx.fillStyle = '#e2e8f0';
    ctx.font = 'bold 22px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(al.label, 64, ay);
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(280, ay - 20, 340, 22);
    ctx.fillStyle = ay === 250 ? '#34d399' : '#6366f1';
    ctx.fillRect(280, ay - 20, (pct / 100) * 340, 22);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'bold 20px monospace';
    ctx.fillText(`r = ${al.corr >= 0 ? '+' : ''}${al.corr.toFixed(2)}`, 640, ay);
    ay += 54;
  }

  ctx.fillStyle = '#fbbf24';
  ctx.font = 'bold 18px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText('ТОП-5 НЕПРОСМОТРЕННЫХ РЕКОМЕНДАЦИЙ:', 64, 480);
  let ty = 515;
  for (let i = 0; i < Math.min(5, topUnwatched.length); i++) {
    const it = topUnwatched[i];
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '18px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, `${i + 1}. ${it.en} (${(it.cqi_rank ?? it.cqi)?.toFixed(2)})`, 540), i < 3 ? 64 : 620, i < 3 ? ty + i * 32 : ty + (i - 3) * 32);
  }

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, 'animetop_taste_card.png');
  }, 'image/png');
}
