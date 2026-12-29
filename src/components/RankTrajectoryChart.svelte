<script>
  let { rankHist = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');
  let hoveredId = $state(/** @type {string|null} */ (null));

  const colors = ['#34d399', '#818cf8', '#f59e0b', '#22d3ee', '#f472b6', '#a78bfa', '#4ade80', '#fb923c', '#38bdf8', '#facc15', '#c084fc', '#2dd4bf', '#fb7185', '#93c5fd', '#94a3b8'];
  const weeks = $derived(Array.isArray(rankHist?.weeks) ? rankHist.weeks : []);
  const topSeries = $derived(Array.isArray(rankHist?.top_series) ? rankHist.top_series.slice(0, 15) : []);
</script>

{#if rankHist}
  <section class="rounded-2xl border border-purple-800/50 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-base sm:text-lg font-black text-purple-300">
          {isEn ? 'Top-15 Honest CQI Rank Trajectory (Bump Chart)' : 'Траектория Топ-15 Honest CQI (Bump Chart)'}
        </h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? 'Weekly archived snapshots. Hover any series to highlight its trajectory once ≥ 2 weeks exist.'
            : 'Еженедельные архивные снимки. Наведите на серию для подсветки траектории (при ≥ 2 неделях).'}
        </p>
      </div>
      <div class="flex items-center gap-2">
        <a href={`${basePrefix}${lp}/movers/`} class="text-xs font-mono text-purple-300 hover:underline">{isEn ? 'Weekly Movers →' : 'Сдвиги недели →'}</a>
        <span class="rounded-lg border border-purple-500/40 bg-purple-950/50 px-2.5 py-1 font-mono text-xs text-purple-200">{rankHist.weeks_count} {isEn ? 'week(s)' : 'нед.'}</span>
      </div>
    </div>

    {#if rankHist.weeks_count >= 2}
      <div class="text-[10px] font-mono text-slate-400 sm:hidden text-right">
        {isEn ? '← scroll chart →' : '← прокрутите график →'}
      </div>
      <div class="overflow-x-auto">
        <svg viewBox="0 0 760 360" class="w-full min-w-[600px] h-auto" role="img" aria-label="Top-15 Honest CQI rank trajectory bump chart">
          {#each weeks as wk, wi}
            {@const x = 180 + (wi / Math.max(1, weeks.length - 1)) * 520}
            <g>
              <line x1={x} y1="26" x2={x} y2="342" stroke="#1e293b" stroke-width="1" />
              <text x={x} y="16" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">{wk}</text>
            </g>
          {/each}
          {#each topSeries as s, si}
            {@const col = colors[si % colors.length]}
            {@const pts = weeks.map((wk, wi) => {
              const pt = s.points?.[wk];
              if (!pt) return null;
              const x = 180 + (wi / Math.max(1, weeks.length - 1)) * 520;
              const y = 34 + (Math.min(16, Number(pt.rank || 16)) - 1) * 20;
              return `${x.toFixed(1)},${y.toFixed(1)}`;
            }).filter(Boolean).join(' ')}
            {@const firstPt = s.points?.[weeks[0]]}
            {@const labelY = firstPt ? 38 + (Math.min(16, Number(firstPt.rank || 16)) - 1) * 20 : 38 + si * 20}
            {@const isDim = hoveredId != null && hoveredId !== String(s.mal_id)}
            <g
              role="presentation"
              onmouseenter={() => { hoveredId = String(s.mal_id); }}
              onmouseleave={() => { hoveredId = null; }}
              style={`opacity:${isDim ? 0.22 : 1};transition:opacity .15s ease`}
            >
              <polyline fill="none" stroke={col} stroke-width={hoveredId === String(s.mal_id) ? 3.8 : 2.2} points={pts} stroke-opacity="0.92" />
              <text x="170" y={labelY} text-anchor="end" fill={hoveredId === String(s.mal_id) ? '#ffffff' : '#e2e8f0'} font-size="9.5" font-weight={hoveredId === String(s.mal_id) ? '800' : '600'}>
                {String(s.en || '').slice(0, 24)}
              </text>
            </g>
          {/each}
        </svg>
      </div>
    {:else}
      <div class="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-5 gap-2 text-xs">
        {#each topSeries as s}
          {@const wk = weeks[0]}
          {@const pt = s.points?.[wk] || {}}
          <a href={`${basePrefix}${lp}/anime/${s.mal_id}/`} class="rounded-xl border border-slate-800 bg-slate-950/70 hover:border-purple-500/50 p-2.5 flex items-center justify-between gap-2 transition">
            <div class="min-w-0">
              <div class="font-mono text-[10px] text-purple-300 font-bold">#{pt.rank ?? '?'} • {wk}</div>
              <div class="text-[11px] font-semibold text-slate-200 truncate">{s.en}</div>
            </div>
            <span class="font-mono text-[11px] font-bold text-emerald-400 shrink-0">{Number(pt.cqi_rank ?? 0).toFixed(2)}</span>
          </a>
        {/each}
      </div>
    {/if}
  </section>
{/if}
