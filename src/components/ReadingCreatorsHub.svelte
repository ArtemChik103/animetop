<script>
  let { report = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let query = $state('');
  let sortBy = $state('works'); // 'works' | 'cqi' | 'delta'
  let showCount = $state(24);

  const filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    return (report?.creators || [])
      .filter((c) => !q || String(c.name || '').toLowerCase().includes(q) || (c.works || []).some((w) => String(w.en || '').toLowerCase().includes(q)))
      .sort((a, b) => {
        if (sortBy === 'cqi') return Number(b.avg_cqi ?? 0) - Number(a.avg_cqi ?? 0);
        if (sortBy === 'delta') return Number(b.mean_adaptation_delta ?? -99) - Number(a.mean_adaptation_delta ?? -99);
        return Number(b.works_count ?? 0) - Number(a.works_count ?? 0) || Number(b.avg_cqi ?? 0) - Number(a.avg_cqi ?? 0);
      });
  });

  $effect(() => {
    void query;
    void sortBy;
    showCount = 24;
  });
</script>

<div class="space-y-5">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <input
      type="text"
      bind:value={query}
      placeholder={isEn ? 'Search author, artist, or title...' : 'Поиск по автору, художнику или тайтлу...'}
      class="w-full sm:w-80 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2 text-xs text-slate-200 placeholder-slate-400 focus:border-amber-400 focus:outline-none"
    />
    <div class="inline-flex rounded-xl border border-slate-700 bg-slate-950 p-0.5 text-xs">
      <button type="button" onclick={() => (sortBy = 'works')} class="px-3 py-1 rounded-lg cursor-pointer {sortBy === 'works' ? 'bg-amber-600 text-white font-bold' : 'text-slate-300'}">{isEn ? 'Works' : 'Работы'}</button>
      <button type="button" onclick={() => (sortBy = 'cqi')} class="px-3 py-1 rounded-lg cursor-pointer {sortBy === 'cqi' ? 'bg-amber-600 text-white font-bold' : 'text-slate-300'}">{isEn ? 'Avg CQI' : 'Средний CQI'}</button>
      <button type="button" onclick={() => (sortBy = 'delta')} class="px-3 py-1 rounded-lg cursor-pointer {sortBy === 'delta' ? 'bg-amber-600 text-white font-bold' : 'text-slate-300'}">{isEn ? 'Adapt Δ' : 'Δ адаптации'}</button>
    </div>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
    {#each filtered.slice(0, showCount) as c (c.name)}
      <article class="rounded-2xl border border-slate-800 bg-slate-900/85 p-4 space-y-2.5 shadow-lg">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <h2 class="text-sm font-black text-white truncate">{c.name}</h2>
            <div class="text-[10px] font-mono text-amber-300">{(c.roles || []).join(' • ')}</div>
          </div>
          <div class="text-right font-mono shrink-0">
            <div class="text-sm font-black text-emerald-400">{Number(c.avg_cqi).toFixed(2)}</div>
            <div class="text-[10px] text-slate-400">{c.works_count} {isEn ? 'works' : 'раб.'}</div>
          </div>
        </div>
        {#if c.mean_adaptation_delta != null}
          <div class="text-[10px] font-mono rounded-lg border border-slate-800 bg-slate-950 px-2 py-1 text-slate-300">
            {isEn ? 'Anime − Source Δ:' : 'Аниме − Книга Δ:'}
            <strong class={c.mean_adaptation_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
              {c.mean_adaptation_delta >= 0 ? '+' : ''}{Number(c.mean_adaptation_delta).toFixed(3)}
            </strong>
            <span class="text-slate-400"> ({c.adapted_count})</span>
          </div>
        {/if}
        <ul class="space-y-1 text-xs">
          {#each (c.works || []).slice(0, 4) as w (w.id)}
            {@const wc = w.cat || w.reading_category || ''}
            {@const fmt = wc === 'light_novel' ? 'LN' : wc === 'web_novel' || String(w.id).startsWith('wn_') ? 'WN' : wc === 'manhwa' ? 'KR' : wc === 'manhua' ? 'CN' : 'MG'}
            <li class="flex items-center justify-between gap-2 min-w-0">
              <div class="flex items-center gap-1.5 min-w-0">
                <span class="shrink-0 rounded bg-slate-800 border border-slate-700 px-1 py-0.2 text-[10px] font-mono text-slate-300">{fmt}</span>
                <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/${w.id}/`} class="text-slate-200 hover:text-amber-300 truncate">{isEn ? w.en : (w.ru || w.en)}</a>
              </div>
              <span class="font-mono text-[10px] text-slate-400 shrink-0">{Number(w.cqi_rank).toFixed(2)}</span>
            </li>
          {/each}
        </ul>
      </article>
    {/each}
  </div>

  {#if filtered.length > showCount}
    <div class="text-center pt-2">
      <button
        type="button"
        onclick={() => (showCount += 24)}
        class="rounded-xl border border-amber-500/50 bg-amber-950/50 hover:bg-amber-900/60 px-5 py-2 text-xs font-bold text-amber-200 cursor-pointer transition"
      >
        {isEn ? `Show more (${filtered.length - showCount} left)` : `Показать ещё (${filtered.length - showCount} осталось)`}
      </button>
    </div>
  {/if}
</div>
