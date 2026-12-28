<script>
  let { rows = [], lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');

  let winner = $state('all'); // 'all' | 'gemini' | 'qwen' | 'tie'
  let sortBy = $state('gap'); // 'gap' | 'cqi' | 'gemini' | 'qwen'
  let query = $state('');
  let showAll = $state(false);

  const counts = $derived.by(() => {
    let g = 0, q = 0, t = 0;
    for (const r of rows) {
      if (r.v === 'gemini') g += 1;
      else if (r.v === 'qwen') q += 1;
      else t += 1;
    }
    return { all: rows.length, gemini: g, qwen: q, tie: t };
  });

  const filtered = $derived.by(() => {
    const ql = query.trim().toLowerCase();
    return rows
      .filter((/** @type {any} */ r) => {
        if (winner !== 'all' && r.v !== winner) return false;
        if (ql) {
          const hay = `${r.en || ''} ${r.ru || ''} ${(r.genres || []).join(' ')} ${r.id}`.toLowerCase();
          if (!hay.includes(ql)) return false;
        }
        return true;
      })
      .sort((/** @type {any} */ a, /** @type {any} */ b) => {
        if (sortBy === 'cqi') return Number(b.cqi ?? -1) - Number(a.cqi ?? -1);
        if (sortBy === 'gemini') return Number(b.g ?? -1) - Number(a.g ?? -1);
        if (sortBy === 'qwen') return Number(b.q ?? -1) - Number(a.q ?? -1);
        return Number(b.gap ?? 0) - Number(a.gap ?? 0);
      });
  });

  const visibleRows = $derived(showAll ? filtered : filtered.slice(0, 24));
</script>

{#if rows.length > 0}
  <section id="arbitration-explorer" class="rounded-2xl border border-rose-500/35 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="text-xl font-black text-white tracking-tight">
          {isEn ? `3-Model Blind Arbitration Explorer (${rows.length} disputes)` : `Браузер слепого арбитража 3M (${rows.length} споров)`}
        </h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? 'Every |Qwen − Gemini| > 1.5 case arbitrated blind by openai/gpt-oss-120b (fallback gemini-3.1-flash-lite). Filter by winner or sort by gap.'
            : 'Каждый спор |Qwen − Gemini| > 1.5, рассуженный вслепую моделью openai/gpt-oss-120b (резерв gemini-3.1-flash-lite). Фильтр по победителю и сортировка по |Δ|.'}
        </p>
      </div>
      <div class="flex flex-wrap gap-1.5 text-[11px] font-mono">
        {#each [['all', isEn ? 'All' : 'Все', counts.all], ['gemini', 'Gemini', counts.gemini], ['qwen', 'Qwen', counts.qwen], ['tie', isEn ? 'Tie' : 'Ничья', counts.tie]] as [k, lbl, cnt]}
          <button
            type="button"
            onclick={() => { winner = String(k); showAll = false; }}
            class={`rounded-lg border px-2.5 py-1 cursor-pointer transition ${winner === k ? 'border-rose-400 bg-rose-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-300 hover:text-white'}`}
          >
            {lbl} ({cnt})
          </button>
        {/each}
      </div>
    </div>

    <div class="flex flex-wrap items-center gap-2 text-xs">
      <input
        type="search"
        bind:value={query}
        placeholder={isEn ? 'Search title, genre, MAL ID…' : 'Поиск по названию, жанру, MAL ID…'}
        aria-label={isEn ? 'Search arbitrated disputes' : 'Поиск по спорам'}
        class="flex-1 min-w-[200px] rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100 placeholder-slate-500"
      />
      <select
        bind:value={sortBy}
        aria-label={isEn ? 'Sort disputes' : 'Сортировка споров'}
        class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200 font-mono text-[11px]"
      >
        <option value="gap">{isEn ? 'Sort: |Gemini − Qwen|' : 'Сорт.: |Gemini − Qwen|'}</option>
        <option value="cqi">{isEn ? 'Sort: CQI_rank' : 'Сорт.: CQI_rank'}</option>
        <option value="gemini">{isEn ? 'Sort: Gemini score' : 'Сорт.: балл Gemini'}</option>
        <option value="qwen">{isEn ? 'Sort: Qwen score' : 'Сорт.: балл Qwen'}</option>
      </select>
    </div>

    <div class="overflow-x-auto">
      <table class="w-full text-[11px] font-mono">
        <thead>
          <tr class="text-slate-400 border-b border-slate-800 text-left">
            <th class="py-1.5 pr-3">{isEn ? 'Title' : 'Тайтл'}</th>
            <th class="py-1.5 px-2 text-right">Year</th>
            <th class="py-1.5 px-2 text-right">Qwen</th>
            <th class="py-1.5 px-2 text-right">Gemini</th>
            <th class="py-1.5 px-2 text-right">Arb</th>
            <th class="py-1.5 px-2 text-right">|Δ|</th>
            <th class="py-1.5 px-2 text-center">{isEn ? 'Closer to' : 'Ближе к'}</th>
            <th class="py-1.5 pl-2 text-right">CQI</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/50">
          {#each visibleRows as r}
            <tr class="hover:bg-slate-800/35">
              <td class="py-1.5 pr-3 font-sans max-w-[260px] truncate">
                <a href={`${basePrefix}${lp}/anime/${r.id}/`} class="text-slate-100 hover:text-cyan-300 font-semibold transition">
                  {isEn ? r.en : (r.ru || r.en)}
                </a>
              </td>
              <td class="py-1.5 px-2 text-right text-slate-400">{r.year ?? '—'}</td>
              <td class="py-1.5 px-2 text-right text-amber-200">{Number(r.q).toFixed(2)}</td>
              <td class="py-1.5 px-2 text-right text-emerald-200">{Number(r.g).toFixed(2)}</td>
              <td class="py-1.5 px-2 text-right text-cyan-300 font-bold">{Number(r.a).toFixed(2)}</td>
              <td class="py-1.5 px-2 text-right text-rose-300 font-bold">{Number(r.gap).toFixed(2)}</td>
              <td class="py-1.5 px-2 text-center">
                <span class={`inline-block rounded px-1.5 py-0.5 text-[10px] font-bold border ${r.v === 'gemini' ? 'border-emerald-600/50 bg-emerald-950/50 text-emerald-300' : r.v === 'qwen' ? 'border-amber-600/50 bg-amber-950/50 text-amber-300' : 'border-slate-600 bg-slate-800 text-slate-300'}`}>
                  {r.v}
                </span>
              </td>
              <td class="py-1.5 pl-2 text-right text-slate-200">{r.cqi != null ? Number(r.cqi).toFixed(2) : '—'}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    {#if filtered.length > 24}
      <div class="flex items-center justify-between text-xs text-slate-400">
        <span>{isEn ? `Showing ${visibleRows.length} of ${filtered.length}` : `Показано ${visibleRows.length} из ${filtered.length}`}</span>
        <button
          type="button"
          onclick={() => { showAll = !showAll; }}
          class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1 font-mono text-[11px] text-cyan-300 cursor-pointer"
        >
          {showAll ? (isEn ? 'Collapse to 24' : 'Свернуть до 24') : (isEn ? `Show all ${filtered.length}` : `Показать все ${filtered.length}`)}
        </button>
      </div>
    {/if}
  </section>
{/if}
