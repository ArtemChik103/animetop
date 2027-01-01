/**
 * Zero-dependency Canvas 2D exporter for the browser-local MAL XML shelf audit card (1200x630 PNG).
 */

import { triggerDownload, fitText } from './canvasHelpers.js';

/**
 * @param {any} audit Output of computeMalShelfAudit()
 * @param {'en'|'ru'} [lang]
 */
export function downloadShelfAuditCardPng(audit, lang = 'en') {
  if (!audit) return;
  const isEn = lang === 'en';
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const grad = ctx.createLinearGradient(0, 0, 1200, 630);
  grad.addColorStop(0, '#090d16');
  grad.addColorStop(0.55, '#111834');
  grad.addColorStop(1, '#0d1f26');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1200, 630);

  const bar = ctx.createLinearGradient(0, 0, 1200, 0);
  bar.addColorStop(0, '#6366f1');
  bar.addColorStop(0.5, '#22d3ee');
  bar.addColorStop(1, '#34d399');
  ctx.fillStyle = bar;
  ctx.fillRect(0, 0, 1200, 7);

  ctx.fillStyle = '#67e8f9';
  ctx.font = 'bold 18px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'LOCAL MAL XML SHELF AUDIT • ANIMETOP HONEST CQI' : 'ЛОКАЛЬНЫЙ АУДИТ MAL XML ПОЛКИ • ANIMETOP HONEST CQI', 60, 56);
  ctx.fillStyle = '#94a3b8';
  ctx.font = '15px monospace';
  ctx.textAlign = 'right';
  ctx.fillText('100% browser-local • zero upload', 1140, 56);
  ctx.textAlign = 'left';

  const leanText = audit.leanKey === 'east'
    ? (isEn ? 'East-Leaning' : 'Уклон к Востоку')
    : audit.leanKey === 'west'
      ? (isEn ? 'West-Leaning' : 'Уклон к Западу')
      : (isEn ? 'Balanced E/W' : 'Баланс В/З');

  const kpis = [
    [isEn ? 'WATCHED' : 'ПРОСМОТРЕНО', `${audit.watchedCount}`, '#e2e8f0'],
    [isEn ? 'E−W LEAN' : 'СДВИГ E−W', audit.avgEw != null ? `${audit.avgEw >= 0 ? '+' : ''}${audit.avgEw.toFixed(2)}` : '—', audit.avgEw > 0.1 ? '#6ee7b7' : audit.avgEw < -0.1 ? '#fda4af' : '#fcd34d'],
    [isEn ? 'YOU − CQI' : 'ВЫ − CQI', audit.meanUserDelta != null ? `${audit.meanUserDelta >= 0 ? '+' : ''}${audit.meanUserDelta.toFixed(2)}` : '—', '#a5b4fc'],
    [isEn ? 'PROFILE' : 'ПРОФИЛЬ', leanText, '#67e8f9'],
  ];
  kpis.forEach(([lbl, val, col], idx) => {
    const x = 60 + idx * 276;
    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
    ctx.strokeStyle = 'rgba(51, 65, 85, 0.85)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(x, 86, 256, 104, 14);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#94a3b8';
    ctx.font = 'bold 13px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(lbl, x + 20, 118);
    ctx.fillStyle = col;
    ctx.font = '900 30px monospace';
    ctx.fillText(fitText(ctx, val, 218), x + 20, 164);
  });

  ctx.fillStyle = '#fbbf24';
  ctx.font = 'bold 16px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'BIGGEST rev_adj IMPACTS ON YOUR SHELF' : 'КРУПНЕЙШИЕ СДВИГИ rev_adj НА ВАШЕЙ ПОЛКЕ', 60, 238);

  const revs = Array.isArray(audit.revImpacts) ? audit.revImpacts.slice(0, 4) : [];
  let ry = 278;
  for (const r of revs) {
    ctx.fillStyle = 'rgba(15, 23, 42, 0.82)';
    ctx.strokeStyle = 'rgba(51, 65, 85, 0.75)';
    ctx.beginPath();
    ctx.roundRect(60, ry - 26, 520, 44, 10);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 16px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, String(r.en || r.mal_id), 370), 76, ry + 1);
    ctx.fillStyle = r.rev_adj >= 0 ? '#6ee7b7' : '#fda4af';
    ctx.font = 'bold 16px monospace';
    ctx.textAlign = 'right';
    ctx.fillText(`${r.rev_adj >= 0 ? '+' : ''}${Number(r.rev_adj).toFixed(2)}`, 564, ry + 1);
    ctx.textAlign = 'left';
    ry += 56;
  }

  ctx.fillStyle = '#34d399';
  ctx.font = 'bold 16px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.fillText(isEn ? 'UNWATCHED GEMS MATCHING YOUR GENRES' : 'НЕПРОСМОТРЕННЫЕ ГЕМЫ ПОД ВАШИ ЖАНРЫ', 620, 238);

  const gems = Array.isArray(audit.unwatchedGems) ? audit.unwatchedGems.slice(0, 4) : [];
  let gy = 278;
  for (const g of gems) {
    ctx.fillStyle = 'rgba(15, 23, 42, 0.82)';
    ctx.strokeStyle = 'rgba(16, 185, 129, 0.35)';
    ctx.beginPath();
    ctx.roundRect(620, gy - 26, 520, 44, 10);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 16px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(fitText(ctx, String(g.en || g.mal_id), 390), 636, gy + 1);
    ctx.fillStyle = '#6ee7b7';
    ctx.font = 'bold 16px monospace';
    ctx.textAlign = 'right';
    ctx.fillText(Number(g.cqi_rank ?? g.cqi ?? 0).toFixed(2), 1124, gy + 1);
    ctx.textAlign = 'left';
    gy += 56;
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '14px monospace';
  const genTxt = Array.isArray(audit.topGenres) && audit.topGenres.length ? `Top genres: ${audit.topGenres.join(' · ')}` : '';
  ctx.fillText(genTxt, 60, 540);
  ctx.fillText('artemchik103.github.io/animetop/dna/', 60, 592);

  canvas.toBlob((blob) => {
    if (blob) triggerDownload(blob, `animetop_shelf_audit_${new Date().toISOString().slice(0, 10)}.png`);
  }, 'image/png');
}
