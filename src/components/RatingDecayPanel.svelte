<script>
  let { report = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');
  let tab = $state('risk'); // 'risk' | 'sleeper'

  const rows = $derived(tab === 'sleeper' ? (report?.top_sleeper_rise || []) : (report?.top_decay_risk || []));
  const m = $derived(report?.oot_metrics || {});
</script>

{#if report && (report.total_eligible_titles || 0) > 0}
  <section id="rating-decay-model" class="rounded-2xl border border-amber-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <span class="inline-flex items-center rounded-full border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300">
          {isEn ? `OOT Forecast • n=${report.total_eligible_titles} (${report.oot_test_size} holdout)` : `OOT-прогноз • n=${report.total_eligible_titles} (${report.oot_test_size} тест)`}
        </span>
        <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
          {isEn ? '2-Year Rating Aging & Hype Decay' : 'Прогноз «старения» оценок через 2 года'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-3xl">
          {isEn
            ? `Ridge model trained strictly on pre-2020 launch trajectories (${report.train_size} titles), tested on 2020+ holdout: RMSE ${m.ridge_rmse} vs zero-drift ${m.zero_baseline_rmse} (const mean ${m.const_mean_rmse}), Spearman ρ=${m.ridge_spearman_rho}.`
            : `Модель Ridge обучена строго на стартах до 2020 года (${report.train_size} тайтлов) и проверена на отложенной выборке 2020+: RMSE ${m.ridge_rmse} vs ноль-дрейф ${m.zero_baseline_rmse} (конст. среднее ${m.const_mean_rmse}), ρ=${m.ridge_spearman_rho}.`}
        </p>
      </div>
    </div>

    <div class="flex flex-wrap gap-2 text-xs font-mono">
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
        <span class="text-slate-400">RMSE gain vs 0:</span> <strong class="text-emerald-400">+{Number(m.rmse_gain_vs_zero || 0).toFixed(4)}</strong>
      </div>
      {#if m.no_mean_rev_rmse != null}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
          <span class="text-slate-400">{isEn ? 'Metadata-only ρ:' : 'Только метаданные ρ:'}</span> <strong class="text-cyan-300">{Number(m.no_mean_rev_rho || 0).toFixed(3)}</strong>
        </div>
      {/if}
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
        <span class="text-slate-400">{isEn ? '2024–2026 scored:' : 'Оценено 2024–2026:'}</span> <strong class="text-white">{report.recent_forecasts_count}</strong>
      </div>
    </div>

    <div class="flex gap-1.5 text-xs">
      <button type="button" onclick={() => (tab = 'risk')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'risk' ? 'border-rose-400 bg-rose-950/50 text-rose-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Highest Decay Risk ↓' : 'Риск просадки ↓'}</button>
      <button type="button" onclick={() => (tab = 'sleeper')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'sleeper' ? 'border-emerald-400 bg-emerald-950/50 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Likely Sleeper Rise ↑' : 'Ожидаемый рост ↑'}</button>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
      {#each rows as r (r.mal_id)}
        <a href={`${basePrefix}${lp}/anime/${r.mal_id}/`} class="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/80 hover:border-amber-500/40 px-3 py-2 transition">
          <div class="min-w-0">
            <div class="font-semibold text-white truncate">{isEn ? r.en : (r.ru || r.en)}</div>
            <div class="text-[10px] text-slate-400 font-mono">{r.year} • MAL {Number(r.current_mal).toFixed(2)} • CQI {Number(r.cqi_rank).toFixed(2)}</div>
          </div>
          <span class="font-mono font-bold shrink-0 {r.predicted_2y_drift >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
            {r.predicted_2y_drift >= 0 ? '+' : ''}{Number(r.predicted_2y_drift).toFixed(2)}
          </span>
        </a>
      {/each}
    </div>
  </section>
{/if}
