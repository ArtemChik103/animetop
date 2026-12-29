<script>
  let { timeline = [], trend = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  let points = $derived(
    Array.isArray(timeline)
      ? timeline.filter((p) => p && Number.isFinite(Number(p.year)) && Number.isFinite(Number(p.mean)))
      : []
  );

  const W = 540;
  const H = 132;
  const PAD_L = 34;
  const PAD_R = 16;
  const PAD_T = 18;
  const PAD_B = 26;

  let stats = $derived.by(() => {
    if (points.length === 0) return null;
    const ys = points.map((p) => Number(p.mean));
    const minY = Math.max(1, Math.floor((Math.min(...ys) - 0.35) * 2) / 2);
    const maxY = Math.min(10, Math.ceil((Math.max(...ys) + 0.35) * 2) / 2);
    const spanY = Math.max(0.5, maxY - minY);
    const maxC = Math.max(1, ...points.map((p) => Number(p.count || 1)));
    const totalN = points.reduce((a, p) => a + Number(p.count || 0), 0);
    const coords = points.map((p, i) => {
      const x = points.length === 1
        ? PAD_L + (W - PAD_L - PAD_R) / 2
        : PAD_L + (i / (points.length - 1)) * (W - PAD_L - PAD_R);
      const y = PAD_T + (1 - (Number(p.mean) - minY) / spanY) * (H - PAD_T - PAD_B);
      const r = 3 + Math.min(5, Math.sqrt(Number(p.count || 1) / maxC) * 5);
      return { x, y, r, year: p.year, mean: Number(p.mean), count: Number(p.count || 0) };
    });
    const polyline = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
    const area = coords.length >= 2
      ? `${polyline} ${coords[coords.length - 1].x.toFixed(1)},${H - PAD_B} ${coords[0].x.toFixed(1)},${H - PAD_B}`
      : '';
    return { minY, maxY, totalN, coords, polyline, area };
  });

  let trendLabel = $derived.by(() => {
    if (trend == null || !Number.isFinite(Number(trend))) return null;
    const t = Number(trend);
    if (t >= 0.25) return { text: isEn ? `Rerated up +${t.toFixed(2)}` : `Переосмыслено +${t.toFixed(2)}`, cls: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30' };
    if (t <= -0.25) return { text: isEn ? `Cooled ${t.toFixed(2)}` : `Остыло ${t.toFixed(2)}`, cls: 'bg-rose-500/15 text-rose-300 border-rose-500/30' };
    return { text: isEn ? `Stable (${t >= 0 ? '+' : ''}${t.toFixed(2)})` : `Стабильно (${t >= 0 ? '+' : ''}${t.toFixed(2)})`, cls: 'bg-slate-800 text-slate-300 border-slate-700' };
  });
</script>

{#if stats && points.length >= 2}
  <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h4 class="text-xs font-bold uppercase tracking-wider text-cyan-300">
          {isEn ? `Time Machine: review scores by year (${points[0].year}–${points[points.length - 1].year})` : `Машина времени: оценки рецензий по годам (${points[0].year}–${points[points.length - 1].year})`}
        </h4>
        <p class="text-[10px] text-slate-400 mt-0.5">
          {isEn
            ? `${stats.totalN} dated MAL reviews. Dot size reflects yearly sample count.`
            : `${stats.totalN} реальных датированных рецензий MAL. Размер точки — объём выборки за год.`}
        </p>
      </div>
      {#if trendLabel}
        <span class="rounded border px-2 py-0.5 text-[10px] font-mono font-bold {trendLabel.cls}">
          {trendLabel.text}
        </span>
      {/if}
    </div>

    <div class="w-full overflow-x-auto">
      <svg viewBox={`0 0 ${W} ${H}`} class="w-full h-32 min-w-[300px]" role="img" aria-label={isEn ? 'Mean review scores by year' : 'График средних оценок рецензий по годам'}>
        <defs>
          <linearGradient id="tlGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.28" />
            <stop offset="100%" stop-color="#22d3ee" stop-opacity="0.02" />
          </linearGradient>
        </defs>

        <!-- Horizontal grid lines -->
        <line x1={PAD_L} y1={PAD_T} x2={W - PAD_R} y2={PAD_T} stroke="#1e293b" stroke-dasharray="3 3" />
        <line x1={PAD_L} y1={(PAD_T + H - PAD_B) / 2} x2={W - PAD_R} y2={(PAD_T + H - PAD_B) / 2} stroke="#1e293b" stroke-dasharray="3 3" />
        <line x1={PAD_L} y1={H - PAD_B} x2={W - PAD_R} y2={H - PAD_B} stroke="#334155" />

        <text x={PAD_L - 6} y={PAD_T + 3} text-anchor="end" class="fill-slate-400 text-[10px] font-mono">{stats.maxY.toFixed(1)}</text>
        <text x={PAD_L - 6} y={(PAD_T + H - PAD_B) / 2 + 3} text-anchor="end" class="fill-slate-400 text-[10px] font-mono">{((stats.maxY + stats.minY) / 2).toFixed(1)}</text>
        <text x={PAD_L - 6} y={H - PAD_B + 3} text-anchor="end" class="fill-slate-400 text-[10px] font-mono">{stats.minY.toFixed(1)}</text>

        {#if stats.area}
          <polygon points={stats.area} fill="url(#tlGrad)" />
        {/if}
        <polyline points={stats.polyline} fill="none" stroke="#22d3ee" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />

        {#each stats.coords as c, i (c.year)}
          <circle cx={c.x} cy={c.y} r={c.r} fill="#0891b2" stroke="#67e8f9" stroke-width="1.2">
            <title>{isEn ? `${c.year}: mean ${c.mean.toFixed(2)}/10 (${c.count} rev.)` : `${c.year}: средняя ${c.mean.toFixed(2)}/10 (${c.count} рец.)`}</title>
          </circle>
          {#if i === 0 || i === stats.coords.length - 1 || stats.coords.length <= 7 || i % Math.ceil(stats.coords.length / 6) === 0}
            <text x={c.x} y={H - 8} text-anchor="middle" class="fill-slate-400 text-[10px] font-mono">{c.year}</text>
          {/if}
        {/each}
      </svg>
    </div>
  </div>
{/if}
