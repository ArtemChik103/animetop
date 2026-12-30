<script>
  let {
    winterV2 = null,
    winterEval = null,
    liveSnapshot = null,
    lang = 'en',
    basePrefix = '',
  } = $props();

  const isEn = $derived(lang === 'en');
  const daysToWinter = $derived.by(() => {
    const target = Date.UTC(2027, 0, 15);
    const now = Date.now();
    return Math.ceil((target - now) / 86_400_000);
  });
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

  const liveMovers = $derived.by(() => {
    const snapRows = Array.isArray(liveSnapshot?.items) ? liveSnapshot.items : [];
    const byAl = new Map(items.map((x) => [String(x.anilist_id), x]));
    return snapRows
      .filter((r) => r.live_avg != null && (r.t0_expectation != null || byAl.get(String(r.anilist_id))?.t0_expectation != null))
      .map((r) => {
        const base = byAl.get(String(r.anilist_id)) || {};
        const t0Val = Number(r.t0_expectation ?? base.t0_expectation ?? 0);
        const liveVal = Number(r.live_avg);
        return {
          anilist_id: r.anilist_id,
          en: r.en || base.en || String(r.anilist_id),
          studio: base.studio || r.studio || 'Unknown',
          t0: t0Val,
          v2: r.v2_expectation ?? base.v2_expectation ?? null,
          live: liveVal,
          delta: liveVal - t0Val,
        };
      })
      .sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta))
      .slice(0, 8);
  });

  /** @param {string} r */
  function riskClass(r) {
    if (r === 'sequel_proven') return 'border-emerald-500/40 bg-emerald-950/50 text-emerald-300';
    if (r === 'pedigree_verified') return 'border-cyan-500/40 bg-cyan-950/50 text-cyan-300';
    if (r === 'sequel_watch') return 'border-amber-500/40 bg-amber-950/50 text-amber-300';
    return 'border-slate-700 bg-slate-900 text-slate-300';
  }

  /** @param {string} r */
  function riskLabel(r) {
    const mapRu = {
      sequel_proven: 'Проверенный сиквел',
      pedigree_verified: 'Опытная команда',
      sequel_watch: 'Сиквел (риск)',
      studio_backed: 'Сильная студия',
      low_data: 'Мало данных',
      unproven_original: 'Новый оригинал',
    };
    const mapEn = {
      sequel_proven: 'Proven sequel',
      pedigree_verified: 'Verified staff',
      sequel_watch: 'Sequel watch',
      studio_backed: 'Studio backed',
      low_data: 'Low data',
      unproven_original: 'New original',
    };
    return (isEn ? mapEn[r] : mapRu[r]) || r;
  }

  /** @param {string} st */
  function cpStatusLabel(st) {
    if (st === 'pending') return isEn ? 'pending' : 'ожидание';
    if (st === 'done' || st === 'completed') return isEn ? 'done' : 'готово';
    return st;
  }
</script>

<div class="space-y-6">
  <!-- Freeze Integrity & Checkpoint Board -->
  <section class="grid grid-cols-1 lg:grid-cols-3 gap-4">
    <div class="rounded-2xl border border-indigo-500/40 bg-slate-900/90 p-5 space-y-2 lg:col-span-2">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
          {isEn ? 'Pre-Registered Experiment • Immutable t0' : 'Пререгистрированный эксперимент • Неизменяемый t0'}
        </div>
        <span class="rounded-full border px-2.5 py-0.5 text-[10px] font-mono font-bold {daysToWinter > 0 ? 'border-amber-500/40 bg-amber-950/50 text-amber-200' : 'border-emerald-500/40 bg-emerald-950/50 text-emerald-200'}">
          {daysToWinter > 0
            ? (isEn ? `T−${daysToWinter}d to live eval (2027-01-15)` : `До старта замеров: ${daysToWinter} дн. (15.01.2027)`)
            : (isEn ? 'Live Evaluation Active' : 'Боевой мониторинг активен')}
        </span>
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
        <div class="mt-2 rounded-xl border border-emerald-500/35 bg-emerald-950/30 p-3.5 space-y-2 font-mono text-[11px] text-slate-200">
          <div class="flex flex-wrap gap-x-5 gap-y-1.5">
            <span>t0: ρ=<strong>{h.t0.spearman_rho}</strong> • τ=<strong>{h.t0.kendall_tau ?? '—'}</strong> • RMSE=<strong>{h.t0.rmse}</strong> • MAE=<strong>{h.t0.mae}</strong>{#if h.t0.top_k} • Top-{h.t0.top_k.k}=<strong>{h.t0.top_k.hits}/{h.t0.top_k.k}</strong>{/if}</span>
            <span>v2_t0: ρ=<strong class="text-emerald-300">{h.v2_t0.spearman_rho}</strong> • τ=<strong class="text-emerald-300">{h.v2_t0.kendall_tau ?? '—'}</strong> • RMSE=<strong class="text-emerald-300">{h.v2_t0.rmse}</strong> • MAE=<strong class="text-emerald-300">{h.v2_t0.mae}</strong>{#if h.v2_t0.top_k} • Top-{h.v2_t0.top_k.k}=<strong class="text-emerald-300">{h.v2_t0.top_k.hits}/{h.v2_t0.top_k.k}</strong>{/if}</span>
            <span class="text-amber-300">{isEn ? 'Leader:' : 'Лидер:'} <strong>{h.leader}</strong></span>
          </div>
          {#if (h.t0.calibration_bins?.length || 0) >= 2 && (h.v2_t0.calibration_bins?.length || 0) >= 2}
            {@const minV = 6.5}
            {@const maxV = 9.2}
            {@const sx = (v) => 36 + ((Math.max(minV, Math.min(maxV, v)) - minV) / (maxV - minV)) * 224}
            {@const sy = (v) => 128 - ((Math.max(minV, Math.min(maxV, v)) - minV) / (maxV - minV)) * 108}
            <div class="pt-1 flex flex-wrap items-center gap-4">
              <svg viewBox="0 0 280 148" class="w-full max-w-[300px] h-auto rounded-lg border border-slate-800 bg-slate-950/80" role="group" aria-label={isEn ? 'Winter 2027 forecast calibration curve' : 'Кривая калибровки прогнозов Зима 2027'}>
                <line x1={sx(minV)} y1={sy(minV)} x2={sx(maxV)} y2={sy(maxV)} stroke="#475569" stroke-dasharray="4 3" stroke-width="1" />
                <polyline fill="none" stroke="#f59e0b" stroke-width="2" points={h.t0.calibration_bins.map((b) => `${sx(b.mean_pred)},${sy(b.mean_actual)}`).join(' ')} />
                <polyline fill="none" stroke="#34d399" stroke-width="2.2" points={h.v2_t0.calibration_bins.map((b) => `${sx(b.mean_pred)},${sy(b.mean_actual)}`).join(' ')} />
                {#each h.t0.calibration_bins as b (b.bin)}
                  <circle cx={sx(b.mean_pred)} cy={sy(b.mean_actual)} r="3" fill="#f59e0b" />
                {/each}
                {#each h.v2_t0.calibration_bins as b (b.bin)}
                  <circle cx={sx(b.mean_pred)} cy={sy(b.mean_actual)} r="3.2" fill="#34d399" />
                {/each}
                <text x="148" y="143" text-anchor="middle" fill="#94a3b8" font-size="8">{isEn ? 'Mean Predicted' : 'Средний прогноз'}</text>
                <text x="12" y="74" text-anchor="middle" fill="#94a3b8" font-size="8" transform="rotate(-90 12 74)">{isEn ? 'Actual CQI' : 'Факт CQI'}</text>
              </svg>
              <div class="text-[10px] text-slate-300 space-y-1">
                <div class="flex items-center gap-1.5"><span class="inline-block w-2.5 h-2.5 rounded-full bg-amber-400"></span> t0 ({isEn ? 'naive baseline' : 'базовый прогноз'})</div>
                <div class="flex items-center gap-1.5"><span class="inline-block w-2.5 h-2.5 rounded-full bg-emerald-400"></span> v2_t0 ({isEn ? 'Empirical Bayes' : 'Empirical Bayes'})</div>
                <div class="flex items-center gap-1.5"><span class="inline-block w-3 border-t border-dashed border-slate-500"></span> {isEn ? 'Ideal calibration (y = x)' : 'Идеальная калибровка (y = x)'}</div>
              </div>
            </div>
          {/if}
        </div>
      {:else}
        <div class="mt-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3 flex flex-wrap gap-3 font-mono text-[11px] text-slate-300">
          <span class="text-indigo-300 font-bold">{isEn ? 'Live metrics armed:' : 'Метрики готовы:'}</span>
          <span>Spearman ρ</span>•<span>Kendall τ</span>•<span>RMSE</span>•<span>MAE</span>•<span>Top-10 Hit Rate</span>•<span>{isEn ? '4-bin Calibration Curve' : 'Кривая калибровки (4 бина)'}</span>
        </div>
      {/if}
      <p class="text-xs text-slate-400">
        {#if isEn}
          The frozen <strong>t0</strong> baseline ({winterEval?.predicted_titles || 37} titles) stays strictly untouched for honest evaluation. Model <strong>v2 (Empirical Bayes)</strong> ({winterEval?.v2_predicted_titles || items.length} titles) runs in parallel with studio/creator shrinkage to suppress small-sample hype spikes.
        {:else}
          Замороженный базовый прогноз <strong>t0</strong> ({winterEval?.predicted_titles || 37} тайтлов) не редактируется — это честная фиксация до старта эфира. Параллельная модель <strong>v2 (Empirical Bayes)</strong> ({winterEval?.v2_predicted_titles || items.length} тайтлов) сжимает оценки малых студий и авторов к базовому среднему μ₀.
        {/if}
      </p>
      <details class="text-[11px] text-slate-400">
        <summary class="cursor-pointer hover:text-slate-200 select-none">{isEn ? 'Reproducibility artifacts' : 'Файлы для воспроизводимости'}</summary>
        <p class="pt-1 font-mono text-[10px] text-slate-400">
          t0: <code>winter_2027_predictions_t0.json</code> · v2: <code>winter_2027_predictions_v2.json</code> · live: <code>winter_2027_live_snapshot.json</code>
        </p>
      </details>
    </div>

    <div class="rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-5 space-y-2.5">
      <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
        {isEn ? 'Evaluation Checkpoints' : 'Контрольные точки оценки'}
      </div>
      {#each winterEval?.checkpoints || [] as cp (cp.id)}
        {@const done = cp.status === 'done' || cp.status === 'completed'}
        {@const cpRho = cp.spearman_rho ?? cp.spearman}
        <div class="flex items-center justify-between gap-2 text-xs border-b border-slate-800/70 pb-1.5 last:border-b-0 last:pb-0">
          <span class="text-slate-200">{cp.label}</span>
          <span class="font-mono text-[10px] px-2 py-0.5 rounded border {done ? 'border-emerald-500/40 bg-emerald-950/60 text-emerald-300' : 'border-slate-700 bg-slate-950 text-slate-400'}">
            {done && cpRho != null ? `t0 ρ=${cpRho}${cp.v2_spearman_rho != null ? ` • v2=${cp.v2_spearman_rho}` : ''}` : cpStatusLabel(cp.status)}
          </span>
        </div>
      {/each}
    </div>
  </section>

  <!-- Live Top Movers vs t0 (activates automatically when winter_2027_live_snapshot.json has scores) -->
  <section id="winter-top-movers" class="rounded-2xl border border-cyan-500/35 bg-slate-900/85 p-5 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-sm font-black text-cyan-300 uppercase tracking-wider">
        {isEn ? 'Top Movers: Live Consensus vs Frozen t0' : 'Главные сдвиги: Live-оценка vs замороженный t0'}
      </h2>
      <span class="font-mono text-[10px] text-slate-400">
        {liveSnapshot?.fetched_at ? `${isEn ? 'Snapshot' : 'Срез'}: ${liveSnapshot.fetched_at}` : (isEn ? 'Armed for 2027-01-15 premiere' : 'Готов к премьере 15.01.2027')}
      </span>
    </div>
    {#if liveMovers.length > 0}
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
        {#each liveMovers as m (m.anilist_id)}
          <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3 space-y-1">
            <div class="flex items-center justify-between font-mono text-[11px]">
              <span class="text-slate-400">t0 {m.t0.toFixed(2)} → <strong class="text-white">{m.live.toFixed(2)}</strong></span>
              <span class="font-bold {m.delta >= 0 ? 'text-emerald-300' : 'text-rose-400'}">{m.delta >= 0 ? '+' : ''}{m.delta.toFixed(2)}</span>
            </div>
            <div class="font-bold text-white line-clamp-1">{m.en}</div>
            <div class="text-[10px] text-slate-400">{m.studio}</div>
          </div>
        {/each}
      </div>
    {:else}
      <p class="text-xs text-slate-400">
        {isEn
          ? 'No live Winter 2027 broadcast scores exist yet. Once the weekly pipeline collects live ratings after 2027-01-15, the largest surprises and misses vs frozen t0 appear here automatically.'
          : 'Оценки эфира Зимы 2027 ещё не начались. Как только еженедельное обновление соберёт живые оценки после 15.01.2027, здесь автоматически появятся главные сюрпризы и провалы относительно t0.'}
      </p>
    {/if}
  </section>

  <!-- Biggest t0 vs v2 Calibration Corrections & Disagreement Scatter -->
  <section class="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-sm font-black text-amber-300 uppercase tracking-wider">
        {isEn ? 'Biggest Calibrations: v2 (EB) minus naive t0' : 'Главные поправки калибровки: v2 (EB) − наивный t0'}
      </h2>
      <span class="font-mono text-[10px] text-slate-400">
        {isEn ? `${items.filter((x) => x.t0_expectation != null && x.v2_expectation != null).length} paired pre-season forecasts` : `${items.filter((x) => x.t0_expectation != null && x.v2_expectation != null).length} парных прогнозов до старта`}
      </span>
    </div>
    {#if items.some((x) => x.t0_expectation != null && x.v2_expectation != null)}
      {@const pairs = items.filter((x) => x.t0_expectation != null && x.v2_expectation != null)}
      {@const lo = 7.4}
      {@const hi = 8.7}
      {@const px = (v) => 38 + ((Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * 460}
      {@const py = (v) => 150 - ((Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * 128}
      <div class="rounded-xl border border-slate-800 bg-slate-950/85 p-3 overflow-x-auto">
        <svg viewBox="0 0 520 176" class="w-full max-w-[600px] h-auto" role="img" aria-label={isEn ? 'Winter 2027 t0 vs v2 EB forecast scatter plot' : 'График расхождений прогнозов Зима 2027 t0 и v2'}>
          <line x1={px(lo)} y1={py(lo)} x2={px(hi)} y2={py(hi)} stroke="#475569" stroke-dasharray="4 3" stroke-width="1.2" />
          {#each [7.6, 7.9, 8.2, 8.5] as tick (tick)}
            <text x={px(tick)} y="166" text-anchor="middle" fill="#94a3b8" font-size="8.5" font-family="monospace">{tick.toFixed(1)}</text>
            <text x="32" y={py(tick) + 3} text-anchor="end" fill="#94a3b8" font-size="8.5" font-family="monospace">{tick.toFixed(1)}</text>
          {/each}
          {#each pairs as p (p.anilist_id)}
            {@const d = Number(p.v2_expectation) - Number(p.t0_expectation)}
            <circle cx={px(Number(p.t0_expectation))} cy={py(Number(p.v2_expectation))} r={Math.abs(d) >= 0.25 ? 4.8 : 3.2} fill={d < -0.15 ? '#fb7185' : (d > 0.1 ? '#34d399' : '#38bdf8')} fill-opacity="0.85" stroke="#0f172a" stroke-width="1">
              <title>{p.en}: t0={Number(p.t0_expectation).toFixed(2)} → v2={Number(p.v2_expectation).toFixed(2)} ({d >= 0 ? '+' : ''}{d.toFixed(2)})</title>
            </circle>
          {/each}
          <text x="268" y="175" text-anchor="middle" fill="#cbd5e1" font-size="8.5">{isEn ? 'Naive t0 Expectation' : 'Базовый прогноз t0'}</text>
          <text x="11" y="88" text-anchor="middle" fill="#cbd5e1" font-size="8.5" transform="rotate(-90 11 88)">{isEn ? 'EB v2 Forecast' : 'Прогноз v2 (EB)'}</text>
        </svg>
      </div>
    {/if}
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
        <select bind:value={riskFilter} aria-label={isEn ? 'Risk tier' : 'Уровень риска'} class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200">
          <option value="all">{isEn ? 'All tiers' : 'Все уровни'}</option>
          <option value="sequel_proven">{riskLabel('sequel_proven')}</option>
          <option value="pedigree_verified">{riskLabel('pedigree_verified')}</option>
          <option value="sequel_watch">{riskLabel('sequel_watch')}</option>
          <option value="low_data">{riskLabel('low_data')}</option>
        </select>
        <div class="inline-flex rounded-xl border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
          <button type="button" onclick={() => (sortBy = 'v2')} class="px-2.5 py-1 rounded-lg cursor-pointer {sortBy === 'v2' ? 'bg-indigo-600 text-white font-bold' : 'text-slate-400'}">v2 (EB)</button>
          <button type="button" onclick={() => (sortBy = 't0')} class="px-2.5 py-1 rounded-lg cursor-pointer {sortBy === 't0' ? 'bg-indigo-600 text-white font-bold' : 'text-slate-400'}">t0</button>
          <button type="button" onclick={() => (sortBy = 'diff')} class="px-2.5 py-1 rounded-lg cursor-pointer {sortBy === 'diff' ? 'bg-indigo-600 text-white font-bold' : 'text-slate-400'}">|Δ|</button>
        </div>
      </div>
    </div>

    <div class="text-[10px] font-mono text-slate-400 sm:hidden text-right">
      {isEn ? '← scroll table →' : '← прокрутите таблицу →'}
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
                  <a href={`${basePrefix}${isEn ? '' : '/ru'}/anime/${it.prequel.mal_id}/`} class="text-cyan-300 hover:underline">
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
                <span class="rounded-md border px-2 py-0.5 text-[10px] font-medium whitespace-nowrap {riskClass(it.risk_v2)}">{riskLabel(it.risk_v2)}</span>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
</div>
