<script>
  let { report = null, lang = 'ru' } = $props();
  let mode = $state('by_era');
  let rows = $derived((report && report[mode]) || []);
</script>

{#if report?.total_pairs}
  <section class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-xl space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-base font-black text-amber-300">
          {lang === 'en' ? 'Adaptations by Era, Format & Genre' : 'Адаптации по эпохам, форматам и жанрам'}
        </h2>
        <p class="text-[11px] text-slate-400">
          {lang === 'en'
            ? `Mean Δ (Anime CQI − Source CQI) across ${report.total_pairs} linked pairs.`
            : `Средняя Δ (Anime CQI − Source CQI) по ${report.total_pairs} связанным парам.`}
        </p>
      </div>
      <div class="flex gap-1 text-[10px] font-mono">
        {#each [['by_era', lang === 'en' ? 'Era' : 'Эпохи'], ['by_format', lang === 'en' ? 'Format' : 'Формат'], ['by_category', lang === 'en' ? 'Source' : 'Тип'], ['by_genre', lang === 'en' ? 'Genre' : 'Жанр']] as [id, lbl]}
          <button
            type="button"
            onclick={() => (mode = id)}
            class={`rounded-lg px-2 py-1 border cursor-pointer transition ${mode === id ? 'border-amber-500 bg-amber-500/20 text-amber-200 font-bold' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}`}
          >{lbl}</button>
        {/each}
      </div>
    </div>

    <div class="space-y-2 text-xs">
      {#each rows as r}
        {@const pct = Math.min(100, Math.abs(Number(r.mean_delta)) * 120)}
        <div class="grid grid-cols-[120px_1fr_110px] items-center gap-3">
          <span class="truncate text-slate-200 font-medium">{r.label} <span class="text-slate-400 font-mono text-[10px]">({r.n})</span></span>
          <div class="h-2.5 rounded-full bg-slate-800 overflow-hidden">
            <div class={`h-full rounded-full ${r.mean_delta >= 0 ? 'bg-emerald-400' : 'bg-rose-400'}`} style={`width:${Math.max(4, pct)}%`}></div>
          </div>
          <span class={`text-right font-mono font-bold ${r.mean_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
            {r.mean_delta >= 0 ? '+' : ''}{Number(r.mean_delta).toFixed(2)} · {r.anime_win_pct}%
          </span>
        </div>
      {/each}
    </div>
  </section>
{/if}
