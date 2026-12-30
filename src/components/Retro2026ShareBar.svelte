<script>
  import { triggerDownload, fitText } from '../utils/canvasHelpers.js';

  let { report = null, dec2020 = null, dec1990 = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let copied = $state(false);
  let exporting = $state(false);

  async function copyShareLink() {
    const url = typeof window !== 'undefined' ? window.location.href : `https://artemchik103.github.io${basePrefix}${isEn ? '' : '/ru'}/retro-2026/`;
    try {
      await navigator.clipboard.writeText(url);
      copied = true;
      setTimeout(() => { copied = false; }, 2000);
    } catch {
      copied = false;
    }
  }

  function downloadRetro2026Card() {
    if (!report || exporting) return;
    exporting = true;
    try {
      const canvas = document.createElement('canvas');
      canvas.width = 1200;
      canvas.height = 630;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      const grad = ctx.createLinearGradient(0, 0, 1200, 630);
      grad.addColorStop(0, '#070b18');
      grad.addColorStop(0.55, '#111633');
      grad.addColorStop(1, '#092320');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 1200, 630);

      const bar = ctx.createLinearGradient(0, 0, 1200, 0);
      bar.addColorStop(0, '#6366f1');
      bar.addColorStop(0.5, '#34d399');
      bar.addColorStop(1, '#fbbf24');
      ctx.fillStyle = bar;
      ctx.fillRect(0, 0, 1200, 8);

      ctx.fillStyle = '#34d399';
      ctx.font = 'bold 18px monospace';
      ctx.fillText(`ANIMETOP  •  2026 YEAR IN REVIEW  •  ${report.snapshot_date || ''}`, 56, 56);
      ctx.fillStyle = '#94a3b8';
      ctx.textAlign = 'right';
      ctx.fillText('Honest CQI • 5 platforms', 1144, 56);
      ctx.textAlign = 'left';

      ctx.fillStyle = '#ffffff';
      ctx.font = '900 44px "Plus Jakarta Sans", system-ui, sans-serif';
      ctx.fillText(isEn ? '2026 Anime Retrospective' : 'Итоги аниме-года 2026', 56, 118);

      const avgCqi = Number(report.avg_cqi || 0).toFixed(2);
      const avgDelta = Number(report.avg_delta || 0);
      const infGap = dec2020 && dec1990
        ? `+${(Number(dec2020.mal_mean) - Number(dec1990.mal_mean)).toFixed(2)}`
        : '—';
      ctx.fillStyle = '#cbd5e1';
      ctx.font = '19px monospace';
      ctx.fillText(
        isEn
          ? `${report.total_year_titles || 0} ranked titles  •  Avg CQI ${avgCqi}  •  Mean Δ ${avgDelta >= 0 ? '+' : ''}${avgDelta.toFixed(2)}  •  2020s vs 1990s MAL ${infGap}`
          : `${report.total_year_titles || 0} тайтлов  •  Ср. CQI ${avgCqi}  •  Ср. Δ ${avgDelta >= 0 ? '+' : ''}${avgDelta.toFixed(2)}  •  2020-е vs 1990-е MAL ${infGap}`,
        56,
        158
      );

      const drawList = (x, title, color, items) => {
        ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.roundRect(x, 196, 526, 250, 18);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = color;
        ctx.font = 'bold 15px monospace';
        ctx.fillText(title, x + 22, 232);

        items.slice(0, 3).forEach((it, idx) => {
          const y = 278 + idx * 54;
          const name = isEn ? (it.en || '') : (it.ru || it.en || '');
          ctx.fillStyle = '#f8fafc';
          ctx.font = 'bold 21px "Plus Jakarta Sans", system-ui, sans-serif';
          ctx.fillText(fitText(ctx, `#${idx + 1} ${name}`, 368), x + 22, y);
          ctx.fillStyle = '#94a3b8';
          ctx.font = '13px monospace';
          ctx.fillText(fitText(ctx, `${it.studio || '—'} • ${it.season || ''}`, 368), x + 22, y + 20);
          ctx.fillStyle = '#34d399';
          ctx.font = '900 26px monospace';
          ctx.textAlign = 'right';
          ctx.fillText(Number(it.cqi_rank ?? 0).toFixed(2), x + 502, y + 6);
          ctx.textAlign = 'left';
        });
      };

      drawList(56, isEn ? 'TOP-3 OVERALL' : 'ТОП-3 ГОДА', '#34d399', report.top10_overall || []);
      drawList(618, isEn ? 'TOP-3 NEWCOMERS' : 'ТОП-3 НОВИНОК', '#38bdf8', report.top10_newcomers || []);

      // Seasonal avg strip
      const seasons = (report.seasons || []).slice(0, 4);
      seasons.forEach((s, idx) => {
        const sx = 56 + idx * 276;
        ctx.fillStyle = 'rgba(15, 23, 42, 0.8)';
        ctx.strokeStyle = '#334155';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(sx, 470, 260, 86, 14);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#cbd5e1';
        ctx.font = 'bold 14px monospace';
        ctx.fillText(fitText(ctx, String(s.label || s.id), 220), sx + 18, 500);
        ctx.fillStyle = '#34d399';
        ctx.font = '900 28px monospace';
        ctx.fillText(Number(s.avg_cqi || 0).toFixed(2), sx + 18, 538);
        ctx.fillStyle = '#94a3b8';
        ctx.font = '14px monospace';
        ctx.textAlign = 'right';
        ctx.fillText(`MAL ${Number(s.avg_mal || 0).toFixed(2)}`, sx + 242, 535);
        ctx.textAlign = 'left';
      });

      ctx.fillStyle = '#64748b';
      ctx.font = '15px monospace';
      ctx.fillText('artemchik103.github.io/animetop/retro-2026/', 56, 598);

      canvas.toBlob((blob) => {
        if (blob) triggerDownload(blob, 'animetop_retro_2026.png');
      }, 'image/png');
    } finally {
      exporting = false;
    }
  }
</script>

<div class="flex flex-wrap items-center gap-2 pt-2">
  <button
    type="button"
    onclick={downloadRetro2026Card}
    class="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/50 bg-emerald-950/60 hover:bg-emerald-900/60 px-3.5 py-2 text-xs font-bold text-emerald-200 transition cursor-pointer"
  >
    {isEn ? 'Share 2026 Recap PNG' : 'Скачать итоги 2026 (PNG)'}
  </button>
  <button
    type="button"
    onclick={copyShareLink}
    class="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-200 transition cursor-pointer"
  >
    {copied ? (isEn ? 'Link copied' : 'Ссылка скопирована') : (isEn ? 'Copy link' : 'Копировать ссылку')}
  </button>
</div>
