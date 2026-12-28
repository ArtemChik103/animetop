/**
 * Zero-dependency shareable PNG card & Plan-to-Watch MAL XML exporters.
 * Uses Canvas 2D directly for crisp 1200x630 social cards (Telegram/Discord/Reddit).
 */

import { triggerDownload, fitText, loadPosterImage } from './canvasHelpers.js';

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
    <my_comments><![CDATA[Honest CQI v1.18: ${(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)} (MAL ${(it.mal_score ?? 0).toFixed(2)})]]></my_comments>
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

  ctx.fillStyle = '#94a3b8';
  ctx.font = 'bold 15px monospace';
  ctx.fillText('VS', 589, 325);
  ctx.fillText('animetop • honest-cqi v1.17 • artemchik103.github.io/animetop/versus/', 56, 594);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_1v1_${a.id}_vs_${b.id}.png`);
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 Personal Taste Card PNG ("My Anime Taste").
 * @param {{ alignments: Array<{label: string, corr: number}>, matchedRated: number, matchedWatched: number }} stats
 * @param {Array<any>} topUnwatched
 * @param {{ topGenres?: Array<[string, number]>, favoriteStudio?: string, avgDeltaVsMal?: number | null, lang?: string }} [extra]
 */
export function downloadTasteCardPng(stats, topUnwatched, extra = {}) {
  const isEn = extra.lang === 'en';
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

  // Accent bar
  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#34d399');
  bar.addColorStop(0.5, '#6366f1');
  bar.addColorStop(1, '#f59e0b');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 7);

  ctx.fillStyle = '#34d399';
  ctx.font = 'bold 19px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'MY ANIME TASTE • ANIMETOP HONEST CQI' : 'МОЙ ВКУС В АНИМЕ • ANIMETOP HONEST CQI', 60, 56);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  ctx.fillText('v1.16 • 100% local', 1140, 56);
  ctx.textAlign = 'left';

  const best = stats.alignments?.[0];
  const bestPct = best ? Math.max(5, Math.min(99, Math.round(((best.corr + 1) / 2) * 100))) : null;
  ctx.fillStyle = '#ffffff';
  ctx.font = '900 42px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(
    fitText(
      ctx,
      best
        ? (isEn ? `Closest preset: ${best.label} (${bestPct}%)` : `Ближе всего: ${best.label} (${bestPct}%)`)
        : (isEn ? 'AnimeTop Taste Card' : 'Карточка вкуса AnimeTop'),
      1080
    ),
    60,
    122
  );

  ctx.fillStyle = '#cbd5e1';
  ctx.font = '18px monospace';
  ctx.fillText(
    isEn
      ? `Matched in archive: ${stats.matchedWatched} watched • ${stats.matchedRated} rated`
      : `Совпало в базе: ${stats.matchedWatched} просмотренных • ${stats.matchedRated} оценок`,
    60,
    160
  );

  // Left: Preset alignment bars
  let ay = 222;
  for (const al of (stats.alignments || []).slice(0, 4)) {
    const pct = Math.max(4, Math.min(100, Math.round(((al.corr + 1) / 2) * 100)));
    ctx.fillStyle = '#e2e8f0';
    ctx.font = 'bold 20px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, al.label, 200), 60, ay);
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(272, ay - 18, 280, 20);
    ctx.fillStyle = ay === 222 ? '#34d399' : '#6366f1';
    ctx.fillRect(272, ay - 18, (pct / 100) * 280, 20);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'bold 18px monospace';
    ctx.fillText(`${pct}% (r=${al.corr >= 0 ? '+' : ''}${al.corr.toFixed(2)})`, 566, ay);
    ay += 48;
  }

  // Right: KPI Summary Card (Top genres, favorite studio, avg delta vs MAL)
  ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
  ctx.strokeStyle = 'rgba(99, 102, 241, 0.4)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(760, 194, 380, 210, 16);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = '#818cf8';
  ctx.font = 'bold 14px monospace';
  ctx.fillText(isEn ? 'TASTE FINGERPRINT' : 'ПРОФИЛЬ ВКУСА', 784, 224);

  const deltaStr = extra.avgDeltaVsMal != null && Number.isFinite(extra.avgDeltaVsMal)
    ? `${extra.avgDeltaVsMal >= 0 ? '+' : ''}${extra.avgDeltaVsMal.toFixed(2)}`
    : 'N/A';
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'Avg Δ vs MAL:' : 'Ср. Δ к MAL:', 784, 260);
  ctx.fillStyle = (extra.avgDeltaVsMal ?? 0) >= 0 ? '#34d399' : '#fb7185';
  ctx.font = 'bold 28px monospace';
  ctx.fillText(deltaStr, 916, 263);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'Favorite studio:' : 'Любимая студия:', 784, 304);
  ctx.fillStyle = '#fde68a';
  ctx.font = 'bold 20px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(fitText(ctx, extra.favoriteStudio || '—', 330), 784, 332);

  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'Top genres:' : 'Топ-3 жанра:', 784, 366);
  const genreLine = (extra.topGenres || []).slice(0, 3).map(([g, c]) => `${g} (${c})`).join(' • ') || '—';
  ctx.fillStyle = '#a5f3fc';
  ctx.font = 'bold 16px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(fitText(ctx, genreLine, 335), 784, 392);

  // Bottom: Top-5 unwatched recommendations
  ctx.fillStyle = '#fbbf24';
  ctx.font = 'bold 17px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'TOP-5 UNWATCHED HONEST CQI PICKS:' : 'ТОП-5 НЕПРОСМОТРЕННЫХ РЕКОМЕНДАЦИЙ:', 60, 466);
  const ty = 502;
  for (let i = 0; i < Math.min(5, topUnwatched.length); i++) {
    const it = topUnwatched[i];
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '18px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(
      fitText(ctx, `${i + 1}. ${it.en} (${(it.cqi_rank ?? it.cqi)?.toFixed(2)})`, 520),
      i < 3 ? 60 : 620,
      i < 3 ? ty + i * 32 : ty + (i - 3) * 32
    );
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px monospace';
  ctx.fillText('artemchik103.github.io/animetop/', 60, 608);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, 'animetop_taste_card.png');
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 single-title Share Card PNG (poster, CQI vs MAL,
 * 5D aspect bars, East vs West strip, and why_loved quote).
 * @param {any} item
 * @param {string} [lang]
 */
export async function downloadAnimeCardPng(item, lang = 'ru') {
  if (!item) return;
  const isEn = lang === 'en';
  const img = await loadPosterImage(item);
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#070b17');
  grad.addColorStop(1, '#151936');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#6366f1');
  bar.addColorStop(0.5, '#34d399');
  bar.addColorStop(1, '#f59e0b');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 7);

  ctx.fillStyle = '#818cf8';
  ctx.font = 'bold 18px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText('ANIMETOP • HONEST CQI v1.16', 56, 54);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  const mid = item.mal_id ?? item.id ?? '';
  ctx.fillText(`artemchik103.github.io/animetop/anime/${mid}/`, 1144, 54);
  ctx.textAlign = 'left';

  // Poster
  const pw = 210;
  const ph = 304;
  if (img) {
    drawRoundedPoster(ctx, img, 56, 94, pw, ph, 18);
  } else {
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.roundRect(56, 94, pw, ph, 18);
    ctx.fill();
  }

  // Title + meta
  const tx = 302;
  ctx.fillStyle = '#ffffff';
  ctx.font = '900 38px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(fitText(ctx, item.en || item.title || '', 840), tx, 134);

  const sub = !isEn && item.ru && item.ru !== item.en ? `${item.ru} • ` : '';
  ctx.fillStyle = '#cbd5e1';
  ctx.font = '19px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(fitText(ctx, `${sub}${item.studio || 'Unknown'} • ${item.year || ''}`, 840), tx, 168);

  const cqi = Number(item.cqi_rank ?? item.cqi ?? 0);
  const mal = Number(item.mal_score ?? 0);
  const delta = Number(item.delta ?? cqi - mal);

  // Score KPI pills
  ctx.fillStyle = 'rgba(6, 78, 59, 0.72)';
  ctx.strokeStyle = 'rgba(52, 211, 153, 0.55)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(tx, 198, 220, 108, 16);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = '#6ee7b7';
  ctx.font = 'bold 14px monospace';
  ctx.fillText('HONEST CQI_RANK', tx + 18, 226);
  ctx.fillStyle = '#34d399';
  ctx.font = '900 54px monospace';
  ctx.fillText(cqi.toFixed(2), tx + 18, 286);

  ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
  ctx.strokeStyle = '#334155';
  ctx.beginPath();
  ctx.roundRect(tx + 238, 198, 210, 108, 16);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = '#94a3b8';
  ctx.font = 'bold 14px monospace';
  ctx.fillText('MAL / Δ LIFT', tx + 256, 226);
  ctx.fillStyle = '#f8fafc';
  ctx.font = '900 32px monospace';
  ctx.fillText(mal.toFixed(2), tx + 256, 268);
  ctx.fillStyle = delta >= 0 ? '#34d399' : '#fb7185';
  ctx.font = 'bold 20px monospace';
  ctx.fillText(`Δ ${delta >= 0 ? '+' : ''}${delta.toFixed(2)}`, tx + 256, 294);

  // East vs West mini box
  const cult = item.cultural || {};
  ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
  ctx.strokeStyle = '#334155';
  ctx.beginPath();
  ctx.roundRect(tx + 466, 198, 376, 108, 16);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = '#fbbf24';
  ctx.font = 'bold 14px monospace';
  ctx.fillText(isEn ? '5-PLATFORM CONSENSUS' : 'КОНСЕНСУС 5 ПЛАТФОРМ', tx + 484, 226);
  const plats = [
    ['AL', cult.anilist],
    ['BGM', cult.bangumi],
    ['ADB', cult.anidb],
    ['FM', cult.filmarks],
  ].filter(([, v]) => v != null);
  ctx.fillStyle = '#e2e8f0';
  ctx.font = 'bold 18px monospace';
  ctx.fillText(
    plats.length
      ? plats.map(([k, v]) => `${k} ${Number(v).toFixed(k === 'FM' ? 1 : 2)}`).join('  •  ')
      : isEn ? 'MAL-anchored profile' : 'Профиль на базе MAL',
    tx + 484,
    264
  );
  if (item.genre_z != null) {
    ctx.fillStyle = '#a5b4fc';
    ctx.font = 'bold 15px monospace';
    ctx.fillText(`z_genre ${Number(item.genre_z) >= 0 ? '+' : ''}${Number(item.genre_z).toFixed(2)}`, tx + 484, 292);
  }

  // Quote
  const quote = isEn ? item.why_loved_en || item.why_loved || '' : item.why_loved || item.why_loved_en || '';
  if (quote) {
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'italic 18px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, `"${quote}"`, 840), tx, 356);
  }

  // 5D Aspects bars along bottom
  const asp = item.aspects || {};
  const dims = isEn
    ? [['Plot', asp.plot], ['Animation', asp.animation], ['Sound', asp.sound], ['Characters', asp.characters], ['Pacing', asp.pacing]]
    : [['Сюжет', asp.plot], ['Анимация', asp.animation], ['Звук', asp.sound], ['Персонажи', asp.characters], ['Темп', asp.pacing]];
  let ax = 56;
  const colW = 205;
  for (const [lbl, val] of dims) {
    const fv = typeof val === 'object' && val != null ? val.score : val;
    ctx.fillStyle = '#94a3b8';
    ctx.font = 'bold 16px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(String(lbl), ax, 470);
    ctx.fillStyle = '#e2e8f0';
    ctx.font = 'bold 26px monospace';
    ctx.fillText(fv != null ? Number(fv).toFixed(1) : '—', ax, 504);
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(ax, 518, colW - 20, 12);
    if (fv != null) {
      ctx.fillStyle = '#34d399';
      ctx.fillRect(ax, 518, Math.max(8, (Number(fv) / 10) * (colW - 20)), 12);
    }
    ax += colW + 16;
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px monospace';
  ctx.fillText(isEn ? 'Zero-drift 5-platform audit • Blind 5D LLM-ABSA' : 'Калибровка 5 платформ • Слепой 5D LLM-ABSA', 56, 594);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_card_${mid}.png`);
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 Checklist Progress Card PNG ("My Archive Progress").
 * @param {Array<any>} allItems
 * @param {Set<string>} watchedSet
 * @param {string} [lang]
 */
export function downloadChecklistCardPng(allItems, watchedSet, lang = 'ru') {
  const isEn = lang === 'en';
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#07111f');
  grad.addColorStop(1, '#101830');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#22d3ee');
  bar.addColorStop(0.5, '#6366f1');
  bar.addColorStop(1, '#34d399');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 7);

  const total = allItems.length || 1;
  const seenItems = allItems.filter((x) => watchedSet.has(String(x.mal_id ?? x.id)));
  const seen = seenItems.length;
  const pct = Math.round((seen / total) * 100);

  const genreCnt = new Map();
  let cqiSum = 0;
  let cqiCnt = 0;
  for (const it of seenItems) {
    const g = String(it.primary_genre || (it.genres || [])[0] || '');
    if (g) genreCnt.set(g, (genreCnt.get(g) || 0) + 1);
    const v = Number(it.cqi_rank ?? it.cqi ?? 0);
    if (v > 0) { cqiSum += v; cqiCnt += 1; }
  }
  const topGenre = Array.from(genreCnt.entries()).sort((a, b) => b[1] - a[1])[0]?.[0] || '—';
  const avgCqi = cqiCnt > 0 ? (cqiSum / cqiCnt).toFixed(2) : '—';

  ctx.fillStyle = '#34d399';
  ctx.font = 'bold 18px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'ARCHIVE CHECKLIST • ANIMETOP HONEST CQI' : 'ЧЕКЛИСТ АРХИВА • ANIMETOP HONEST CQI', 60, 56);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  ctx.fillText('v1.16 • 100% local', 1140, 56);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#ffffff';
  ctx.font = '900 44px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(
    isEn ? `${seen} / ${total} watched (${pct}%)` : `${seen} / ${total} просмотрено (${pct}%)`,
    60,
    126
  );
  ctx.fillStyle = '#cbd5e1';
  ctx.font = '20px monospace';
  ctx.fillText(
    isEn ? `Avg CQI: ${avgCqi}  •  Top genre: ${topGenre}` : `Средний CQI: ${avgCqi}  •  Топ-жанр: ${topGenre}`,
    60,
    166
  );

  // Era progress bars
  const buckets = [
    { id: 'all-time', lbl: isEn ? 'All-Time Top-500' : 'Топ-500 всех времён' },
    { id: 'era-classic', lbl: isEn ? '1970–1999 Classics' : 'Классика 1970–1999' },
    { id: 'era-2000s', lbl: '2000–2009' },
    { id: 'era-2010s', lbl: '2010–2019' },
    { id: '2026-year', lbl: isEn ? '2026 Releases' : 'Релизы 2026' },
    { id: 'movies-top', lbl: isEn ? 'Top-100 Movies' : 'Топ-100 фильмов' },
    { id: 'niche-gems', lbl: isEn ? 'Niche Gems' : 'Нишевые находки' },
  ];
  let by = 228;
  for (const b of buckets) {
    let bt = 0;
    let bs = 0;
    for (const it of allItems) {
      if ((it.collections || []).includes(b.id)) {
        bt += 1;
        if (watchedSet.has(String(it.mal_id ?? it.id))) bs += 1;
      }
    }
    const bp = bt > 0 ? Math.round((bs / bt) * 100) : 0;
    ctx.fillStyle = '#e2e8f0';
    ctx.font = 'bold 20px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(b.lbl, 60, by);
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(360, by - 18, 600, 22);
    const fg = ctx.createLinearGradient(360, 0, 960, 0);
    fg.addColorStop(0, '#6366f1');
    fg.addColorStop(1, '#34d399');
    ctx.fillStyle = fg;
    ctx.fillRect(360, by - 18, Math.max(bp > 0 ? 6 : 0, (bp / 100) * 600), 22);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'bold 18px monospace';
    ctx.textAlign = 'right';
    ctx.fillText(`${bs}/${bt} (${bp}%)`, 1140, by);
    ctx.textAlign = 'left';
    by += 48;
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px monospace';
  ctx.fillText('artemchik103.github.io/animetop/catalog/', 60, 598);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_checklist_${new Date().toISOString().slice(0, 10)}.png`);
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 Personal Backlog Advisor ("Plan to Watch" priority list) PNG.
 * @param {Array<any>} backlogItems
 * @param {string} [lang]
 */
export function downloadBacklogCardPng(backlogItems, lang = 'ru') {
  const isEn = lang === 'en';
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#091020');
  grad.addColorStop(1, '#1a1134');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#f59e0b');
  bar.addColorStop(0.5, '#6366f1');
  bar.addColorStop(1, '#34d399');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 7);

  ctx.fillStyle = '#fbbf24';
  ctx.font = 'bold 18px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'PERSONAL BACKLOG ADVISOR • ANIMETOP HONEST CQI' : 'ПРИОРИТЕТ PLAN TO WATCH • ANIMETOP HONEST CQI', 60, 56);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  ctx.fillText('v1.16 • 100% local', 1140, 56);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#ffffff';
  ctx.font = '900 40px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(
    isEn ? `Top-${Math.min(7, backlogItems.length)} from your Plan to Watch (${backlogItems.length})` : `Топ-${Math.min(7, backlogItems.length)} из вашего Plan to Watch (${backlogItems.length})`,
    60,
    120
  );
  ctx.fillStyle = '#cbd5e1';
  ctx.font = '17px monospace';
  ctx.fillText(
    isEn ? 'Ranked by Honest CQI + 5D taste cosine match + within-genre z_genre' : 'Ранжировано по Honest CQI + 5D-сходству вкуса + z_genre',
    60,
    158
  );

  let y = 216;
  for (let i = 0; i < Math.min(7, backlogItems.length); i++) {
    const it = backlogItems[i];
    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
    ctx.strokeStyle = i === 0 ? 'rgba(52, 211, 153, 0.65)' : 'rgba(51, 65, 85, 0.8)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(60, y - 30, 1080, 44, 10);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = i === 0 ? '#34d399' : '#94a3b8';
    ctx.font = 'bold 20px monospace';
    ctx.fillText(`#${i + 1}`, 78, y);

    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 19px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, String(it.en || it.ru || ''), 690), 130, y);

    const scoreTxt = `CQI ${Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)}`;
    const matchTxt = it.matchPct != null ? ` • ${it.matchPct}% match` : '';
    ctx.fillStyle = '#6ee7b7';
    ctx.font = 'bold 17px monospace';
    ctx.textAlign = 'right';
    ctx.fillText(`${scoreTxt}${matchTxt}`, 1120, y);
    ctx.textAlign = 'left';
    y += 53;
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px monospace';
  ctx.fillText('artemchik103.github.io/animetop/', 60, 600);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_backlog_${new Date().toISOString().slice(0, 10)}.png`);
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 "My Anime DNA" profile card PNG (East/West balance,
 * hidden gems ratio, era sweet spot, favorite studio, and top genres).
 * @param {any} dna
 * @param {string} [lang]
 */
/**
 * Renders a 1200x630 PNG card for My Anime (+ Reading) DNA.
 * @param {any} dna
 * @param {string} [lang]
 * @param {any} [readingDna]
 */
export function downloadAnimeDnaCardPng(dna, lang = 'ru', readingDna = null) {
  if (!dna) return;
  const isEn = lang === 'en';
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#09091b');
  grad.addColorStop(1, '#1d1038');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#e879f9');
  bar.addColorStop(0.5, '#6366f1');
  bar.addColorStop(1, '#34d399');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 8);

  ctx.fillStyle = '#e879f9';
  ctx.font = 'bold 19px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'MY ANIME DNA • ANIMETOP HONEST CQI' : 'МОЙ ANIME DNA • ANIMETOP HONEST CQI', 60, 58);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  ctx.fillText('v1.26 • 100% local', 1140, 58);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#ffffff';
  ctx.font = '900 44px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'Personal Taste Fingerprint' : 'Персональный профиль вкуса', 60, 126);

  const stats = [
    [isEn ? 'WATCHED' : 'ПРОСМОТРЕНО', String(dna.watchedCount || 0), '#f8fafc'],
    [isEn ? 'HIDDEN GEMS' : 'СКРЫТЫЕ ГЕМЫ', `${dna.gemsPct || 0}%`, '#34d399'],
    [isEn ? 'ERA SWEET SPOT' : 'ЭПОХА', String(dna.topEra || '—'), '#fbbf24'],
    [isEn ? 'VS MAL' : 'Δ К MAL', dna.avgDeltaVsMal != null ? `${dna.avgDeltaVsMal >= 0 ? '+' : ''}${dna.avgDeltaVsMal.toFixed(2)}` : '—', '#67e8f9'],
  ];
  let sx = 60;
  for (const [lbl, val, col] of stats) {
    ctx.fillStyle = 'rgba(15,23,42,0.85)';
    ctx.strokeStyle = 'rgba(100,116,139,0.45)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(sx, 172, 250, 118, 16);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#94a3b8';
    ctx.font = 'bold 13px monospace';
    ctx.fillText(lbl, sx + 22, 208);
    ctx.fillStyle = col;
    ctx.font = '900 38px monospace';
    ctx.fillText(fitText(ctx, val, 206), sx + 22, 260);
    sx += 276;
  }

  // East vs West bar
  ctx.fillStyle = '#cbd5e1';
  ctx.font = 'bold 20px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? `West (MAL/AniList) ${dna.westPct}%` : `Запад (MAL/AniList) ${dna.westPct}%`, 60, 358);
  ctx.textAlign = 'right';
  ctx.fillStyle = '#34d399';
  ctx.fillText(isEn ? `East (BGM/ADB/FM) ${dna.eastPct}%` : `Восток (BGM/ADB/FM) ${dna.eastPct}%`, 1140, 358);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#1e293b';
  ctx.fillRect(60, 376, 1080, 28);
  const wPx = Math.round(((dna.westPct || 50) / 100) * 1080);
  ctx.fillStyle = '#6366f1';
  ctx.fillRect(60, 376, wPx, 28);
  ctx.fillStyle = '#34d399';
  ctx.fillRect(60 + wPx, 376, 1080 - wPx, 28);

  // Favorite studio & genres
  ctx.fillStyle = '#94a3b8';
  ctx.font = '18px monospace';
  ctx.fillText(isEn ? `Favorite Studio: ${dna.topStudio || '—'}` : `Любимая студия: ${dna.topStudio || '—'}`, 60, 466);
  const gLine = (dna.topGenres || []).map((/** @type {[string, number]} */ [g, c]) => `${g} (${c})`).join('  •  ') || '—';
  ctx.fillStyle = '#c4b5fd';
  ctx.font = 'bold 22px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(fitText(ctx, gLine, 1080), 60, 512);
  ctx.fillStyle = '#64748b';
  ctx.font = '15px monospace';
  const rPart = readingDna?.trackedCount
    ? `  •  Reading: ${readingDna.trackedCount}${readingDna.topFormat ? ` (${readingDna.topFormat})` : ''}${readingDna.avgAdaptDelta != null ? ` Δ=${readingDna.avgAdaptDelta >= 0 ? '+' : ''}${readingDna.avgAdaptDelta.toFixed(2)}` : ''}`
    : '';
  ctx.fillText(`Completed franchises: ${dna.completedFranchises || 0}${rPart}  •  artemchik103.github.io/animetop/`, 60, 594);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, 'animetop_anime_dna.png');
  }, 'image/png');
}

/**
 * Renders and downloads a 1200x630 "Compare with Friend 2.0" PNG card
 * showing Anime + Reading DNA overlap, 3 shared gems, and East vs West disputes.
 * @param {any} myDna
 * @param {any} cmp
 * @param {string} [lang]
 */
export function downloadFriendCompareCardPng(myDna, cmp, lang = 'ru') {
  if (!myDna || !cmp) return;
  const isEn = lang === 'en';
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#09091c');
  grad.addColorStop(1, '#102235');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#e879f9');
  bar.addColorStop(0.5, '#22d3ee');
  bar.addColorStop(1, '#34d399');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 8);

  ctx.fillStyle = '#22d3ee';
  ctx.font = 'bold 18px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'DNA DUEL 2.0 • ANIME + READING OVERLAP' : 'СРАВНЕНИЕ DNA 2.0 • АНИМЕ + ЧТЕНИЕ', 60, 56);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  ctx.fillText('Honest CQI v1.27 • 100% local', 1140, 56);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#ffffff';
  ctx.font = '900 46px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? `${cmp.overlapPct}% Taste Overlap` : `${cmp.overlapPct}% совпадения вкуса`, 60, 124);

  ctx.fillStyle = '#cbd5e1';
  ctx.font = '19px monospace';
  ctx.fillText(
    isEn
      ? `Shared anime: ${cmp.sharedCount}  •  Shared reading: ${cmp.sharedReadingCount}  •  East Δ: ${cmp.eastDiff} pts`
      : `Общих аниме: ${cmp.sharedCount}  •  Общих книг: ${cmp.sharedReadingCount}  •  Разрыв E/W: ${cmp.eastDiff}%`,
    60,
    162
  );

  // Two side cards: You vs Friend
  /** @param {number} x @param {string} title @param {number} ep @param {number} gp @param {string} era @param {string} studio @param {string} accent */
  const drawProfile = (x, title, ep, gp, era, studio, accent) => {
    ctx.fillStyle = 'rgba(15,23,42,0.86)';
    ctx.strokeStyle = accent;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(x, 198, 520, 138, 16);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = accent;
    ctx.font = 'bold 15px monospace';
    ctx.fillText(title, x + 22, 232);
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 26px monospace';
    ctx.fillText(`East ${ep}% / West ${100 - ep}%`, x + 22, 274);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = '16px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, `Gems ${gp}% • ${era} • ${studio || '—'}`, 476), x + 22, 310);
  };
  drawProfile(60, isEn ? 'YOU' : 'ВЫ', myDna.eastPct || 50, myDna.gemsPct || 0, myDna.topEra || '—', myDna.topStudio || '—', '#e879f9');
  drawProfile(620, isEn ? 'FRIEND' : 'ДРУГ', cmp.friendEastPct || 50, cmp.friendGemsPct || 0, cmp.friendEra || '—', cmp.friendStudio || '—', '#22d3ee');

  // Bottom left: Shared gems
  ctx.fillStyle = '#34d399';
  ctx.font = 'bold 16px monospace';
  ctx.fillText(isEn ? '3 SHARED GEMS' : '3 ОБЩИХ ГЕМА', 60, 392);
  let gy = 428;
  for (const g of (cmp.sharedGems || []).slice(0, 3)) {
    ctx.fillStyle = '#f1f5f9';
    ctx.font = 'bold 19px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, `• ${g.en} (${Number(g.cqi_rank ?? g.cqi ?? 0).toFixed(2)})`, 520), 60, gy);
    gy += 38;
  }

  // Bottom right: East vs West disputes
  ctx.fillStyle = '#fbbf24';
  ctx.font = 'bold 16px monospace';
  ctx.fillText(isEn ? 'EAST VS WEST DISPUTES' : 'СПОРЫ ВОСТОК VS ЗАПАД', 620, 392);
  let dy = 428;
  for (const d of (cmp.eastDisputes || []).slice(0, 3)) {
    ctx.fillStyle = '#e2e8f0';
    ctx.font = 'bold 19px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, `• ${d.en} (E−W ${d.gap >= 0 ? '+' : ''}${d.gap.toFixed(2)})`, 520), 620, dy);
    dy += 38;
  }

  ctx.fillStyle = '#64748b';
  ctx.font = '14px monospace';
  ctx.fillText('artemchik103.github.io/animetop/dna/', 60, 596);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, 'animetop_friend_dna_v2.png');
  }, 'image/png');
}

/**
 * Generates a 1200x630 shareable "My 2026 Anime Recap" PNG from local watchlist entries.
 * @param {Array<any>} pool
 * @param {Record<string, any>} entries
 * @param {number} [year=2026]
 * @param {'ru'|'en'} [lang='ru']
 */
export function downloadYearRecapPng(pool, entries, year = 2026, lang = 'ru') {
  const isEn = lang === 'en';
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const yearPool = (pool || []).filter((it) => Number(it.year) === year);
  const watchedYear = yearPool
    .filter((it) => {
      const e = entries?.[String(it.mal_id || it.id || '')];
      return e && (e.status === 'completed' || e.status === 'watching' || Number(e.score || 0) > 0);
    })
    .sort((a, b) => Number(b.cqi_rank ?? b.cqi ?? 0) - Number(a.cqi_rank ?? a.cqi ?? 0));
  const picks = watchedYear.length > 0 ? watchedYear.slice(0, 3) : [...yearPool].sort((a, b) => Number(b.cqi_rank ?? b.cqi ?? 0) - Number(a.cqi_rank ?? a.cqi ?? 0)).slice(0, 3);
  const isSample = watchedYear.length === 0;
  const gemsCnt = watchedYear.filter((it) => it.is_hidden_gem).length;
  const eastDiffs = watchedYear
    .map((it) => {
      const ze = it.cultural?.z_east;
      const zw = it.cultural?.z_west;
      return ze != null && zw != null ? Number(ze) - Number(zw) : null;
    })
    .filter((v) => v != null);
  const meanEw = eastDiffs.length ? eastDiffs.reduce((s, v) => s + v, 0) / eastDiffs.length : 0;
  const tiltLbl = meanEw > 0.08 ? (isEn ? 'East-leaning' : 'Уклон к Востоку') : meanEw < -0.08 ? (isEn ? 'West-leaning' : 'Уклон к Западу') : (isEn ? 'Balanced' : 'Баланс E/W');

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#090d16');
  grad.addColorStop(0.55, '#11182c');
  grad.addColorStop(1, '#1a1130');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);
  ctx.fillStyle = '#38bdf8';
  ctx.fillRect(0, 0, 1200, 8);

  ctx.fillStyle = '#38bdf8';
  ctx.font = 'bold 18px monospace';
  ctx.fillText(`ANIMETOP  •  ${year} RECAP`, 64, 62);
  ctx.fillStyle = '#94a3b8';
  ctx.textAlign = 'right';
  ctx.fillText('100% local • Honest CQI', 1136, 62);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#ffffff';
  ctx.font = '900 46px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? `My ${year} in Anime` : `Мой ${year} в аниме`, 64, 128);
  ctx.fillStyle = '#cbd5e1';
  ctx.font = '20px monospace';
  ctx.fillText(
    isSample
      ? (isEn ? `No ${year} logs yet — showing archive top-3 preview` : `Отметок за ${year} нет — превью топ-3 архива`)
      : (isEn ? `Logged: ${watchedYear.length}  •  Gems: ${gemsCnt}  •  ${tiltLbl}` : `В списке: ${watchedYear.length}  •  Гемы: ${gemsCnt}  •  ${tiltLbl}`),
    64,
    170
  );

  picks.forEach((it, idx) => {
    const x = 64 + idx * 368;
    const y = 216;
    ctx.fillStyle = 'rgba(15, 23, 42, 0.92)';
    ctx.strokeStyle = idx === 0 ? '#34d399' : '#334155';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(x, y, 338, 300, 20);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = idx === 0 ? '#34d399' : '#818cf8';
    ctx.font = 'bold 18px monospace';
    ctx.fillText(`#${idx + 1}  ${year}`, x + 22, y + 40);

    ctx.fillStyle = '#f8fafc';
    ctx.font = '800 24px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, String(isEn ? (it.en || '') : (it.ru || it.en || '')), 294), x + 22, y + 96);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '16px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, String(it.studio || '—'), 294), x + 22, y + 132);

    ctx.fillStyle = '#34d399';
    ctx.font = '900 44px monospace';
    ctx.fillText(Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2), x + 22, y + 216);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = '15px monospace';
    ctx.fillText(`MAL ${Number(it.mal_score ?? 0).toFixed(2)}  •  Δ ${Number(it.delta ?? 0) >= 0 ? '+' : ''}${Number(it.delta ?? 0).toFixed(2)}`, x + 22, y + 258);
  });

  ctx.fillStyle = '#64748b';
  ctx.font = '15px monospace';
  ctx.fillText('artemchik103.github.io/animetop/dna/', 64, 588);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_${year}_recap.png`);
  }, 'image/png');
}
