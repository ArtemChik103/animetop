<script>
  import LabInteractiveSliders from './LabInteractiveSliders.svelte';

  let {
    shrinkage = null,
    reactionWeights = null,
    absaDisagree = null,
    absaAffine = null,
    absaSweep = null,
    agreementRows = [],
    healthMatrix = null,
    winterV2 = null,
    winterEval = null,
    kSweep = [],
    lang = 'ru',
    basePrefix = '',
  } = $props();

  let activeTab = $state('shrinkage'); // 'shrinkage' | 'absa' | 'health' | 'forecast'
  let agreeFilter = $state('all'); // 'all' | 'high' | 'mid' | 'high_dis'

  const filteredAgree = $derived.by(() => {
    const arr = Array.isArray(agreementRows) ? agreementRows : [];
    return arr
      .filter((r) => {
        const d = Number(r.d ?? 0);
        if (agreeFilter === 'high') return d < 0.5;
        if (agreeFilter === 'mid') return d >= 0.5 && d <= 0.85;
        if (agreeFilter === 'high_dis') return d > 0.85;
        return true;
      })
      .slice(0, 12);
  });

  /** @param {number} pct */
  function heatClass(pct) {
    if (pct >= 85) return 'bg-emerald-500/25 text-emerald-200';
    if (pct >= 65) return 'bg-cyan-500/20 text-cyan-200';
    if (pct >= 40) return 'bg-amber-500/20 text-amber-200';
    return 'bg-rose-500/25 text-rose-200';
  }
</script>

<section class="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <h2 class="text-base sm:text-lg font-black text-white">
      {lang === 'en' ? 'Research Audits & Health Matrix' : 'Научные аудиты и матрица здоровья данных'}
    </h2>
    <div class="flex flex-wrap gap-1.5 text-xs">
      {#each [
        { id: 'shrinkage', ru: 'EB-сжатие отзывов', en: 'EB Shrinkage' },
        { id: 'absa', ru: 'Сравнение Qwen / Gemini', en: 'ABSA 2-Model Audit' },
        { id: 'health', ru: 'Матрица покрытия', en: 'Coverage Matrix' },
        { id: 'forecast', ru: 'Зима 2027 (t0 vs v2)', en: 'Winter 2027 t0/v2' },
      ] as tab (tab.id)}
        <button
          type="button"
          onclick={() => (activeTab = tab.id)}
          class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer transition {activeTab === tab.id ? 'border-indigo-400 bg-indigo-600/35 text-white' : 'border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-500'}"
        >
          {lang === 'en' ? tab.en : tab.ru}
        </button>
      {/each}
    </div>
  </div>

  {#if activeTab === 'shrinkage' && shrinkage}
    <div class="space-y-3 text-xs">
      <p class="text-slate-300">{shrinkage.verdict}</p>
      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse font-mono text-[11px]">
          <thead>
            <tr class="border-b border-slate-800 text-slate-400 font-sans">
              <th class="py-2 pr-3">{lang === 'en' ? 'Method' : 'Метод'}</th>
              <th class="py-2 px-2">OOF ρ</th>
              <th class="py-2 px-2">Δ vs West</th>
              <th class="py-2 px-2">Δ vs Flat</th>
              <th class="py-2 px-2">95% CI vs Flat</th>
              <th class="py-2 px-2">P(&gt;0)</th>
            </tr>
          </thead>
          <tbody>
            {#each shrinkage.methods || [] as m (m.id)}
              <tr class="border-b border-slate-800/60 {m.id === shrinkage.best_east_blind_id ? 'bg-emerald-950/20' : ''}">
                <td class="py-2 pr-3 font-sans text-slate-200">{m.label}</td>
                <td class="py-2 px-2 text-cyan-300">{m.vs_west_avg.rho_cand.toFixed(4)}</td>
                <td class="py-2 px-2 {m.vs_west_avg.delta_rho >= 0 ? 'text-emerald-300' : 'text-rose-400'}">{m.vs_west_avg.delta_rho >= 0 ? '+' : ''}{m.vs_west_avg.delta_rho.toFixed(4)}</td>
                <td class="py-2 px-2 {m.vs_flat_rev.delta_rho >= 0 ? 'text-emerald-300' : 'text-rose-400'}">{m.vs_flat_rev.delta_rho >= 0 ? '+' : ''}{m.vs_flat_rev.delta_rho.toFixed(4)}</td>
                <td class="py-2 px-2 text-slate-400">[{m.vs_flat_rev.ci95_low.toFixed(4)}, {m.vs_flat_rev.ci95_high.toFixed(4)}]</td>
                <td class="py-2 px-2 {m.vs_flat_rev.sig95 ? 'text-emerald-400 font-bold' : 'text-slate-400'}">{m.vs_flat_rev.p_gt_zero.toFixed(3)}{m.vs_flat_rev.sig95 ? ' ★' : ''}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      {#if (shrinkage.methods || []).length >= 2}
        {@const ms = shrinkage.methods}
        {@const sx = (v) => 170 + ((Math.max(-0.004, Math.min(0.008, v)) + 0.004) / 0.012) * 320}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3 overflow-x-auto">
          <div class="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2">
            {lang === 'en' ? 'Δρ vs Flat rev_adj (95% bootstrap CI)' : 'Δρ к плоскому rev_adj (95% bootstrap CI)'}
          </div>
          <svg viewBox="0 0 530 {ms.length * 24 + 24}" class="w-full max-w-[600px] h-auto" role="img" aria-label="Empirical Bayes shrinkage 95% bootstrap CI chart">
            <line x1={sx(0)} x2={sx(0)} y1="4" y2={ms.length * 24 + 6} stroke="#64748b" stroke-dasharray="3 3" stroke-width="1" />
            {#each ms as m, idx (m.id)}
              {@const y = idx * 24 + 16}
              {@const lo = Number(m.vs_flat_rev?.ci95_low ?? 0)}
              {@const hi = Number(m.vs_flat_rev?.ci95_high ?? 0)}
              {@const pt = Number(m.vs_flat_rev?.delta_rho ?? 0)}
              <text x="164" y={y + 3} text-anchor="end" fill="#cbd5e1" font-size="9" font-family="monospace">{m.id}</text>
              <line x1={sx(lo)} x2={sx(hi)} y1={y} y2={y} stroke={m.vs_flat_rev?.sig95 ? '#34d399' : '#64748b'} stroke-width="2" />
              <circle cx={sx(pt)} cy={y} r="3.5" fill={m.id === shrinkage.best_east_blind_id ? '#22d3ee' : (m.vs_flat_rev?.sig95 ? '#34d399' : '#cbd5e1')} />
              <text x="524" y={y + 3} text-anchor="end" fill={pt >= 0 ? '#6ee7b7' : '#fda4af'} font-size="9" font-family="monospace">{pt >= 0 ? '+' : ''}{pt.toFixed(4)}</text>
            {/each}
          </svg>
        </div>
      {/if}
      {#if shrinkage.temporal_split_2022_to_2023plus}
        {@const ts = shrinkage.temporal_split_2022_to_2023plus}
        <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-3 font-mono text-[11px] text-slate-300">
          {lang === 'en' ? 'Temporal split (train ≤2022 → test ≥2023)' : 'Временной сплит (обучение ≤2022 → тест ≥2023)'}:
          n={ts.test_n}, m₀={ts.train_selected_m0}, vs Flat Δρ={ts.vs_flat_rev.delta_rho >= 0 ? '+' : ''}{ts.vs_flat_rev.delta_rho.toFixed(4)} (P={ts.vs_flat_rev.p_gt_zero.toFixed(3)})
          • {lang === 'en' ? 'Top-100 niche <400K' : 'Ниша <400K в Топ-100'}: flat={shrinkage.niche_preservation_top100.flat_niche_under_400k}, EB={shrinkage.niche_preservation_top100.shrunk_niche_under_400k}
        </div>
      {/if}
      <LabInteractiveSliders {absaSweep} {shrinkage} {kSweep} {lang} />
      {#if reactionWeights?.schemes?.length}
        <div class="rounded-xl border border-amber-800/40 bg-slate-950/75 p-3.5 space-y-2">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-[10px] font-bold uppercase tracking-wider text-amber-300">
              {lang === 'en'
                ? `MAL 7-Bucket Reaction Weights (n=${reactionWeights.n_titles_evaluated}, ${reactionWeights.meme_dominated_reviews} meme filtered)`
                : `Веса 7-корзиночных реакций MAL (n=${reactionWeights.n_titles_evaluated}, отфильтровано ${reactionWeights.meme_dominated_reviews} мемных)`}
            </span>
            <span class="font-mono text-[10px] text-emerald-300">winner: {reactionWeights.winner_by_east_z}</span>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-left border-collapse font-mono text-[11px]">
              <thead>
                <tr class="border-b border-slate-800 text-slate-400 font-sans">
                  <th class="py-1 pr-3">{lang === 'en' ? 'Scheme' : 'Схема'}</th>
                  <th class="py-1 px-2">ρ vs East_z</th>
                  <th class="py-1 px-2">ρ vs MAL</th>
                  <th class="py-1 px-2">MAE vs MAL</th>
                </tr>
              </thead>
              <tbody>
                {#each reactionWeights.schemes as rs (rs.scheme)}
                  <tr class="border-b border-slate-800/50 {rs.scheme === reactionWeights.winner_by_east_z ? 'bg-emerald-950/25' : ''}">
                    <td class="py-1 pr-3 text-slate-200">{rs.scheme}{rs.scheme === reactionWeights.winner_by_east_z ? ' ★' : ''}</td>
                    <td class="py-1 px-2 {rs.scheme === reactionWeights.winner_by_east_z ? 'text-emerald-300 font-bold' : 'text-cyan-300'}">{Number(rs.rho_vs_east_z).toFixed(4)}</td>
                    <td class="py-1 px-2 text-slate-300">{Number(rs.rho_vs_mal).toFixed(4)}</td>
                    <td class="py-1 px-2 text-slate-400">{Number(rs.mae_vs_mal).toFixed(4)}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        </div>
      {/if}
    </div>
  {:else if activeTab === 'absa' && absaDisagree}
    <div class="space-y-4 text-xs">
      <div class="flex flex-wrap gap-3 font-mono text-[11px] text-slate-300">
        <span>{lang === 'en' ? 'Pairs' : 'Пар'}: <strong class="text-white">{absaDisagree.n_pairs}</strong></span>
        <span>ρ: <strong class="text-emerald-300">{absaDisagree.overall_spearman}</strong></span>
        <span>{lang === 'en' ? 'Raw MAE' : 'Сырой MAE'}: <strong class="text-slate-200">{absaDisagree.overall_raw_mae}</strong></span>
        <span>{lang === 'en' ? 'Aligned MAE' : 'Выровн. MAE'}: <strong class="text-cyan-300">{absaDisagree.overall_aligned_mae}</strong></span>
        <span>{lang === 'en' ? 'Bias' : 'Смещение'} (Gem−Qwen): <strong class="text-amber-300">{absaDisagree.overall_bias_gemini_minus_qwen >= 0 ? '+' : ''}{absaDisagree.overall_bias_gemini_minus_qwen}</strong></span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse font-mono text-[11px]">
          <thead>
            <tr class="border-b border-slate-800 text-slate-400 font-sans">
              <th class="py-1.5 pr-3">{lang === 'en' ? 'Axis' : 'Ось'}</th><th class="py-1.5 px-2">n</th><th class="py-1.5 px-2">ρ</th><th class="py-1.5 px-2">{lang === 'en' ? 'Bias' : 'Сдвиг'}</th><th class="py-1.5 px-2">Raw MAE</th><th class="py-1.5 px-2">CV Shift</th><th class="py-1.5 px-2">CV Affine</th>
            </tr>
          </thead>
          <tbody>
            {#each absaDisagree.per_axis || [] as ax (ax.axis)}
              <tr class="border-b border-slate-800/60">
                <td class="py-1.5 pr-3 font-sans uppercase text-slate-200">{ax.axis}</td>
                <td class="py-1.5 px-2 text-slate-400">{ax.n}</td>
                <td class="py-1.5 px-2 text-emerald-300">{ax.spearman}</td>
                <td class="py-1.5 px-2 text-amber-300">{ax.bias_gem_minus_qwen >= 0 ? '+' : ''}{ax.bias_gem_minus_qwen}</td>
                <td class="py-1.5 px-2">{ax.raw_mae}</td>
                <td class="py-1.5 px-2 text-cyan-300">{ax.cv_mean_shift_mae}</td>
                <td class="py-1.5 px-2 text-indigo-300">{ax.cv_affine_mae}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
          <div class="text-[10px] font-bold uppercase text-slate-400">{lang === 'en' ? 'Highest Disagreement Genres' : 'Жанры с макс. расхождением'}</div>
          {#each (absaDisagree.by_genre || []).slice(0, 6) as g (g.label)}
            <div class="flex justify-between font-mono text-[11px]"><span class="font-sans text-slate-200">{g.label} (n={g.n})</span><span class="text-amber-300">MAE {g.aligned_mae} • ρ={g.spearman}</span></div>
          {/each}
        </div>
        <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
          <div class="text-[10px] font-bold uppercase text-slate-400">{lang === 'en' ? 'Agreement by Release Era' : 'Согласие моделей по эпохам'}</div>
          {#each absaDisagree.by_era || [] as er (er.label)}
            <div class="flex justify-between font-mono text-[11px]"><span class="text-slate-200">{er.label} (n={er.n})</span><span class="text-cyan-300">MAE {er.aligned_mae} • ρ={er.spearman}</span></div>
          {/each}
        </div>
      </div>

      {#if absaAffine || absaSweep}
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-3 pt-1">
          {#if absaAffine}
            <div class="rounded-xl border border-emerald-800/40 bg-emerald-950/20 p-3.5 space-y-2 text-[11px]">
              <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
                {lang === 'en' ? `Criterion Validity: Mean-Shift vs Affine (n=${absaAffine.n_paired})` : `Критериальная валидность: Mean-Shift vs Affine (n=${absaAffine.n_paired})`}
              </div>
              <div class="grid grid-cols-2 gap-2 font-mono">
                <div class="rounded-lg bg-slate-950/70 border border-slate-800 p-2">Qwen only: <strong class="text-slate-200">{absaAffine.spearman_vs_rev_adj?.qwen_only}</strong></div>
                <div class="rounded-lg bg-slate-950/70 border border-slate-800 p-2">Raw 50/50: <strong class="text-emerald-300">{absaAffine.spearman_vs_rev_adj?.raw_mean}</strong></div>
                <div class="rounded-lg bg-slate-950/70 border border-emerald-700/50 p-2">Mean-Shift: <strong class="text-emerald-300">{absaAffine.spearman_vs_rev_adj?.mean_shift_ensemble}</strong></div>
                <div class="rounded-lg bg-slate-950/70 border border-rose-800/40 p-2">OOF Affine: <strong class="text-rose-300">{absaAffine.spearman_vs_rev_adj?.oof_affine_ensemble}</strong></div>
              </div>
              <p class="text-[10px] text-slate-300 leading-relaxed">
                {lang === 'en'
                  ? 'Affine OLS reduces MAE against Qwen only by compressing Gemini’s wider real spread, which lowers correlation with review sentiment (rev_adj). Variance-preserving mean-shift stays active.'
                  : 'Аффинное сжатие снижает MAE только за счёт обрезания реальной дисперсии Gemini, ухудшая корреляцию с рецензиями (rev_adj). Активен mean-shift с сохранением дисперсии.'}
              </p>
            </div>
          {/if}
          {#if absaSweep?.sweep?.length}
            <div class="rounded-xl border border-indigo-800/40 bg-slate-950/75 p-3.5 space-y-2 text-[11px]">
              <div class="flex justify-between gap-2">
                <span class="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
                  {lang === 'en' ? 'Pareto Weight Sweep (w·Gemini + (1−w)·Qwen)' : 'Pareto-веса (w·Gemini + (1−w)·Qwen)'}
                </span>
                <span class="font-mono text-[10px] text-amber-300">best w={absaSweep.best_balanced?.w_gemini}</span>
              </div>
              <svg viewBox="0 0 360 110" class="w-full h-auto" role="group" aria-label="ABSA weight sweep Pareto curves">
                <polyline fill="none" stroke="#34d399" stroke-width="2" points={absaSweep.sweep.map((pt, idx) => `${26 + idx * 31},${94 - ((pt.rho_rev_adj - 0.15) / 0.50) * 80}`).join(' ')} />
                <polyline fill="none" stroke="#38bdf8" stroke-width="2" points={absaSweep.sweep.map((pt, idx) => `${26 + idx * 31},${94 - ((pt.rho_z_east - 0.15) / 0.50) * 80}`).join(' ')} />
                <polyline fill="none" stroke="#fbbf24" stroke-dasharray="3 2" stroke-width="1.8" points={absaSweep.sweep.map((pt, idx) => `${26 + idx * 31},${94 - ((pt.balanced_mean_rho - 0.15) / 0.50) * 80}`).join(' ')} />
                <text x="26" y="106" fill="#94a3b8" font-size="8" font-family="monospace">0.0 (Qwen)</text>
                <text x="180" y="106" text-anchor="middle" fill="#94a3b8" font-size="8" font-family="monospace">0.5</text>
                <text x="336" y="106" text-anchor="end" fill="#94a3b8" font-size="8" font-family="monospace">1.0 (Gemini)</text>
              </svg>
              <div class="flex flex-wrap gap-3 font-mono text-[10px] text-slate-300">
                <span class="text-emerald-300">● rev_adj</span>
                <span class="text-sky-300">● z_east</span>
                <span class="text-amber-300">┄ balanced</span>
                <span>MAL leak: 0→1 ({absaSweep.sweep[0].rho_mal_leakage}→{absaSweep.sweep[absaSweep.sweep.length - 1].rho_mal_leakage})</span>
                {#if absaSweep.recommendation}
                  <span class="rounded bg-indigo-950/70 border border-indigo-700/50 px-1.5 py-0.5 text-indigo-200">{absaSweep.recommendation}</span>
                {/if}
                {#if absaSweep.mal_leakage_delta_vs_w50 != null}
                  <span class="text-rose-300">ΔMAL leak={absaSweep.mal_leakage_delta_vs_w50 >= 0 ? '+' : ''}{absaSweep.mal_leakage_delta_vs_w50}</span>
                {/if}
              </div>
            </div>
          {/if}
        </div>
      {/if}
      {#if agreementRows.length > 0}
        <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3.5 space-y-2.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-[10px] font-bold uppercase tracking-wider text-cyan-300">
              {lang === 'en' ? 'Filter Titles by |Qwen − Gemini| MAE' : 'Фильтр тайтлов по согласию |Qwen − Gemini|'}
            </span>
            <div class="flex flex-wrap gap-1 text-[10px] font-mono">
              {#each [
                ['all', lang === 'en' ? 'All' : 'Все'],
                ['high', '<0.50'],
                ['mid', '0.50–0.85'],
                ['high_dis', '>0.85'],
              ] as [fid, flbl]}
                <button
                  type="button"
                  onclick={() => (agreeFilter = fid)}
                  class="rounded-lg border px-2 py-0.5 cursor-pointer transition {agreeFilter === fid ? 'border-cyan-400 bg-cyan-500/20 text-cyan-100 font-bold' : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'}"
                >{flbl}</button>
              {/each}
            </div>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-[11px]">
            {#each filteredAgree as ar (ar.id)}
              <a
                href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${ar.id}/`}
                class="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/70 hover:border-cyan-500/50 px-2.5 py-1.5 transition"
              >
                <span class="truncate text-slate-200">{ar.en}</span>
                <span class="shrink-0 font-mono text-[10px] {Number(ar.d) < 0.5 ? 'text-emerald-300' : Number(ar.d) <= 0.85 ? 'text-cyan-300' : 'text-amber-300'}">{Number(ar.d).toFixed(2)}</span>
              </a>
            {/each}
          </div>
        </div>
      {/if}
    </div>
  {:else if activeTab === 'health' && healthMatrix}
    <div class="overflow-x-auto">
      <table class="w-full text-left border-collapse font-mono text-[11px]">
        <thead>
          <tr class="border-b border-slate-800 text-slate-400 font-sans">
            <th class="py-1.5 pr-3">{lang === 'en' ? 'Collection' : 'Коллекция'}</th>
            <th class="py-1.5 px-1.5 text-center">n</th>
            <th class="py-1.5 px-1.5 text-center">5/5</th>
            <th class="py-1.5 px-1.5 text-center">BGM</th>
            <th class="py-1.5 px-1.5 text-center">ADB</th>
            <th class="py-1.5 px-1.5 text-center">FM</th>
            <th class="py-1.5 px-1.5 text-center">2M</th>
            <th class="py-1.5 px-1.5 text-center">RU</th>
            <th class="py-1.5 px-1.5 text-center">Tags</th>
            <th class="py-1.5 px-1.5 text-center">Low</th>
          </tr>
        </thead>
        <tbody>
          {#each healthMatrix.rows || [] as r (r.id)}
            <tr class="border-b border-slate-800/50">
              <td class="py-1 pr-3 font-sans text-slate-200 whitespace-nowrap">{lang === 'en' ? r.label_en : r.label}</td>
              <td class="py-1 px-1.5 text-center text-slate-400">{r.n}</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.obs5_pct)}">{r.obs5_pct}%</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.bgm_pct)}">{r.bgm_pct}%</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.adb_pct)}">{r.adb_pct}%</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.fm_pct)}">{r.fm_pct}%</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.absa_2m_pct)}">{r.absa_2m_pct}%</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.ru_pct)}">{r.ru_pct}%</td>
              <td class="py-1 px-1.5 text-center {heatClass(r.tags_pct)}">{r.tags_pct}%</td>
              <td class="py-1 px-1.5 text-center {r.low_count >= 25 ? 'text-rose-400 font-bold' : 'text-slate-400'}">{r.low_count}</td>
            </tr>
          {/each}
        </tbody>
      </table>
      {#if (healthMatrix.reading_rows || []).length > 0}
        <div class="pt-4 mt-4 border-t border-slate-800 space-y-2">
          <div class="text-[11px] font-bold uppercase tracking-wider text-amber-300">
            {lang === 'en' ? 'Reading Edition Coverage Matrix (5 Formats)' : 'Матрица покрытия Reading Edition (5 форматов)'}
          </div>
          <table class="w-full text-left border-collapse font-mono text-[11px]">
            <thead>
              <tr class="border-b border-slate-800 text-slate-400 font-sans">
                <th class="py-1.5 pr-3">{lang === 'en' ? 'Category' : 'Формат'}</th>
                <th class="py-1.5 px-1.5 text-center">n</th>
                <th class="py-1.5 px-1.5 text-center">2+</th>
                <th class="py-1.5 px-1.5 text-center">BGM</th>
                <th class="py-1.5 px-1.5 text-center">MDX</th>
                <th class="py-1.5 px-1.5 text-center">SHK</th>
                <th class="py-1.5 px-1.5 text-center">2M</th>
                <th class="py-1.5 px-1.5 text-center">RX</th>
                <th class="py-1.5 px-1.5 text-center">RU</th>
                <th class="py-1.5 px-1.5 text-center">Low</th>
              </tr>
            </thead>
            <tbody>
              {#each healthMatrix.reading_rows || [] as rr (rr.id)}
                <tr class="border-b border-slate-800/50">
                  <td class="py-1 pr-3 font-sans text-slate-200 whitespace-nowrap">{lang === 'en' ? rr.label_en : rr.label}</td>
                  <td class="py-1 px-1.5 text-center text-slate-400">{rr.n}</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.multi_pct)}">{rr.multi_pct}%</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.bgm_pct)}">{rr.bgm_pct}%</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.mdex_pct)}">{rr.mdex_pct}%</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.shiki_pct)}">{rr.shiki_pct}%</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.absa_2m_pct)}">{rr.absa_2m_pct}%</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.rx_pct)}">{rr.rx_pct}%</td>
                  <td class="py-1 px-1.5 text-center {heatClass(rr.ru_pct)}">{rr.ru_pct}%</td>
                  <td class="py-1 px-1.5 text-center {rr.low_count >= 25 ? 'text-rose-400 font-bold' : 'text-slate-400'}">{rr.low_count}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      {/if}
    </div>
  {:else if activeTab === 'forecast' && winterV2}
    <div class="space-y-3 text-xs">
      <div class="rounded-xl border border-cyan-800/50 bg-cyan-950/25 p-3 font-mono text-[11px] text-cyan-200 flex flex-wrap gap-3 justify-between">
        <span>t0 {lang === 'en' ? 'frozen' : 'заморожен'}: {winterV2.t0_frozen_at} • SHA-256: {String(winterV2.t0_sha256 || '').slice(0, 12)}…</span>
        <span>v2 μ₀={winterV2.prior_mu0} • {lang === 'en' ? 'status' : 'статус'}: {winterEval?.status === 'pending_airing' ? (lang === 'en' ? 'awaiting premiere' : 'ожидание эфира') : (winterEval?.status || (lang === 'en' ? 'awaiting premiere' : 'ожидание эфира'))}</span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse font-mono text-[11px]">
          <thead>
            <tr class="border-b border-slate-800 text-slate-400 font-sans">
              <th class="py-1.5 pr-3">{lang === 'en' ? 'Title' : 'Тайтл'}</th>
              <th class="py-1.5 px-2">Studio</th>
              <th class="py-1.5 px-2 text-center">t0 (v1)</th>
              <th class="py-1.5 px-2 text-center">v2 (EB)</th>
              <th class="py-1.5 px-2 text-center">Δ</th>
              <th class="py-1.5 px-2">{lang === 'en' ? 'Risk' : 'Риск'}</th>
            </tr>
          </thead>
          <tbody>
            {#each (winterV2.items || []).slice(0, 15) as it (it.anilist_id)}
              <tr class="border-b border-slate-800/50">
                <td class="py-1.5 pr-3 font-sans text-slate-200 max-w-[260px] truncate">{it.en}</td>
                <td class="py-1.5 px-2 font-sans text-slate-400">{it.studio} ({it.studio_works})</td>
                <td class="py-1.5 px-2 text-center text-slate-400">{it.t0_expectation != null ? Number(it.t0_expectation).toFixed(2) : '—'}</td>
                <td class="py-1.5 px-2 text-center text-emerald-300 font-bold">{Number(it.v2_expectation).toFixed(2)}</td>
                <td class="py-1.5 px-2 text-center {Number(it.delta_v2_minus_t0 || 0) >= 0 ? 'text-cyan-300' : 'text-rose-400'}">
                  {it.delta_v2_minus_t0 != null ? `${it.delta_v2_minus_t0 >= 0 ? '+' : ''}${Number(it.delta_v2_minus_t0).toFixed(2)}` : '—'}
                </td>
                <td class="py-1.5 px-2 text-[10px] text-amber-200">{it.risk_v2}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      {#if winterEval?.checkpoints?.length}
        <div class="flex flex-wrap gap-2 text-[11px] font-mono">
          {#each winterEval.checkpoints as cp (cp.id)}
            <span class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-slate-300">
              {cp.label}: <strong class={cp.status === 'done' ? 'text-emerald-300' : 'text-slate-400'}>{cp.status}</strong>
            </span>
          {/each}
        </div>
      {/if}
    </div>
  {/if}
</section>
