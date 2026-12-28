<script>
  let { conformal = null, disagreementRc = null, arbitration = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  const curve = $derived(Array.isArray(conformal?.reliability_curve) ? conformal.reliability_curve : []);
  let selectedNominal = $state(0.9);
  const selectedPoint = $derived(
    curve.find((/** @type {any} */ p) => Math.abs(Number(p.nominal) - selectedNominal) < 0.01) || curve[curve.length - 2] || null
  );
  const byConf = $derived(Array.isArray(conformal?.by_confidence) ? conformal.by_confidence : []);
  const byDecade = $derived(Array.isArray(conformal?.by_decade) ? conformal.by_decade : []);
  const ov = $derived(conformal?.overall || {});

  const animeDist = $derived(disagreementRc?.anime?.distribution || null);
  const animeByRev = $derived(Array.isArray(disagreementRc?.anime?.by_review_bucket) ? disagreementRc.anime.by_review_bucket : []);
  const animeAbl = $derived(disagreementRc?.anime?.validity_ablation || null);
  const animeOutliers = $derived(Array.isArray(disagreementRc?.anime?.top_outliers) ? disagreementRc.anime.top_outliers.slice(0, 6) : []);
  const readDist = $derived(disagreementRc?.reading?.distribution || null);

  // SVG reliability chart coordinate mapping (domain 0.45..1.0)
  const sx = (/** @type {number} */ v) => 42 + ((v - 0.45) / 0.55) * 238;
  const sy = (/** @type {number} */ v) => 176 - ((v - 0.45) / 0.55) * 146;
  const linePts = $derived(curve.map((/** @type {any} */ p) => `${sx(Number(p.nominal)).toFixed(1)},${sy(Number(p.empirical_oof)).toFixed(1)}`).join(' '));
</script>

{#if conformal || disagreementRc}
  <section id="conformal-audit" class="space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-xl font-black text-white tracking-tight">
          {isEn ? 'Conformal Calibration & Disagreement Root-Cause (v1.39)' : 'Калибровка Conformal CI и причины расхождений LLM (v1.39)'}
        </h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? '5-fold out-of-fold split-conformal coverage (West z vs East z) and predictors of |Qwen − Gemini| > 1.5 across both corpora.'
            : 'Честное 5-fold out-of-fold покрытие интервалов (Запад vs Восток) и разбор причин расхождения |Qwen − Gemini| > 1.5 на аниме и Reading.'}
        </p>
      </div>
      {#if ov.cov_95_oof != null}
        <span class="rounded-full border border-emerald-500/40 bg-emerald-950/50 px-3 py-1 text-[11px] font-mono font-bold text-emerald-300">
          OOF 90%={Number(ov.cov_90_oof * 100).toFixed(1)}% · 95%={Number(ov.cov_95_oof * 100).toFixed(1)}%
        </span>
      {/if}
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {#if conformal}
        <div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-black text-cyan-300">
              {isEn ? `Reliability Curve (n=${conformal.n_titles})` : `Кривая надёжности OOF (n=${conformal.n_titles})`}
            </h3>
            <span class="text-[10px] font-mono text-slate-400">
              param ci_95: {(Number(ov.cov_param_ci95_vs_cross_platform || 0) * 100).toFixed(1)}% (±{Number(ov.mean_param_ci95_halfwidth || 0).toFixed(3)})
            </span>
          </div>
          <svg viewBox="0 0 300 205" class="w-full max-w-md mx-auto block" role="img" aria-label={isEn ? 'Conformal reliability curve' : 'Кривая надёжности конформных интервалов'}>
            <line x1="42" y1="30" x2="42" y2="176" stroke="#334155" stroke-width="1" />
            <line x1="42" y1="176" x2="280" y2="176" stroke="#334155" stroke-width="1" />
            <!-- Ideal y = x diagonal -->
            <line x1={sx(0.5)} y1={sy(0.5)} x2={sx(0.95)} y2={sy(0.95)} stroke="#64748b" stroke-width="1.2" stroke-dasharray="4 4" />
            {#if linePts}
              <polyline points={linePts} fill="none" stroke="#22d3ee" stroke-width="2.5" />
            {/if}
            {#each curve as pt}
              <circle cx={sx(Number(pt.nominal))} cy={sy(Number(pt.empirical_oof))} r="4" fill="#34d399" stroke="#0f172a" stroke-width="1.5">
                <title>{`Nominal ${(pt.nominal * 100).toFixed(0)}% → OOF ${(pt.empirical_oof * 100).toFixed(1)}% (±${Number(pt.mean_halfwidth).toFixed(3)})`}</title>
              </circle>
            {/each}
            {#each [0.5, 0.7, 0.9] as tick}
              <text x={sx(tick)} y="191" fill="#94a3b8" font-size="9" font-family="monospace" text-anchor="middle">{(tick * 100).toFixed(0)}%</text>
              <text x="36" y={sy(tick) + 3} fill="#94a3b8" font-size="9" font-family="monospace" text-anchor="end">{(tick * 100).toFixed(0)}%</text>
            {/each}
            <text x="161" y="203" fill="#64748b" font-size="8.5" font-family="monospace" text-anchor="middle">{isEn ? 'Nominal target coverage' : 'Номинальное покрытие'}</text>
          </svg>
          {#if curve.length}
            <div class="rounded-xl border border-cyan-500/30 bg-cyan-950/20 p-2.5 space-y-2 text-[11px] font-mono">
              <div class="flex flex-wrap gap-1">
                {#each curve as pt}
                  <button
                    type="button"
                    onclick={() => { selectedNominal = Number(pt.nominal); }}
                    class={`rounded-md border px-2 py-0.5 cursor-pointer transition ${Math.abs(Number(pt.nominal) - selectedNominal) < 0.01 ? 'border-cyan-400 bg-cyan-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}`}
                  >
                    {(Number(pt.nominal) * 100).toFixed(0)}%
                  </button>
                {/each}
              </div>
              {#if selectedPoint}
                <div class="text-slate-200 flex flex-wrap gap-x-3 gap-y-0.5">
                  <span>{isEn ? 'Target:' : 'Цель:'} <strong>{(Number(selectedPoint.nominal) * 100).toFixed(0)}%</strong></span>
                  <span>OOF: <strong class="text-emerald-300">{(Number(selectedPoint.empirical_oof) * 100).toFixed(1)}%</strong></span>
                  <span>gap: <strong class="text-cyan-300">{Number(selectedPoint.gap) >= 0 ? '+' : ''}{(Number(selectedPoint.gap) * 100).toFixed(1)}%</strong></span>
                  <span>±hw: <strong>{Number(selectedPoint.mean_halfwidth).toFixed(3)}</strong></span>
                </div>
              {/if}
            </div>
          {/if}
          <p class="text-[11px] text-slate-400 leading-relaxed">
            {isEn
              ? `Split-conformal OOF bands achieve exact nominal coverage (±${Number(ov.mean_conf90_halfwidth || 0).toFixed(3)} at 90%, ±${Number(ov.mean_conf95_halfwidth || 0).toFixed(3)} at 95%), whereas parametric ci_95 captures only vote-sampling noise.`
              : `OOF split-conformal интервалы точно держат номинальное покрытие (±${Number(ov.mean_conf90_halfwidth || 0).toFixed(3)} на 90%, ±${Number(ov.mean_conf95_halfwidth || 0).toFixed(3)} на 95%), тогда как параметрический ci_95 отражает лишь дисперсию выборки голосов.`}
            {#if conformal?.mondrian_by_confidence?.tiers?.low}
              {@const t = conformal.mondrian_by_confidence.tiers}
              <span class="block mt-1 font-mono text-[10px] text-cyan-300">
                EB Mondrian 90%: high ±{Number(t.high?.q90_halfwidth || 0).toFixed(3)} · med ±{Number(t.medium?.q90_halfwidth || 0).toFixed(3)} · low ±{Number(t.low?.q90_halfwidth || 0).toFixed(3)} (raw ±{Number(t.low?.q90_halfwidth_raw || 0).toFixed(3)}, k={conformal.mondrian_by_confidence.eb_smoothing_k || 200})
              </span>
            {/if}
          </p>
          <div class="overflow-x-auto">
            <table class="w-full text-[11px] font-mono">
              <thead>
                <tr class="text-slate-400 border-b border-slate-800 text-left">
                  <th class="py-1.5 pr-2">{isEn ? 'Tier / Era' : 'Срез'}</th>
                  <th class="py-1.5 px-2 text-right">n</th>
                  <th class="py-1.5 px-2 text-right">90%</th>
                  <th class="py-1.5 px-2 text-right">95%</th>
                  <th class="py-1.5 pl-2 text-right">|E|</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-800/50">
                {#each [...byConf, ...byDecade] as r}
                  <tr>
                    <td class="py-1 pr-2 text-slate-200">{r.bucket}</td>
                    <td class="py-1 px-2 text-right text-slate-400">{r.n}</td>
                    <td class="py-1 px-2 text-right text-emerald-300">{(r.cov_90_oof * 100).toFixed(1)}%</td>
                    <td class="py-1 px-2 text-right text-cyan-300">{(r.cov_95_oof * 100).toFixed(1)}%</td>
                    <td class="py-1 pl-2 text-right text-slate-300">{Number(r.mean_abs_err).toFixed(3)}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        </div>
      {/if}

      {#if disagreementRc}
        <div id="disagreement-root-cause" class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 space-y-4">
          <h3 class="text-sm font-black text-amber-300">
            {isEn ? 'LLM Disagreement Root-Cause (Qwen ↔ Gemini)' : 'Причины расхождений LLM (Qwen ↔ Gemini)'}
          </h3>
          <div class="grid grid-cols-2 gap-2.5 text-xs font-mono">
            {#if animeDist}
              <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
                <div class="text-[10px] text-slate-400">Anime (n={animeDist.n})</div>
                <div class="text-lg font-black text-white">{Number(animeDist.mean).toFixed(3)} <span class="text-[11px] font-normal text-slate-400">MAE</span></div>
                <div class="text-[10px] text-rose-300">&gt;1.5: {animeDist.gt_1_5} ({animeDist.pct_gt_1_5}%)</div>
              </div>
            {/if}
            {#if readDist}
              <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
                <div class="text-[10px] text-slate-400">Reading (n={readDist.n})</div>
                <div class="text-lg font-black text-emerald-300">{Number(readDist.mean).toFixed(3)} <span class="text-[11px] font-normal text-slate-400">MAE</span></div>
                <div class="text-[10px] text-slate-300">&gt;1.5: {readDist.gt_1_5} ({readDist.pct_gt_1_5}%)</div>
              </div>
            {/if}
          </div>

          {#if animeAbl}
            <div class="rounded-xl border border-indigo-500/30 bg-indigo-950/20 p-3 text-[11px] font-mono space-y-1">
              <div class="text-indigo-300 font-bold">{isEn ? 'Validity ablation vs rev_adj:' : 'Проверка валидности vs rev_adj:'}</div>
              <div class="flex flex-wrap gap-3 text-slate-200">
                <span>all (n={animeAbl.all?.n}): <strong>ρ={animeAbl.all?.rho_absa_vs_rev_adj}</strong></span>
                <span>≤1.5 (n={animeAbl.mae_lte_1_5?.n}): <strong>ρ={animeAbl.mae_lte_1_5?.rho_absa_vs_rev_adj}</strong></span>
                <span>≤1.0 (n={animeAbl.mae_lte_1_0?.n}): <strong>ρ={animeAbl.mae_lte_1_0?.rho_absa_vs_rev_adj}</strong></span>
              </div>
              <div class="text-[10px] text-slate-400">
                ρ(MAE, log reviews) = {disagreementRc?.anime?.rho_mae_vs_log_reviews ?? '—'} · ρ(MAE, |rev_adj|) = {disagreementRc?.anime?.rho_mae_vs_abs_rev_adj ?? '—'}
              </div>
            </div>
          {/if}

          {#if animeByRev.length}
            <div class="overflow-x-auto">
              <table class="w-full text-[11px] font-mono">
                <thead>
                  <tr class="text-slate-400 border-b border-slate-800 text-left">
                    <th class="py-1 pr-2">{isEn ? 'Reviews' : 'Отзывы'}</th>
                    <th class="py-1 px-2 text-right">n</th>
                    <th class="py-1 px-2 text-right">MAE</th>
                    <th class="py-1 pl-2 text-right">&gt;1.5</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-800/50">
                  {#each animeByRev as b}
                    <tr>
                      <td class="py-1 pr-2 text-slate-200">{b.bucket}</td>
                      <td class="py-1 px-2 text-right text-slate-400">{b.n}</td>
                      <td class="py-1 px-2 text-right text-amber-300">{Number(b.mean_mae).toFixed(3)}</td>
                      <td class="py-1 pl-2 text-right text-rose-300">{b.pct_gt_1_5}%</td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
          {/if}

          {#if animeOutliers.length}
            <div class="space-y-1">
              <div class="text-[10px] uppercase font-bold tracking-wider text-slate-400">
                {isEn ? 'Top disagreement outliers' : 'Главные выбросы расхождений'}
              </div>
              <div class="flex flex-wrap gap-1.5">
                {#each animeOutliers as o}
                  <span class="rounded-lg border border-rose-500/30 bg-rose-950/30 px-2 py-0.5 text-[10px] font-mono text-rose-200">
                    {o.en}: ±{Number(o.mae).toFixed(2)}
                  </span>
                {/each}
              </div>
            </div>
          {/if}

          {#if arbitration?.validity_vs_rev_adj}
            {@const vr = arbitration.validity_vs_rev_adj}
            {@const ve = arbitration.validity_vs_east_z}
            {@const tb = arbitration.tie_break_vote || {}}
            <div class="rounded-xl border border-rose-500/35 bg-rose-950/20 p-3 text-[11px] font-mono space-y-1">
              <div class="text-rose-200 font-bold">
                {isEn ? `3-Model Blind Arbitration (n=${arbitration.anime_arbitrated}/${arbitration.anime_disputed_total})` : `Слепой арбитраж 3M (n=${arbitration.anime_arbitrated}/${arbitration.anime_disputed_total})`}
              </div>
              <div class="text-slate-200 flex flex-wrap gap-x-3 gap-y-0.5">
                <span>votes: <strong class="text-emerald-300">Gemini {tb.closer_to_gemini}</strong> vs <strong>Qwen {tb.closer_to_qwen}</strong></span>
                <span>vs rev_adj: Q {vr.rho_qwen} · G {vr.rho_gemini} · Arb {vr.rho_arbiter}</span>
              </div>
              {#if ve}
                <div class="text-[10px] text-slate-400">
                  vs east_z (n={ve.n}): 2M mean <strong class="text-emerald-300">{ve.rho_2m_mean}</strong> · 3M med {ve.rho_3m_median} · Arb {ve.rho_arbiter}
                </div>
              {/if}
            </div>
          {/if}
        </div>
      {/if}
    </div>
  </section>
{/if}
