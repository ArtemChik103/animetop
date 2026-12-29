/**
 * Social & annual recap PNG card generators (1200x630 Canvas 2D).
 * Extracted from exportCard.js for maintainability; re-exported from exportCard.js
 * so existing callers remain unchanged.
 */

import { triggerDownload, fitText } from './canvasHelpers.js';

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
  ctx.fillText('100% local', 1140, 58);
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
  ctx.fillText('Honest CQI • 100% local', 1140, 56);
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
