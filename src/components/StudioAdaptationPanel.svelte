<script>
  let { report = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');
  let tab = $state('dedup'); // 'dedup' | 'studios' | 'directors' | 'elevated' | 'dropped'

  const activeStudios = $derived(
    tab === 'dedup'
      ? (report?.studios_franchise_dedup || report?.studios || [])
      : (report?.studios || [])
  );
  const topStudios = $derived(activeStudios.slice(0, 10));
  const botStudios = $derived([...activeStudios].reverse().slice(0, 10));
  const topDirs = $derived((report?.directors || []).slice(0, 12));

  function fmtAxis(dz) {
    if (!dz || typeof dz !== 'object') return [];
    const labels = isEn
      ? [['plot', 'Plot'], ['characters', 'Char'], ['pacing', 'Pace'], ['visuals', 'Vis']]
      : [['plot', 'Сюжет'], ['characters', 'Перс'], ['pacing', 'Темп'], ['visuals', 'Виз']];
    return labels
      .filter(([k]) => dz[k] != null)
      .map(([k, lbl]) => ({ k, lbl, v: Number(dz[k]) }));
  }
</script>

{#if report && (report.total_paired_works || 0) > 0}
  <section id="studio-adaptation-index" class="rounded-2xl border border-purple-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <span class="inline-flex items-center rounded-full border border-purple-500/40 bg-purple-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-purple-300">
          {isEn
            ? `Source → Anime • ${report.total_paired_works} pairs (${report.franchise_dedup_pairs || report.total_paired_works} franchise-dedup)`
            : `Первоисточник → Аниме • ${report.total_paired_works} пар (${report.franchise_dedup_pairs || report.total_paired_works} уник. франшиз)`}
        </span>
        <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
          {isEn ? 'Studio Adaptation Index' : 'Индекс экранизаций по студиям'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-3xl">
          {isEn
            ? `Empirical Bayes uplift vs global baseline (mean Δ CQI = ${Number(report.global_mean_delta_cqi).toFixed(3)}, k=3.0). Switch between Franchise-Dedup (1 entry per franchise so JoJo/Monogatari do not dominate) and All Pairs, with within-corpus Z-shifts per axis.`
            : `Смещение EB относительно средней дельты экранизации (средний Δ CQI = ${Number(report.global_mean_delta_cqi).toFixed(3)}, k=3.0). Доступен режим «1 пара на франшизу» (без перекоса от JoJo/Monogatari) и разбор сдвига Z по осям.`}
        </p>
      </div>
      <a href={`${basePrefix}${lp}/reading/`} class="rounded-xl border border-purple-600/60 bg-purple-950/40 hover:bg-purple-900/50 px-3 py-1.5 text-xs font-semibold text-purple-200 transition">
        {isEn ? 'Open Reading Edition →' : 'Открыть Reading Edition →'}
      </a>
    </div>

    <div class="flex flex-wrap gap-1.5 text-xs">
      <button type="button" onclick={() => (tab = 'dedup')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'dedup' ? 'border-emerald-400 bg-emerald-950/50 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Franchise-Dedup (n≥2)' : '1 на франшизу (n≥2)'}</button>
      <button type="button" onclick={() => (tab = 'studios')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'studios' ? 'border-purple-400 bg-purple-950/50 text-purple-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'All Pairs (n≥3)' : 'Все пары (n≥3)'}</button>
      <button type="button" onclick={() => (tab = 'directors')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'directors' ? 'border-cyan-400 bg-cyan-950/50 text-cyan-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Directors (n≥2)' : 'Режиссёры (n≥2)'}</button>
      <button type="button" onclick={() => (tab = 'elevated')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'elevated' ? 'border-amber-400 bg-amber-950/50 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Biggest Elevations' : 'Главные апгрейды'}</button>
      <button type="button" onclick={() => (tab = 'dropped')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'dropped' ? 'border-rose-400 bg-rose-950/50 text-rose-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Steepest Drops' : 'Главные просадки'}</button>
    </div>

    {#if tab === 'dedup' || tab === 'studios'}
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div class="space-y-2">
          <h3 class="text-xs font-bold uppercase tracking-wider text-emerald-300">{isEn ? 'Top Elevating Studios' : 'Лучше всего раскрывают первоисточник'}</h3>
          {#each topStudios as st (st.name)}
            {@const axes = fmtAxis(st.axis_dz)}
            <a href={`${basePrefix}${lp}/catalog/?studio=${encodeURIComponent(st.name)}`} class="block rounded-xl border border-slate-800 bg-slate-950/80 hover:border-emerald-500/40 px-3 py-2 text-xs transition space-y-1">
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <div class="font-semibold text-white truncate">{st.name} <span class="text-slate-400 font-mono text-[10px]">(n={st.n})</span></div>
                  <div class="text-[10px] text-slate-400 truncate">{isEn ? 'Best:' : 'Пик:'} {st.best_example}</div>
                </div>
                <div class="text-right font-mono shrink-0">
                  <div class="font-bold text-emerald-400">{st.eb_uplift_vs_avg >= 0 ? '+' : ''}{Number(st.eb_uplift_vs_avg).toFixed(3)}</div>
                  <div class="text-[10px] text-slate-400">Δ={st.mean_delta_cqi >= 0 ? '+' : ''}{Number(st.mean_delta_cqi).toFixed(2)}</div>
                </div>
              </div>
              {#if axes.length > 0}
                <div class="flex flex-wrap gap-1 font-mono text-[10px]">
                  {#each axes as ax (ax.k)}
                    <span class="rounded border px-1.5 py-0.5 {ax.v >= 0.25 ? 'border-emerald-700/50 bg-emerald-950/40 text-emerald-300' : ax.v <= -0.15 ? 'border-rose-700/50 bg-rose-950/40 text-rose-300' : 'border-slate-800 bg-slate-900 text-slate-300'}">
                      {ax.lbl} {ax.v >= 0 ? '+' : ''}{ax.v.toFixed(2)}
                    </span>
                  {/each}
                </div>
              {/if}
            </a>
          {/each}
        </div>
        <div class="space-y-2">
          <h3 class="text-xs font-bold uppercase tracking-wider text-rose-300">{isEn ? 'Below-Baseline Studios' : 'Чаще теряют относительно первоисточника'}</h3>
          {#each botStudios as st (st.name)}
            {@const axes = fmtAxis(st.axis_dz)}
            <a href={`${basePrefix}${lp}/catalog/?studio=${encodeURIComponent(st.name)}`} class="block rounded-xl border border-slate-800 bg-slate-950/80 hover:border-rose-500/40 px-3 py-2 text-xs transition space-y-1">
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <div class="font-semibold text-white truncate">{st.name} <span class="text-slate-400 font-mono text-[10px]">(n={st.n})</span></div>
                  <div class="text-[10px] text-slate-400 truncate">{isEn ? 'Low:' : 'Худш.:'} {st.worst_example}</div>
                </div>
                <div class="text-right font-mono shrink-0">
                  <div class="font-bold {st.eb_uplift_vs_avg >= 0 ? 'text-emerald-400' : 'text-rose-400'}">{st.eb_uplift_vs_avg >= 0 ? '+' : ''}{Number(st.eb_uplift_vs_avg).toFixed(3)}</div>
                  <div class="text-[10px] text-slate-400">Δ={st.mean_delta_cqi >= 0 ? '+' : ''}{Number(st.mean_delta_cqi).toFixed(2)}</div>
                </div>
              </div>
              {#if axes.length > 0}
                <div class="flex flex-wrap gap-1 font-mono text-[10px]">
                  {#each axes as ax (ax.k)}
                    <span class="rounded border px-1.5 py-0.5 {ax.v >= 0.25 ? 'border-emerald-700/50 bg-emerald-950/40 text-emerald-300' : ax.v <= -0.15 ? 'border-rose-700/50 bg-rose-950/40 text-rose-300' : 'border-slate-800 bg-slate-900 text-slate-300'}">
                      {ax.lbl} {ax.v >= 0 ? '+' : ''}{ax.v.toFixed(2)}
                    </span>
                  {/each}
                </div>
              {/if}
            </a>
          {/each}
        </div>
      </div>
    {:else if tab === 'directors'}
      <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
        {#each topDirs as d (d.name)}
          <div class="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-2">
            <div class="min-w-0">
              <div class="font-semibold text-white truncate">{d.name} <span class="text-slate-400 font-mono text-[10px]">(n={d.n})</span></div>
              <div class="text-[10px] text-slate-400 truncate">{d.best_example}</div>
            </div>
            <div class="font-mono font-bold shrink-0 {d.eb_uplift_vs_avg >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
              {d.eb_uplift_vs_avg >= 0 ? '+' : ''}{Number(d.eb_uplift_vs_avg).toFixed(3)}
            </div>
          </div>
        {/each}
      </div>
    {:else}
      <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
        {#each (tab === 'elevated' ? (report.top_elevated_adaptations || []) : (report.top_dropped_adaptations || [])) as p (`${p.reading_id}-${p.anime_mal_id}`)}
          <a href={`${basePrefix}${lp}/anime/${p.anime_mal_id}/`} class="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/80 hover:border-cyan-500/40 px-3 py-2 transition">
            <div class="min-w-0">
              <div class="font-semibold text-white truncate">{isEn ? p.anime_en : (p.anime_ru || p.anime_en)}</div>
              <div class="text-[10px] text-slate-400 truncate">{p.studio || '—'} • {isEn ? 'Source' : 'Ист.'} {Number(p.source_cqi).toFixed(2)} → {Number(p.anime_cqi).toFixed(2)}</div>
            </div>
            <span class="font-mono font-bold shrink-0 {p.delta_cqi >= 0 ? 'text-emerald-400' : 'text-rose-400'}">{p.delta_cqi >= 0 ? '+' : ''}{Number(p.delta_cqi).toFixed(2)}</span>
          </a>
        {/each}
      </div>
    {/if}
  </section>
{/if}
