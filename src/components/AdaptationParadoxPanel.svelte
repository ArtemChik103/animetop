<script>
  let { report = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let entity = $state('studio'); // 'studio' | 'director'
  let view = $state('best'); // 'best' | 'source'

  const rows = $derived.by(() => {
    if (entity === 'director') {
      return view === 'source'
        ? (report?.source_stronger_directors || [])
        : (report?.best_directors || []);
    }
    return view === 'source'
      ? (report?.source_stronger_studios || [])
      : (report?.best_adapters || []);
  });
  const hasDirectors = $derived((report?.best_directors?.length || 0) > 0);
</script>

{#if report && (report.best_adapters?.length || 0) > 0}
  <section id="adaptation-paradox" class="rounded-3xl border border-slate-800 bg-slate-900/85 p-5 sm:p-6 space-y-4 shadow-xl">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-amber-300">
          {isEn ? 'Cross-Media Studio & Director Audit' : 'Аудит студий и режиссёров по экранизациям'}
        </div>
        <h2 class="text-lg sm:text-xl font-black text-white mt-0.5">
          {isEn
            ? `Adaptation Paradox (${report.studios_with_2plus_pairs} studios${hasDirectors ? `, ${report.directors_with_2plus_pairs} directors` : ''}, ${report.total_pairs} pairs)`
            : `Парадокс экранизации (${report.studios_with_2plus_pairs} студий${hasDirectors ? `, ${report.directors_with_2plus_pairs} режиссёров` : ''}, ${report.total_pairs} пар)`}
        </h2>
        <p class="text-xs text-slate-400 mt-1">
          {isEn
            ? 'Mean Δ (Anime CQI − Source CQI) across studios and directors with ≥2 adapted works in Reading Edition.'
            : 'Средняя Δ (Anime CQI − Source CQI) для студий и режиссёров с ≥2 экранизациями в Reading Edition.'}
        </p>
      </div>
      <div class="flex flex-wrap gap-1.5 text-xs">
        {#if hasDirectors}
          <button type="button" onclick={() => (entity = 'studio')} class="rounded-xl border px-2.5 py-1.5 font-semibold cursor-pointer transition {entity === 'studio' ? 'border-amber-400 bg-amber-950/50 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-400'}">
            {isEn ? 'Studios' : 'Студии'}
          </button>
          <button type="button" onclick={() => (entity = 'director')} class="rounded-xl border px-2.5 py-1.5 font-semibold cursor-pointer transition {entity === 'director' ? 'border-cyan-400 bg-cyan-950/50 text-cyan-200' : 'border-slate-700 bg-slate-950 text-slate-400'}">
            {isEn ? 'Directors' : 'Режиссёры'}
          </button>
        {/if}
        <button type="button" onclick={() => (view = 'best')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer transition {view === 'best' ? 'border-emerald-400 bg-emerald-950/50 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-400'}">
          {isEn ? 'Best Adapters ↑' : 'Улучшают оригинал ↑'}
        </button>
        <button type="button" onclick={() => (view = 'source')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer transition {view === 'source' ? 'border-rose-400 bg-rose-950/50 text-rose-200' : 'border-slate-700 bg-slate-950 text-slate-400'}">
          {isEn ? 'Source Wins ↓' : 'Оригинал сильнее ↓'}
        </button>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
      {#each rows.slice(0, 10) as st (st.studio || st.director)}
        {@const label = st.studio || st.director}
        {@const href = st.studio
          ? `${basePrefix}${isEn ? '/en' : ''}/catalog/?studio=${encodeURIComponent(st.studio)}`
          : `${basePrefix}${isEn ? '/en' : ''}/creators/?q=${encodeURIComponent(st.director)}`}
        <div class="rounded-2xl border border-slate-800 bg-slate-950/80 p-3.5 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <a {href} class="font-bold text-white hover:text-cyan-300 truncate">{label}</a>
            <span class="font-mono font-bold shrink-0 {st.mean_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
              {st.mean_delta >= 0 ? '+' : ''}{Number(st.mean_delta).toFixed(3)}
            </span>
          </div>
          <div class="flex items-center justify-between text-[10px] font-mono text-slate-400">
            <span>n={st.n} • {st.anime_wins}A / {st.source_wins}S</span>
            <span>{st.examples?.[0] ? `${st.examples[0].en} (${st.examples[0].delta >= 0 ? '+' : ''}${Number(st.examples[0].delta).toFixed(2)})` : ''}</span>
          </div>
          <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
            <div class="h-full rounded-full {st.mean_delta >= 0 ? 'bg-emerald-400' : 'bg-rose-400'}" style="width:{Math.max(8, Math.min(100, 50 + st.mean_delta * 45))}%"></div>
          </div>
        </div>
      {/each}
    </div>

    {#if report.by_category?.length}
      <div class="flex flex-wrap gap-2 pt-1 font-mono text-[11px]">
        {#each report.by_category as c (c.category)}
          <span class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-300">
            <strong class="text-amber-300">{c.category}</strong>: n={c.n}, Δ=<strong class="{c.mean_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}">{c.mean_delta >= 0 ? '+' : ''}{c.mean_delta.toFixed(3)}</strong> ({c.anime_win_pct}% A)
          </span>
        {/each}
      </div>
    {/if}
  </section>
{/if}
