<script>
  let { data = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '' : '/ru');
  let metric = $state('overlap'); // 'overlap' | 'rho'

  const lenses = $derived(Array.isArray(data?.lenses) ? data.lenses : []);
  const matrix = $derived(Array.isArray(data?.matrix) ? data.matrix : []);

  /** @param {any} c */
  function cellColor(c) {
    const val = metric === 'rho' ? Number(c.spearman_rho) : Number(c.overlap_100) / 100;
    if (val >= 0.92) return 'bg-emerald-900/70 text-emerald-100';
    if (val >= 0.80) return 'bg-cyan-900/60 text-cyan-100';
    if (val >= 0.65) return 'bg-indigo-900/55 text-indigo-100';
    return 'bg-amber-950/60 text-amber-200';
  }
</script>

{#if data && matrix.length > 0}
  <section id="ranking-sensitivity" class="rounded-2xl border border-indigo-500/35 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="text-xl font-black text-white tracking-tight">
          {isEn ? `Ranking Sensitivity Matrix (Top-${data.top_k} · n=${data.n_titles})` : `Матрица устойчивости рейтингов (Top-${data.top_k} · n=${data.n_titles})`}
        </h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? 'How strongly Top-100 and global ordering shift between Curator, Reviews-First, Conservative LCB −90%, Critics, Hall of Fame, and raw MAL.'
            : 'Насколько сильно меняются Top-100 и глобальный порядок между Curator, Reviews-First, LCB −90%, Critics, Hall of Fame и сырым MAL.'}
        </p>
      </div>
      <div class="flex gap-1.5 text-[11px] font-mono">
        <button
          type="button"
          onclick={() => { metric = 'overlap'; }}
          class={`rounded-lg border px-2.5 py-1 cursor-pointer ${metric === 'overlap' ? 'border-indigo-400 bg-indigo-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-300'}`}
        >
          {isEn ? 'Top-100 Overlap' : 'Пересечение Top-100'}
        </button>
        <button
          type="button"
          onclick={() => { metric = 'rho'; }}
          class={`rounded-lg border px-2.5 py-1 cursor-pointer ${metric === 'rho' ? 'border-indigo-400 bg-indigo-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-300'}`}
        >
          Spearman ρ
        </button>
      </div>
    </div>

    <div class="overflow-x-auto">
      <table class="w-full text-[11px] font-mono border-separate border-spacing-1">
        <thead>
          <tr class="text-slate-400">
            <th class="text-left pr-2 py-1">{isEn ? 'Lens' : 'Режим'}</th>
            {#each lenses as l}
              <th class="text-center px-2 py-1">{l.label}</th>
            {/each}
          </tr>
        </thead>
        <tbody>
          {#each matrix as row}
            <tr>
              <td class="pr-2 py-1 text-slate-200 font-bold whitespace-nowrap">{row.label}</td>
              {#each row.cells as cell}
                <td class={`rounded-lg px-2 py-1.5 text-center font-bold ${cellColor(cell)}`} title={`Overlap=${cell.overlap_100}/100 · Jaccard=${cell.jaccard_100} · ρ=${cell.spearman_rho}`}>
                  {metric === 'rho' ? Number(cell.spearman_rho).toFixed(3) : `${cell.overlap_100}%`}
                </td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px] font-mono">
      <div class="rounded-xl border border-rose-500/30 bg-rose-950/20 p-3 space-y-1.5">
        <div class="font-sans text-[11px] font-bold text-rose-300">
          {isEn ? 'Biggest drops under LCB −90% (Top-200)' : 'Наибольшее падение при LCB −90% (Top-200)'}
        </div>
        {#each (data.lcb_most_penalized || []).slice(0, 5) as x}
          <div class="flex items-center justify-between gap-2">
            <a href={`${basePrefix}${lp}/anime/${x.mal_id}/`} class="font-sans text-slate-200 hover:text-rose-200 truncate">{x.en}</a>
            <span class="shrink-0 text-rose-300">#{x.curator_rank}→#{x.lcb_rank} ({x.conf})</span>
          </div>
        {/each}
      </div>
      <div class="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-3 space-y-1.5">
        <div class="font-sans text-[11px] font-bold text-emerald-300">
          {isEn ? 'Biggest climbs under LCB −90% (Top-200)' : 'Наибольший рост при LCB −90% (Top-200)'}
        </div>
        {#each (data.lcb_most_promoted || []).slice(0, 5) as x}
          <div class="flex items-center justify-between gap-2">
            <a href={`${basePrefix}${lp}/anime/${x.mal_id}/`} class="font-sans text-slate-200 hover:text-emerald-200 truncate">{x.en}</a>
            <span class="shrink-0 text-emerald-300">#{x.curator_rank}→#{x.lcb_rank} ({x.conf})</span>
          </div>
        {/each}
      </div>
    </div>
  </section>
{/if}
