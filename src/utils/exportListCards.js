/**
 * 1200x630 Canvas 2D list-based PNG exporters extracted from exportCard.js
 * (Archive Checklist & Personal Backlog Advisor cards).
 */

import { triggerDownload, fitText } from './canvasHelpers.js';

/**
 * Renders and downloads a 1200x630 Archive Checklist PNG card (progress across eras).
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
  ctx.fillText('100% local', 1140, 56);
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
  ctx.fillText('100% local', 1140, 56);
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
