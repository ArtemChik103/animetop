<script>
  let { report = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '' : '/ru');
  let tab = $state('risk'); // 'risk' | 'sleeper'

  const rows = $derived(tab === 'sleeper' ? (report?.top_sleeper_rise || []) : (report?.top_decay_risk || []));
  const m = $derived(report?.oot_metrics || {});
  const p20 = $derived(report?.post_2020_mixed_sort_diagnostic || null);
</script>

{#if report && (report.total_eligible_titles || 0) > 0}
  <section id="rating-decay-model" class="rounded-2xl border border-amber-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <span class="inline-flex items-center rounded-full border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300">
          {isEn
            ? `Clean 2006–2019 (+2..4y horizon) • n=${report.total_eligible_titles} (${report.oot_test_size} OOT)`
            : `Чистая когорта 2006–2019 (+2..4г) • n=${report.total_eligible_titles} (${report.oot_test_size} тест)`}
        </span>
        <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
          {isEn ? '2-to-4 Year Rating Aging & Hype Decay' : 'Прогноз «старения» оценок через 2–4 года'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-3xl">
          {isEn
            ? `Ridge trained strictly on chronological pre-2016 launches (${report.train_size} titles), tested on 2016–2019 holdout: RMSE ${m.ridge_rmse} vs zero-drift ${m.zero_baseline_rmse} (const mean ${m.const_mean_rmse}), ρ=${m.ridge_spearman_rho} (year-centered ρ=${m.centered_spearman_rho}). Mean reversion drives nearly all gain (metadata-only ρ=${m.no_mean_rev_rho}).`
            : `Ridge обучен строго на хронологических стартах до 2016 года (${report.train_size} тайтлов) и проверен на 2016–2019: RMSE ${m.ridge_rmse} vs ноль-дрейф ${m.zero_baseline_rmse} (конст. среднее ${m.const_mean_rmse}), ρ=${m.ridge_spearman_rho} (с центрированием года ρ=${m.centered_spearman_rho}). Почти весь эффект даёт возврат к среднему (метаданные ρ=${m.no_mean_rev_rho}).`}
        </p>
      </div>
    </div>

    <div class="flex flex-wrap gap-2 text-xs font-mono">
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
        <span class="text-slate-400">RMSE gain vs 0:</span> <strong class="text-emerald-400">+{Number(m.rmse_gain_vs_zero || 0).toFixed(4)}</strong>
      </div>
      {#if m.centered_spearman_rho != null}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
          <span class="text-slate-400">{isEn ? 'Year-centered ρ:' : 'Центрир. год ρ:'}</span> <strong class="text-emerald-300">{Number(m.centered_spearman_rho).toFixed(3)}</strong>
        </div>
      {/if}
      {#if m.no_mean_rev_rho != null}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
          <span class="text-slate-400">{isEn ? 'Metadata-only ρ:' : 'Только метаданные ρ:'}</span> <strong class="text-cyan-300">{Number(m.no_mean_rev_rho).toFixed(3)}</strong>
        </div>
      {/if}
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5">
        <span class="text-slate-400">{isEn ? '2024–2026 scored:' : 'Оценено 2024–2026:'}</span> <strong class="text-white">{report.recent_forecasts_count}</strong>
      </div>
    </div>

    {#if p20 && p20.n > 0}
      <div class="rounded-xl border border-amber-700/40 bg-amber-950/20 px-3.5 py-2.5 text-[11px] text-amber-100">
        <strong>{isEn ? 'Why 2020s are excluded from fit:' : 'Почему 2020-е исключены из обучения:'}</strong>
        {isEn
          ? ` In the 2020+ slice (n=${p20.n}), raw drift looks positive (${Number(p20.mean_drift_raw) >= 0 ? '+' : ''}${Number(p20.mean_drift_raw).toFixed(2)}) because early reviews mix sort=suggested (contrarian ~5.2–6.0) with 2026 sort=newest (~7.3–8.5).`
          : ` В срезе 2020+ (n=${p20.n}) сырой дрейф выглядит положительным (${Number(p20.mean_drift_raw) >= 0 ? '+' : ''}${Number(p20.mean_drift_raw).toFixed(2)}), так как ранние отзывы содержат sort=suggested (~5.2–6.0), а 2026 год — sort=newest (~7.3–8.5).`}
      </div>
    {/if}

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
