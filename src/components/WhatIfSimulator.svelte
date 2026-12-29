<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { tr } from '../utils/i18n.js';

  let {
    animeList = [],
    activePreset = 'curator',
    lang = 'ru',
    onSelectAnime = null,
    onApplyWeights = null,
    initialWeights = null,
  } = $props();

  let selectedId = $state(null);

  $effect(() => {
    if (animeList.length > 0 && !animeList.some(a => String(a.id) === String(selectedId))) {
      selectedId = animeList[0].id;
    }
  });

  let selectedAnime = $derived(
    animeList.find(a => String(a.id) === String(selectedId)) || animeList[0] || {}
  );

  // Real Honest CQI v1.16 counterfactual levers (default = current item's baseline -> 0.000 delta)
  let reviewScale = $state(1.0);      // 0x..2.5x weight on reviewer signal (rev_adj)
  let curatorialScale = $state(1.0);  // 0x..1.5x weight on CultResidual + Excess 10s + Δ_niche
  let sequelScale = $state(1.0);      // 0x..1.5x weight on Franchise Funnel discount (b_seq)
  let retentionDelta = $state(0.0);   // -15%..+10% shift in completion rate vs baseline
  let kRankMult = $state(0.40);       // 0.00..1.50 * SE_total conservatism

  function resetLevers() {
    reviewScale = 1.0;
    curatorialScale = 1.0;
    sequelScale = 1.0;
    retentionDelta = 0.0;
    const baseK = selectedAnime?.se_total > 0 && selectedAnime?.cqi != null && selectedAnime?.cqi_rank != null
      ? Number(((selectedAnime.cqi - selectedAnime.cqi_rank) / selectedAnime.se_total).toFixed(2))
      : 0.40;
    kRankMult = Math.max(0.0, Math.min(1.5, Number.isFinite(baseK) ? baseK : 0.40));
  }

  $effect(() => {
    if (selectedAnime && selectedAnime.id) {
      reviewScale = initialWeights?.wRev ?? 1.0;
      curatorialScale = initialWeights?.wCur ?? 1.0;
      sequelScale = initialWeights?.wSeq ?? 1.0;
      retentionDelta = 0.0;
      const se = Number(selectedAnime.se_total || 0);
      const diff = Number(selectedAnime.cqi || 0) - Number(selectedAnime.cqi_rank ?? selectedAnime.cqi ?? 0);
      kRankMult = se > 0.005 ? Math.max(0.0, Math.min(1.5, Number((diff / se).toFixed(2)))) : 0.40;
    }
  });

  /**
   * Computes exact retention adjustment matching src/animetop/core/cqi.py
   * @param {number} cr
   * @param {number} expectedCr
   */
  function calcRetentionAdj(cr, expectedCr) {
    const d = cr - expectedCr;
    if (d < -0.04) return Math.max(-0.15, 0.80 * (d + 0.04));
    if (d > 0.02) return Math.min(0.04, 0.40 * (d - 0.02));
    return 0.0;
  }

  /**
   * Evaluates an item under current slider parameters using exact Honest CQI v1.16 components.
   * @param {any} item
   */
  function simulateItem(item) {
    if (!item || item.cqi == null) return { cqi: 7.5, cqiRank: 7.5 };
    const baseCqi = Number(item.cqi ?? 7.5);
    const revAdj = Number(item.rev_adj ?? 0);
    const curAdj = Number(item.curatorial_adj ?? (Number(item.passion_adj ?? 0) + Number(item.peak_adj ?? 0) + Number(item.niche_adj ?? 0)));
    const bSeq = Number(item.sequel_info?.discount ?? 0);
    const seTotal = Number(item.se_total ?? 0);

    const origRet = Number(item.retention?.retention_rate ?? 90) / 100.0;
    const expRet = Number(item.retention?.expected_baseline ?? 0.90);
    const origRetAdj = calcRetentionAdj(origRet, expRet);
    const newRetAdj = calcRetentionAdj(Math.max(0.1, Math.min(1.0, origRet + retentionDelta / 100.0)), expRet);

    const rawCur = (curAdj * curatorialScale);
    const capC = activePreset === 'hall_of_fame' ? 0.0 : activePreset === 'curator' ? 0.36 : 0.42;
    const effCur = capC <= 0 ? 0.0 : Math.abs(curatorialScale - 1.0) < 1e-6 ? curAdj : capC * Math.tanh(rawCur / capC);

    const delta =
      (revAdj * (reviewScale - 1.0)) +
      (effCur - curAdj) +
      (bSeq * (1.0 - sequelScale)) +
      (newRetAdj - origRetAdj);

    const simCqi = Math.max(1.0, Math.min(10.0, baseCqi + delta));
    const simRank = Math.max(1.0, simCqi - kRankMult * seTotal);
    return { cqi: Number(simCqi.toFixed(3)), cqiRank: Number(simRank.toFixed(3)) };
  }

  let originalCqi = $derived(Number(selectedAnime.cqi ?? 7.50));
  let originalRankScore = $derived(Number(selectedAnime.cqi_rank ?? selectedAnime.cqi ?? 7.50));
  let simResult = $derived(simulateItem(selectedAnime));
  let simulatedCqi = $derived(simResult.cqi);
  let simulatedRankScore = $derived(simResult.cqiRank);
  let cqiDelta = $derived(Number((simulatedRankScore - originalRankScore).toFixed(3)));

  let simulatedRank = $derived.by(() => {
    const selId = String(selectedAnime?.id ?? '');
    const scored = animeList.map((a) => ({
      id: String(a.id),
      score: simulateItem(a).cqiRank,
    }));
    scored.sort((x, y) => y.score - x.score);
    const idx = scored.findIndex((x) => x.id === selId);
    return idx >= 0 ? idx + 1 : 1;
  });

  let originalRank = $derived(Number(selectedAnime?.rank || 1));
  let rankDiff = $derived(originalRank - simulatedRank);
  let baseReviewShare = $derived(Math.round(28 * reviewScale));
</script>

<div class="rounded-2xl border border-indigo-900/50 bg-slate-900/90 p-6 shadow-2xl backdrop-blur-md">
  <div class="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
    <div>
      <div class="flex items-center gap-2.5">
        <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" /></svg>
        </div>
        <h2 class="text-xl font-bold text-white tracking-tight">{tr(lang, 'whatIfHeading')}</h2>
      </div>
      <p class="text-xs text-slate-400 mt-1">
        {#if lang === 'en'}
          Live re-ranking over exact Honest CQI components: reviewer voice, curatorial lift, sequel funnel, retention, and uncertainty conservatism.
        {:else}
          Живой пересчёт позиции по реальным компонентам формулы: голос рецензий, кураторский лифт, воронка сиквелов, удержание и поправка на неопределённость.
        {/if}
      </p>
    </div>

    <div class="w-full sm:w-72">
      <label for="title-select" class="block text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">{tr(lang, 'whatIfSelectLabel')}</label>
      <select
        id="title-select"
        bind:value={selectedId}
        class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-medium text-slate-200 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      >
        {#each animeList as item}
          <option value={item.id}>#{item.rank} {item.en || item.title}</option>
        {/each}
      </select>
    </div>
  </div>

  <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
    <!-- Real Honest CQI Levers -->
    <div class="lg:col-span-7 space-y-4">
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
        <div class="flex items-center justify-between mb-1.5">
          <label for="review-scale" class="text-xs font-semibold text-slate-200">
            {lang === 'en' ? 'Review voice multiplier (Student-t + Mean-Centering):' : 'Множитель голоса рецензий (Student-t + Mean-Centering):'}
          </label>
          <span class="font-mono text-xs font-bold text-emerald-400 bg-emerald-950/60 border border-emerald-800/60 px-2 py-0.5 rounded">
            {reviewScale.toFixed(2)}× (~{Math.min(70, baseReviewShare)}% {lang === 'en' ? 'max' : 'макс.'})
          </span>
        </div>
        <input id="review-scale" type="range" min="0" max="2.5" step="0.05" bind:value={reviewScale} class="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-emerald-500" />
        <div class="flex justify-between text-[10px] text-slate-400 mt-1 font-mono">
          <span>{lang === 'en' ? '0× (score only)' : '0× (только score)'}</span>
          <span>{lang === 'en' ? '1.0× (Curator)' : '1.0× (Кураторский)'}</span>
          <span>{lang === 'en' ? '2.5× (critics lead)' : '2.5× (критики доминируют)'}</span>
        </div>
      </div>

      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
        <div class="flex items-center justify-between mb-1.5">
          <label for="curatorial-scale" class="text-xs font-semibold text-slate-200">
            {lang === 'en' ? 'Curatorial lift (CultResidual + Excess 10s + Δ_niche):' : 'Кураторский лифт (CultResidual + Excess 10s + Δ_niche):'}
          </label>
          <span class="font-mono text-xs font-bold text-cyan-400 bg-cyan-950/60 border border-cyan-800/60 px-2 py-0.5 rounded">
            {curatorialScale.toFixed(2)}×
          </span>
        </div>
        <input id="curatorial-scale" type="range" min="0" max="1.5" step="0.05" bind:value={curatorialScale} class="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-cyan-500" />
        <div class="flex justify-between text-[10px] text-slate-400 mt-1 font-mono">
          <span>{lang === 'en' ? '0× (Hall of Fame)' : '0× (Зал славы)'}</span>
          <span>{lang === 'en' ? '1.0× (Curator)' : '1.0× (Кураторский)'}</span>
          <span>{lang === 'en' ? '1.5× (stronger niche lift)' : '1.5× (усиленный нишевый лифт)'}</span>
        </div>
      </div>

      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
        <div class="flex items-center justify-between mb-1.5">
          <label for="sequel-scale" class="text-xs font-semibold text-slate-200">
            {lang === 'en' ? 'Sequel funnel penalty strength:' : 'Сила штрафа воронки сиквелов:'}
          </label>
          <span class="font-mono text-xs font-bold text-amber-400 bg-amber-950/60 border border-amber-800/60 px-2 py-0.5 rounded">
            {Math.round(sequelScale * 100)}%
          </span>
        </div>
        <input id="sequel-scale" type="range" min="0" max="1.5" step="0.05" bind:value={sequelScale} class="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500" />
        <div class="flex justify-between text-[10px] text-slate-400 mt-1 font-mono">
          <span>{lang === 'en' ? '0% (no penalty)' : '0% (без штрафа)'}</span>
          <span>{lang === 'en' ? '100% (baseline)' : '100% (база)'}</span>
          <span>{lang === 'en' ? '150% (strict funnel)' : '150% (жёсткая воронка)'}</span>
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
          <div class="flex items-center justify-between mb-1.5">
            <label for="ret-delta" class="text-xs font-semibold text-slate-200">{lang === 'en' ? 'Retention shift:' : 'Сдвиг удержания:'}</label>
            <span class="font-mono text-xs font-bold text-indigo-400">{retentionDelta >= 0 ? '+' : ''}{retentionDelta.toFixed(1)} {lang === 'en' ? 'pp' : 'п.п.'}</span>
          </div>
          <input id="ret-delta" type="range" min="-15" max="10" step="0.5" bind:value={retentionDelta} class="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-indigo-500" />
        </div>

        <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
          <div class="flex items-center justify-between mb-1.5">
            <label for="k-rank-mult" class="text-xs font-semibold text-slate-200">{lang === 'en' ? 'Uncertainty penalty:' : 'Штраф за разброс:'}</label>
            <span class="font-mono text-xs font-bold text-purple-400">{kRankMult.toFixed(2)}× SE</span>
          </div>
          <input id="k-rank-mult" type="range" min="0" max="1.5" step="0.05" bind:value={kRankMult} class="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-purple-500" />
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-end gap-2 pt-1">
        <button
          type="button"
          onclick={resetLevers}
          class="rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-700 transition cursor-pointer"
        >
          {tr(lang, 'whatIfReset')}
        </button>
        {#if onApplyWeights}
          <button
            type="button"
            onclick={() => onApplyWeights({ wRev: reviewScale, wCur: curatorialScale, wSeq: sequelScale })}
            class="rounded-lg border border-emerald-500/60 bg-emerald-600/80 hover:bg-emerald-500 px-3.5 py-1.5 text-xs font-bold text-white transition cursor-pointer shadow"
          >
            {tr(lang, 'whatIfApply')}
          </button>
        {/if}
      </div>
    </div>

    <!-- Live Simulation Result -->
    <div class="lg:col-span-5 flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/90 p-5">
      <div>
        <div class="flex items-center gap-3 mb-4">
          {#if selectedAnime.image || selectedAnime.poster}
            <img src={selectedAnime.poster || selectedAnime.image} alt={selectedAnime.en} class="w-14 h-20 rounded-md object-cover border border-slate-700 bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, selectedAnime.en, selectedAnime.primary_genre, selectedAnime.studio)} />
          {/if}
          <div class="min-w-0">
            <div class="text-xs text-indigo-400 font-semibold truncate">{selectedAnime.studio} • MAL {Number(selectedAnime.mal_score ?? 0).toFixed(2)}</div>
            <h4 class="text-sm font-bold text-white line-clamp-2">{selectedAnime.en}</h4>
            <div class="text-[11px] font-mono text-slate-400 mt-0.5">
              rev_adj: {(Number(selectedAnime.rev_adj ?? 0) >= 0 ? '+' : '')}{Number(selectedAnime.rev_adj ?? 0).toFixed(3)} • cur: {(Number(selectedAnime.curatorial_adj ?? 0) >= 0 ? '+' : '')}{Number(selectedAnime.curatorial_adj ?? 0).toFixed(3)}
            </div>
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3 my-4">
          <div class="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-center">
            <div class="text-[11px] text-slate-400 font-medium">{lang === 'en' ? 'Baseline CQI' : 'Исходный CQI'}</div>
            <div class="text-2xl font-black text-slate-200 mt-1 font-mono">{originalRankScore.toFixed(3)}</div>
            <div class="text-[11px] text-slate-400 mt-0.5">{lang === 'en' ? 'est.' : 'прогноз'} {originalCqi.toFixed(3)} • #{originalRank}</div>
          </div>

          <div class="rounded-lg border border-indigo-700/60 bg-indigo-950/40 p-3 text-center">
            <div class="text-[11px] text-indigo-300 font-medium">{lang === 'en' ? 'Simulated' : 'Симуляция'}</div>
            <div class="text-2xl font-black text-indigo-400 mt-1 font-mono">{simulatedRankScore.toFixed(3)}</div>
            <div class="text-[11px] font-semibold text-indigo-300 mt-0.5">{lang === 'en' ? 'est.' : 'прогноз'} {simulatedCqi.toFixed(3)} • #{simulatedRank}</div>
          </div>
        </div>

        <div class="rounded-lg p-3 text-center border {cqiDelta > 0.001 ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300' : cqiDelta < -0.001 ? 'bg-rose-950/40 border-rose-800/60 text-rose-300' : 'bg-slate-900 border-slate-800 text-slate-400'}">
          <div class="text-sm font-bold flex flex-wrap items-center justify-center gap-2 font-mono">
            <span>Δ {cqiDelta >= 0 ? '+' : ''}{cqiDelta.toFixed(3)}</span>
            <span>•</span>
            <span>{rankDiff > 0 ? (lang === 'en' ? `▲ +${rankDiff} ranks` : `▲ +${rankDiff} мест`) : rankDiff < 0 ? (lang === 'en' ? `▼ ${rankDiff} ranks` : `▼ ${rankDiff} мест`) : (lang === 'en' ? 'unchanged' : 'без изменений')}</span>
          </div>
        </div>

        <div class="mt-4 rounded-lg border border-slate-800/80 bg-slate-900/40 p-3 text-[11px] text-slate-400 space-y-1">
          <div><strong class="text-slate-300">{lang === 'en' ? 'Base (5 platforms):' : 'База (5 платформ):'}</strong> {Number(selectedAnime.calibrated_base ?? selectedAnime.mal_score ?? 0).toFixed(3)}</div>
          <div><strong class="text-slate-300">{lang === 'en' ? 'Sequel penalty:' : 'Штраф сиквела:'}</strong> −{Number(selectedAnime.sequel_info?.discount ?? 0).toFixed(3)} • <strong class="text-slate-300">{lang === 'en' ? 'Std error:' : 'Погрешность:'}</strong> {Number(selectedAnime.se_total ?? 0).toFixed(3)}</div>
          <div><strong class="text-slate-300">{lang === 'en' ? 'Retention:' : 'Удержание:'}</strong> {selectedAnime.retention?.retention_rate ?? '—'}% ({lang === 'en' ? 'norm' : 'норма'} {Math.round(Number(selectedAnime.retention?.expected_baseline ?? 0.9) * 100)}%)</div>
        </div>
      </div>

      <div class="mt-4 pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 flex items-center justify-between">
        <span>{lang === 'en' ? 'Core: Honest CQI' : 'Ядро: Honest CQI'}</span>
        <button
          type="button"
          onclick={() => onSelectAnime && onSelectAnime(selectedAnime)}
          class="text-indigo-400 hover:text-indigo-300 font-medium cursor-pointer"
        >
          {lang === 'en' ? 'Open title details' : 'Открыть карточку тайтла'}
        </button>
      </div>
    </div>
  </div>
</div>
