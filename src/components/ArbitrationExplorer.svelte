<script>
  import { onMount } from 'svelte';

  let { rows = [], disputeRates = null, sliceAudit = null, routingOof = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');
  let loadedRows = $state(/** @type {any[]} */ ([]));
  let loading = $state(false);
  const allRows = $derived(rows.length > 0 ? rows : loadedRows);

  onMount(async () => {
    if (rows.length > 0) return;
    loading = true;
    try {
      const res = await fetch(`${basePrefix}/data/absa_arbitration_list.json`);
      if (res.ok) {
        const raw = await res.json();
        if (Array.isArray(raw)) loadedRows = raw;
      }
    } finally {
      loading = false;
    }
  });

  let winner = $state('all'); // 'all' | 'gemini' | 'qwen' | 'tie'
  let sortBy = $state('gap'); // 'gap' | 'cqi' | 'gemini' | 'qwen'
  let query = $state('');
  let showAll = $state(false);
  let rateTab = $state('genre'); // 'genre' | 'decade'

  // Guess Who Agreed mini-quiz (3 disputes with |Δ| >= 2.0)
  let quizSeed = $state(0);
  let quizAnswers = $state(/** @type {Record<string, string>} */ ({}));
  const quizPool = $derived(allRows.filter((/** @type {any} */ r) => (r.v === 'gemini' || r.v === 'qwen') && Number(r.gap) >= 2.0));
  const quizItems = $derived.by(() => {
    if (quizPool.length === 0) return [];
    const out = [];
    const step = Math.max(1, Math.floor(quizPool.length / 3));
    const start = (quizSeed * 7) % quizPool.length;
    for (let i = 0; i < Math.min(3, quizPool.length); i++) {
      out.push(quizPool[(start + i * step) % quizPool.length]);
    }
    return out;
  });
  const quizScore = $derived(quizItems.filter((it) => quizAnswers[String(it.id)] === it.v).length);
  const quizAnswered = $derived(quizItems.filter((it) => Boolean(quizAnswers[String(it.id)])).length);

  const counts = $derived.by(() => {
    let g = 0, q = 0, t = 0;
    for (const r of allRows) {
      if (r.v === 'gemini') g += 1;
      else if (r.v === 'qwen') q += 1;
      else t += 1;
    }
    return { all: allRows.length, gemini: g, qwen: q, tie: t };
  });

  const filtered = $derived.by(() => {
    const ql = query.trim().toLowerCase();
    return allRows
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

<section id="arbitration-explorer" class="rounded-2xl border border-rose-500/35 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div>
      <h2 class="text-xl font-black text-white tracking-tight">
        {isEn ? `3-Model Blind Arbitration Explorer (${allRows.length || '315'} disputes)` : `Браузер слепого арбитража 3M (${allRows.length || '315'} споров)`}
      </h2>
      <p class="text-xs text-slate-400 mt-0.5">
        {loading
          ? (isEn ? 'Loading arbitrated disputes…' : 'Загружаю список споров…')
          : isEn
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

    {#if disputeRates}
      {@const rateRows = rateTab === 'decade' ? (disputeRates.by_decade || []) : (disputeRates.by_genre || []).slice(0, 10)}
      <div class="border-t border-slate-800 pt-4 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="text-xs font-black uppercase tracking-wider text-amber-300">
            {isEn ? `Normalized Dispute Odds Ratios (base ${disputeRates.baseline_rate_pct}%)` : `Нормированные odds ratio споров (база ${disputeRates.baseline_rate_pct}%)`}
          </div>
          <div class="flex gap-1 text-[10px] font-mono">
            <button type="button" onclick={() => { rateTab = 'genre'; }} class={`rounded border px-2 py-0.5 cursor-pointer ${rateTab === 'genre' ? 'border-amber-400 bg-amber-950/50 text-amber-200 font-bold' : 'border-slate-700 text-slate-400'}`}>{isEn ? 'Genres' : 'Жанры'}</button>
            <button type="button" onclick={() => { rateTab = 'decade'; }} class={`rounded border px-2 py-0.5 cursor-pointer ${rateTab === 'decade' ? 'border-amber-400 bg-amber-950/50 text-amber-200 font-bold' : 'border-slate-700 text-slate-400'}`}>{isEn ? 'Decades' : 'Эпохи'}</button>
          </div>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2 text-[11px] font-mono">
          {#each rateRows as rr}
            <div class={`rounded-xl border p-2.5 ${rr.p_value < 0.05 && rr.odds_ratio > 1 ? 'border-rose-500/50 bg-rose-950/25' : 'border-slate-800 bg-slate-950/70'}`}>
              <div class="font-sans font-bold text-slate-100 truncate">{rr.bucket}{rr.p_value < 0.05 ? ' ★' : ''}</div>
              <div class="text-slate-300 mt-0.5">{rr.rate_pct}% ({rr.disputes}/{rr.total})</div>
              <div class="text-[10px] text-slate-400">OR {rr.odds_ratio} [{rr.ci95_low}–{rr.ci95_high}] p={rr.p_value}</div>
            </div>
          {/each}
        </div>
      </div>
    {/if}

    {#if quizItems.length > 0}
      <div id="guess-who-agreed" class="border-t border-slate-800 pt-4 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="text-xs font-black uppercase tracking-wider text-cyan-300">
            {isEn ? `Mini-Quiz: Who did gpt-oss-120b agree with? (${quizScore}/${quizAnswered})` : `Мини-квиз: с кем согласилась gpt-oss-120b? (${quizScore}/${quizAnswered})`}
          </div>
          <button type="button" onclick={() => { quizSeed += 1; quizAnswers = {}; }} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[10px] font-mono text-cyan-300 cursor-pointer">
            {isEn ? 'Next 3 disputes' : 'Другие 3 спора'}
          </button>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-2.5 text-xs">
          {#each quizItems as qit}
            {@const picked = quizAnswers[String(qit.id)]}
            <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3 space-y-2">
              <a href={`${basePrefix}${lp}/anime/${qit.id}/`} class="font-bold text-slate-100 hover:text-cyan-300 line-clamp-1">{isEn ? qit.en : (qit.ru || qit.en)}</a>
              <div class="font-mono text-[10px] text-slate-400">Qwen {Number(qit.q).toFixed(2)} vs Gemini {Number(qit.g).toFixed(2)} (|Δ|={Number(qit.gap).toFixed(2)})</div>
              <div class="flex gap-1.5 font-mono text-[11px]">
                {#each ['gemini', 'qwen'] as choice}
                  <button
                    type="button"
                    disabled={Boolean(picked)}
                    onclick={() => { quizAnswers = { ...quizAnswers, [String(qit.id)]: choice }; }}
                    class={`flex-1 rounded-lg border py-1 cursor-pointer transition ${picked ? (qit.v === choice ? 'border-emerald-500 bg-emerald-950/60 text-emerald-200 font-bold' : picked === choice ? 'border-rose-500 bg-rose-950/60 text-rose-200' : 'border-slate-800 text-slate-500') : 'border-slate-700 bg-slate-900 hover:border-cyan-500 text-slate-200'}`}
                  >
                    {choice === 'gemini' ? 'Gemini' : 'Qwen'}
                  </button>
                {/each}
              </div>
              {#if picked}
                <div class="text-[10px] font-mono text-cyan-300">Arb: {Number(qit.a).toFixed(2)} → {picked === qit.v ? (isEn ? 'Correct!' : 'Верно!') : (isEn ? `Closer to ${qit.v}` : `Ближе к ${qit.v}`)}</div>
              {/if}
            </div>
          {/each}
        </div>
      </div>
    {/if}
    {#if Array.isArray(sliceAudit?.slices) && sliceAudit.slices.length > 0}
      <div class="border-t border-slate-800 pt-4 space-y-2">
        <div class="text-xs font-black uppercase tracking-wider text-emerald-300">
          {isEn ? '2M Mean vs 3M Median Inside High-Dispute Slices' : '2M Среднее vs 3M Медиана внутри спорных срезов'}
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-[11px] font-mono">
            <thead>
              <tr class="text-slate-400 border-b border-slate-800 text-left">
                <th class="py-1 pr-2">Slice</th>
                <th class="py-1 px-2 text-right">n</th>
                <th class="py-1 px-2 text-right">Votes (G/Q)</th>
                <th class="py-1 px-2 text-right">rev_adj 2M → 3M</th>
                <th class="py-1 pl-2 text-right">east_z 2M → 3M</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/50">
              {#each sliceAudit.slices as sl}
                <tr>
                  <td class="py-1 pr-2 text-slate-100 font-bold">{sl.slice}</td>
                  <td class="py-1 px-2 text-right text-slate-400">{sl.n_arbitrated}</td>
                  <td class="py-1 px-2 text-right text-slate-300">{sl.votes.gemini}/{sl.votes.qwen}</td>
                  <td class="py-1 px-2 text-right text-emerald-300">{sl.vs_rev_adj.rho_2m_mean} → <strong>{sl.vs_rev_adj.rho_3m_median}</strong></td>
                  <td class="py-1 pl-2 text-right text-cyan-300"><strong>{sl.vs_east_z.rho_2m_mean}</strong> → {sl.vs_east_z.rho_3m_median}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      </div>
    {/if}
    {#if routingOof?.splits?.length}
      <div class="border-t border-slate-800 pt-4 space-y-2 text-[11px] font-mono">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-xs font-black uppercase tracking-wider text-indigo-300 font-sans">
            {isEn ? `5-Fold OOF Regime Routing Audit (n=${routingOof.n_arbitrated_total})` : `5-fold OOF аудит роутинга режимов (n=${routingOof.n_arbitrated_total})`}
          </span>
          <span class={`rounded px-2 py-0.5 border font-bold ${routingOof.decision === 'PROMOTE_HYBRID_ROUTING' ? 'border-emerald-500/50 bg-emerald-950/50 text-emerald-300' : 'border-amber-500/50 bg-amber-950/50 text-amber-200'}`}>
            {routingOof.decision}
          </span>
        </div>
        <p class="font-sans text-xs text-slate-400">{routingOof.rationale}</p>
        {#if routingOof.cross_target_hybrid_on_east_z}
          {@const ce = routingOof.cross_target_hybrid_on_east_z}
          <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-2 text-slate-200">
            {isEn ? 'Cross-target check' : 'Кросс-таргет проверка'} ({ce.policy}) → east_z (n={ce.n}): 2M <strong>{ce.rho_baseline}</strong> → Hybrid <strong class={ce.delta_rho < 0 ? 'text-rose-300' : 'text-emerald-300'}>{ce.rho_candidate}</strong> ({ce.delta_rho >= 0 ? '+' : ''}{ce.delta_rho} [{ce.ci95_low}, {ce.ci95_high}])
          </div>
        {/if}
      </div>
    {/if}
  </section>
