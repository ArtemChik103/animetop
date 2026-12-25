<script>
  let { report = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');
  let mode = $state('buckets'); // 'buckets' | 'years'
  let metric = $state('scores'); // 'scores' | 'gap' | 'coverage' | 'eps'

  const rows = $derived(
    mode === 'years'
      ? (report?.years || [])
      : (report?.buckets_5y || [])
  );

  const W = 760;
  const H = 220;
  const PL = 46;
  const PR = 18;
  const PT = 18;
  const PB = 34;

  const bounds = $derived.by(() => {
    if (!rows.length) return { min: 0, max: 1 };
    if (metric === 'scores') {
      const vals = rows.flatMap((r) => [r.mean_cqi, r.mean_mal]).filter((v) => v != null).map(Number);
      return { min: Math.floor((Math.min(...vals) - 0.1) * 10) / 10, max: Math.ceil((Math.max(...vals) + 0.1) * 10) / 10 };
    }
    if (metric === 'gap') {
      const vals = rows.map((r) => Number(r.mean_east_minus_west_z ?? 0));
      const mx = Math.max(0.2, ...vals.map((v) => Math.abs(v))) * 1.15;
      return { min: -mx, max: mx };
    }
    if (metric === 'coverage') return { min: 0, max: 100 };
    const vals = rows.map((r) => Number(r.mean_episodes ?? 0)).filter((v) => v > 0);
    return { min: 0, max: Math.max(20, ...vals) * 1.12 };
  });

  /** @param {number} i */
  const sx = (i) => (rows.length <= 1 ? W / 2 : PL + (i / (rows.length - 1)) * (W - PL - PR));
  /** @param {number} v */
  const sy = (v) => PT + (1 - (v - bounds.min) / Math.max(0.01, bounds.max - bounds.min)) * (H - PT - PB);

  /** @param {string} key */
  const linePath = (key) =>
    rows
      .map((r, i) => (r[key] == null ? null : `${sx(i).toFixed(1)},${sy(Number(r[key])).toFixed(1)}`))
      .filter(Boolean)
      .join(' ');
</script>

{#if report && rows.length >= 2}
  <section class="rounded-3xl border border-slate-800 bg-slate-900/85 p-5 sm:p-6 space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
          {isEn ? 'Historical Trajectory' : 'Историческая траектория'}
        </div>
        <h2 class="text-lg sm:text-xl font-black text-white mt-0.5">
          {isEn
            ? `Evolution of Anime (${report.span_min}–${report.span_max}, ${report.year_count} years)`
            : `Эволюция аниме (${report.span_min}–${report.span_max}, ${report.year_count} лет)`}
        </h2>
        <p class="text-xs text-slate-400 mt-1">
          {isEn
            ? 'Track score inflation (MAL vs CQI), East−West z divergence, data coverage, and average episode counts across decades.'
            : 'Сдвиги инфляции оценок (MAL vs CQI), разрыв Восток−Запад (z), покрытие платформ и средняя длина сериалов по эпохам.'}
        </p>
      </div>
      <div class="flex flex-wrap gap-1.5 text-[11px]">
        <button type="button" onclick={() => (mode = 'buckets')} class="rounded-lg border px-2.5 py-1 font-mono cursor-pointer transition {mode === 'buckets' ? 'border-indigo-400 bg-indigo-500/20 text-white' : 'border-slate-700 bg-slate-950 text-slate-400'}">
          {isEn ? '5-Year' : '5-летки'}
        </button>
        <button type="button" onclick={() => (mode = 'years')} class="rounded-lg border px-2.5 py-1 font-mono cursor-pointer transition {mode === 'years' ? 'border-indigo-400 bg-indigo-500/20 text-white' : 'border-slate-700 bg-slate-950 text-slate-400'}">
          {isEn ? 'By Year' : 'По годам'}
        </button>
        <span class="w-px bg-slate-700 mx-0.5"></span>
        {#each [
          ['scores', isEn ? 'MAL vs CQI' : 'MAL vs CQI'],
          ['gap', isEn ? 'East−West z' : 'Восток−Запад z'],
          ['coverage', isEn ? 'Coverage %' : 'Покрытие %'],
          ['eps', isEn ? 'Avg Eps' : 'Ср. серии'],
        ] as [id, lbl] (id)}
          <button type="button" onclick={() => (metric = id)} class="rounded-lg border px-2.5 py-1 font-medium cursor-pointer transition {metric === id ? 'border-cyan-400 bg-cyan-500/20 text-white' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}">{lbl}</button>
        {/each}
      </div>
    </div>

    <div class="rounded-2xl border border-slate-800 bg-slate-950/90 p-3 overflow-x-auto">
      <svg viewBox="0 0 {W} {H}" class="w-full min-w-[560px] h-auto" role="img" aria-label={isEn ? 'Multi-decade anime evolution chart' : 'График эволюции аниме по десятилетиям'}>
        {#each [0, 0.25, 0.5, 0.75, 1] as t (t)}
          {@const yv = bounds.min + (bounds.max - bounds.min) * t}
          <line x1={PL} x2={W - PR} y1={sy(yv)} y2={sy(yv)} stroke="#1e293b" stroke-width="1" />
          <text x={PL - 6} y={sy(yv) + 3} text-anchor="end" fill="#64748b" font-size="9" font-family="monospace">{metric === 'coverage' ? `${Math.round(yv)}%` : yv.toFixed(metric === 'eps' ? 0 : 2)}</text>
        {/each}
        {#if metric === 'gap'}
          <line x1={PL} x2={W - PR} y1={sy(0)} y2={sy(0)} stroke="#475569" stroke-dasharray="4 4" stroke-width="1.2" />
        {/if}

        {#if metric === 'scores'}
          <polyline fill="none" stroke="#94a3b8" stroke-width="2" stroke-dasharray="4 3" points={linePath('mean_mal')} />
          <polyline fill="none" stroke="#22d3ee" stroke-width="2.5" points={linePath('mean_cqi')} />
          {#each rows as r, i (r.label)}
            {#if r.mean_cqi != null}
              <circle cx={sx(i)} cy={sy(Number(r.mean_cqi))} r={mode === 'years' ? 2.5 : 4} fill="#22d3ee">
                <title>{r.label}: CQI {r.mean_cqi} | MAL {r.mean_mal} | n={r.n} | top={r.top_studio}</title>
              </circle>
            {/if}
          {/each}
        {:else if metric === 'gap'}
          <polyline fill="none" stroke="#f472b6" stroke-width="2.5" points={linePath('mean_east_minus_west_z')} />
          {#each rows as r, i (r.label)}
            {#if r.mean_east_minus_west_z != null}
              <circle cx={sx(i)} cy={sy(Number(r.mean_east_minus_west_z))} r={mode === 'years' ? 2.5 : 4} fill={r.mean_east_minus_west_z >= 0 ? '#34d399' : '#fb7185'}>
                <title>{r.label}: East−West z = {r.mean_east_minus_west_z >= 0 ? '+' : ''}{r.mean_east_minus_west_z} (n={r.n})</title>
              </circle>
            {/if}
          {/each}
        {:else if metric === 'coverage'}
          <polyline fill="none" stroke="#34d399" stroke-width="2.3" points={linePath('p4_plus_pct')} />
          <polyline fill="none" stroke="#fbbf24" stroke-width="2" points={linePath('p5_pct')} />
          <polyline fill="none" stroke="#fb7185" stroke-width="2" stroke-dasharray="4 3" points={linePath('low_conf_pct')} />
        {:else}
          <polyline fill="none" stroke="#a78bfa" stroke-width="2.5" points={linePath('mean_episodes')} />
          {#each rows as r, i (r.label)}
            {#if r.mean_episodes != null}
              <circle cx={sx(i)} cy={sy(Number(r.mean_episodes))} r={mode === 'years' ? 2.5 : 4} fill="#a78bfa">
                <title>{r.label}: {r.mean_episodes} eps avg (n={r.n})</title>
              </circle>
            {/if}
          {/each}
        {/if}

        {#each rows as r, i (r.label)}
          {#if mode === 'buckets' || i % Math.max(1, Math.floor(rows.length / 10)) === 0 || i === rows.length - 1}
            <text x={sx(i)} y={H - 12} text-anchor="middle" fill="#94a3b8" font-size="9" font-family="monospace">{r.label}</text>
          {/if}
        {/each}
      </svg>
    </div>

    <div class="flex flex-wrap items-center gap-4 text-[11px] text-slate-400">
      {#if metric === 'scores'}
        <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 bg-cyan-400"></span>Honest CQI</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 border-t border-dashed border-slate-400"></span>MAL Score</span>
      {:else if metric === 'gap'}
        <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-emerald-400"></span>{isEn ? 'East > West' : 'Восток > Запад'}</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-rose-400"></span>{isEn ? 'West > East' : 'Запад > Восток'}</span>
      {:else if metric === 'coverage'}
        <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 bg-emerald-400"></span>4/5+ {isEn ? 'platforms' : 'платформ'}</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 bg-amber-400"></span>5/5 {isEn ? 'platforms' : 'платформ'}</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 border-t border-dashed border-rose-400"></span>low conf %</span>
      {:else}
        <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 bg-violet-400"></span>{isEn ? 'Mean episodes (<=200)' : 'Средняя длина (<=200 эп.)'}</span>
      {/if}
    </div>
  </section>
{/if}
