<script>
  let {
    winterV2 = null,
    winterEval = null,
    lang = 'ru',
    basePrefix = '',
  } = $props();

  const isEn = $derived(lang === 'en');
  let sortBy = $state('v2'); // 'v2' | 't0' | 'diff'
  let riskFilter = $state('all'); // 'all' | 'sequel_proven' | 'pedigree_verified' | 'low_data'
  let query = $state('');

  const items = $derived(Array.isArray(winterV2?.items) ? winterV2.items : []);

  let filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    return items
      .filter((it) => {
        if (riskFilter !== 'all' && it.risk_v2 !== riskFilter) return false;
        if (q) {
          const hay = `${it.en || ''} ${it.studio || ''} ${it.prequel?.en || ''}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .sort((a, b) => {
        if (sortBy === 't0') return Number(b.t0_expectation ?? -1) - Number(a.t0_expectation ?? -1);
        if (sortBy === 'diff') return Math.abs(Number(b.delta_v2_minus_t0 ?? 0)) - Math.abs(Number(a.delta_v2_minus_t0 ?? 0));
        return Number(b.v2_expectation ?? -1) - Number(a.v2_expectation ?? -1);
      });
  });

  const biggestShifts = $derived(
    [...items]
      .filter((it) => it.delta_v2_minus_t0 != null)
      .sort((a, b) => Math.abs(Number(b.delta_v2_minus_t0 ?? 0)) - Math.abs(Number(a.delta_v2_minus_t0 ?? 0)))
      .slice(0, 6)
  );

  /** @param {string} r */
  function riskClass(r) {
    if (r === 'sequel_proven') return 'border-emerald-500/40 bg-emerald-950/50 text-emerald-300';
    if (r === 'pedigree_verified') return 'border-cyan-500/40 bg-cyan-950/50 text-cyan-300';
    if (r === 'sequel_watch') return 'border-amber-500/40 bg-amber-950/50 text-amber-300';
    return 'border-slate-700 bg-slate-900 text-slate-300';
  }
</script>

<div class="space-y-6">
  <!-- Freeze Integrity & Checkpoint Board -->
  <section class="grid grid-cols-1 lg:grid-cols-3 gap-4">
    <div class="rounded-2xl border border-indigo-500/40 bg-slate-900/90 p-5 space-y-2 lg:col-span-2">
      <div class="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
        {isEn ? 'Pre-Registered Experiment • Immutable t0' : 'Пререгистрированный эксперимент • Неизменяемый t0'}
      </div>
      <div class="flex flex-wrap items-center gap-3 font-mono text-xs text-slate-200">
        <span>{isEn ? 't0 Frozen:' : 't0 заморожен:'} <strong class="text-white">{winterEval?.frozen_at || winterV2?.t0_frozen_at || '2026-12-22'}</strong></span>
        <span>•</span>
        <span>t0 SHA-256: <code class="text-emerald-300">{String(winterEval?.sha256 || winterV2?.t0_sha256 || '').slice(0, 12)}…</code></span>
        {#if winterEval?.v2_sha256}
          <span>•</span>
          <span>v2_t0 SHA-256: <code class="text-cyan-300">{String(winterEval.v2_sha256).slice(0, 12)}…</code></span>
        {/if}
        <span>•</span>
        <span>μ₀: <strong class="text-amber-300">{Number(winterV2?.prior_mu0 ?? 7.96).toFixed(3)}</strong></span>
      </div>
      {#if winterEval?.head_to_head}
        {@const h = winterEval.head_to_head}
        <div class="mt-2 rounded-xl border border-emerald-500/35 bg-emerald-950/30 p-3 flex flex-wrap gap-4 font-mono text-[11px] text-slate-200">
          <span>t0: ρ=<strong>{h.t0.spearman_rho}</strong> • RMSE=<strong>{h.t0.rmse}</strong> • MAE=<strong>{h.t0.mae}</strong></span>
          <span>v2_t0: ρ=<strong class="text-emerald-300">{h.v2_t0.spearman_rho}</strong> • RMSE=<strong class="text-emerald-300">{h.v2_t0.rmse}</strong> • MAE=<strong class="text-emerald-300">{h.v2_t0.mae}</strong></span>
          <span class="text-amber-300">{isEn ? 'Leader:' : 'Лидер:'} <strong>{h.leader}</strong></span>
        </div>
      {/if}
      <p class="text-xs text-slate-400">
        {#if isEn}
          <code>winter_2027_predictions_t0.json</code> stays strictly untouched for honest evaluation. Model <strong>v2 (Empirical Bayes)</strong> runs in parallel with studio/creator shrinkage to suppress small-sample hype spikes.
        {:else}
          <code>winter_2027_predictions_t0.json</code> не редактируется — это честная фиксация до старта эфира. Параллельная модель <strong>v2 (Empirical Bayes)</strong> сжимает оценки малых студий и авторов к базовому среднему μ₀.
        {/if}
      </p>
    </div>

    <div class="rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-5 space-y-2.5">
      <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
        {isEn ? 'Evaluation Checkpoints' : 'Контрольные точки оценки'}
      </div>
      {#each winterEval?.checkpoints || [] as cp (cp.id)}
        <div class="flex items-center justify-between text-xs border-b border-slate-800/70 pb-1.5 last:border-b-0 last:pb-0">
          <span class="text-slate-200">{cp.label}</span>
          <span class="font-mono text-[10px] px-2 py-0.5 rounded border {cp.status === 'completed' ? 'border-emerald-500/40 bg-emerald-950/60 text-emerald-300' : 'border-slate-700 bg-slate-950 text-slate-400'}">
            {cp.status === 'completed' && cp.spearman != null ? `ρ=${cp.spearman}` : cp.status}
          </span>
        </div>
      {/each}
    </div>
  </section>

  <!-- Biggest t0 vs v2 Calibration Corrections -->
  <section class="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3">
    <h2 class="text-sm font-black text-amber-300 uppercase tracking-wider">
      {isEn ? 'Biggest Calibrations: v2 (EB) minus naive t0' : 'Главные поправки калибровки: v2 (EB) − наивный t0'}
    </h2>
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
      {#each biggestShifts as s (s.anilist_id)}
        {@const d = Number(s.delta_v2_minus_t0 ?? 0)}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 space-y-1">
          <div class="flex items-center justify-between font-mono text-[11px]">
            <span class="text-slate-400">t0 {Number(s.t0_expectation ?? 0).toFixed(2)} → v2 {Number(s.v2_expectation ?? 0).toFixed(2)}</span>
            <span class="{d >= 0 ? 'text-emerald-300' : 'text-rose-400'} font-bold">{d >= 0 ? '+' : ''}{d.toFixed(2)}</span>
          </div>
          <div class="text-xs font-bold text-white line-clamp-1">{s.en}</div>
          <div class="text-[10px] text-slate-400">{s.studio} ({s.studio_works || 0} {isEn ? 'works' : 'раб.'})</div>
        </div>
      {/each}
    </div>
  </section>

  <!-- Controls + Full Comparison Table -->
  <section class="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <input
        type="text"
        bind:value={query}
        placeholder={isEn ? 'Filter title, studio, or prequel...' : 'Фильтр по названию, студии или приквелу...'}
        class="w-full sm:w-72 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
      />
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <select bind:value={riskFilter} aria-label="Risk tier" class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200">
          <option value="all">{isEn ? 'All tiers' : 'Все уровни'}</option>
          <option value="sequel_proven">sequel_proven</option>
          <option value="pedigree_verified">pedigree_verified</option>
          <option value="sequel_watch">sequel_watch</option>
          <option value="low_data">low_data</option>
        </select>
        <div class="inline-flex rounded-xl border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
          <button type="button" onclick={() => (sortBy = 'v2')} class="px-2.5 py-1 rounded-lg cursor-pointer {sortBy === 'v2' ? 'bg-indigo-600 text-white font-bold' : 'text-slate-400'}">v2 (EB)</button>
          <button type="button" onclick={() => (sortBy = 't0')} class="px-2.5 py-1 rounded-lg cursor-pointer {sortBy === 't0' ? 'bg-indigo-600 text-white font-bold' : 'text-slate-400'}">t0</button>
          <button type="button" onclick={() => (sortBy = 'diff')} class="px-2.5 py-1 rounded-lg cursor-pointer {sortBy === 'diff' ? 'bg-indigo-600 text-white font-bold' : 'text-slate-400'}">|Δ|</button>
        </div>
      </div>
    </div>

    <div class="overflow-x-auto">
      <table class="w-full text-left border-collapse text-xs">
        <thead>
          <tr class="border-b border-slate-800 text-slate-400 text-[11px] uppercase">
            <th class="py-2 pr-2">#</th>
            <th class="py-2 pr-3">{isEn ? 'Title' : 'Тайтл'}</th>
            <th class="py-2 px-2">{isEn ? 'Studio' : 'Студия'}</th>
            <th class="py-2 px-2">{isEn ? 'Prequel' : 'Приквел'}</th>
            <th class="py-2 px-2 font-mono">t0</th>
            <th class="py-2 px-2 font-mono">v2 (EB)</th>
            <th class="py-2 px-2 font-mono">Δ</th>
            <th class="py-2 pl-2">{isEn ? 'Risk' : 'Риск'}</th>
          </tr>
        </thead>
        <tbody>
          {#each filtered as it, idx (it.anilist_id)}
            {@const d = it.delta_v2_minus_t0 != null ? Number(it.delta_v2_minus_t0) : null}
            <tr class="border-b border-slate-800/60 hover:bg-slate-800/35 transition">
              <td class="py-2.5 pr-2 font-mono text-slate-400">{idx + 1}</td>
              <td class="py-2.5 pr-3 font-semibold text-white">{it.en}</td>
              <td class="py-2.5 px-2 text-slate-300">
                {it.studio || 'Unknown'}
                {#if it.studio_works}
                  <span class="font-mono text-[10px] text-slate-400"> ({it.studio_works})</span>
                {/if}
              </td>
              <td class="py-2.5 px-2 text-slate-300">
                {#if it.prequel?.mal_id}
                  <a href={`${basePrefix}${isEn ? '/en' : ''}/anime/${it.prequel.mal_id}/`} class="text-cyan-300 hover:underline">
                    {it.prequel.en} ({Number(it.prequel.cqi_rank ?? 0).toFixed(2)})
                  </a>
                {:else}
                  <span class="text-slate-400">—</span>
                {/if}
              </td>
              <td class="py-2.5 px-2 font-mono text-slate-300">{it.t0_expectation != null ? Number(it.t0_expectation).toFixed(2) : '—'}</td>
              <td class="py-2.5 px-2 font-mono font-bold text-emerald-300">{it.v2_expectation != null ? Number(it.v2_expectation).toFixed(2) : '—'}</td>
              <td class="py-2.5 px-2 font-mono {d != null && d < 0 ? 'text-rose-400' : 'text-emerald-400'}">
                {d != null ? `${d >= 0 ? '+' : ''}${d.toFixed(2)}` : '—'}
              </td>
              <td class="py-2.5 pl-2">
                <span class="rounded-md border px-2 py-0.5 text-[10px] font-mono whitespace-nowrap {riskClass(it.risk_v2)}">{it.risk_v2}</span>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
</div>
