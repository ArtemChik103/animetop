<script>
  let { ebDiff = null, bombing = null, lang = 'ru', basePrefix = '' } = $props();
  let ebTab = $state('top100');
  let attackMode = $state('bomb');

  let ebRows = $derived.by(() => {
    if (!ebDiff) return [];
    if (ebTab === 'promoted') return ebDiff.promoted || [];
    if (ebTab === 'demoted') return ebDiff.demoted || [];
    return ebDiff.top100_movers || [];
  });

  let curve = $derived(
    attackMode === 'bomb' ? (bombing?.bombing_1_0 || []) : (bombing?.astroturf_10_0 || [])
  );
  let maxMae = $derived(
    Math.max(0.5, ...curve.map((c) => Math.max(c.mean_mae || 0, c.median_mae || 0, c.student_t_mae || 0)))
  );

  /** @param {string} key */
  function pts(key) {
    if (!curve.length) return '';
    return curve
      .map((r, i) => {
        const x = 44 + (i / Math.max(1, curve.length - 1)) * 392;
        const y = 138 - (Number(r[key] || 0) / maxMae) * 114;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');
  }

  /** @param {string} reason */
  function reasonLabel(reason) {
    if (lang === 'en') {
      return { low_audience: 'low audience', thin_reviews: 'thin reviews', fresh_release: 'fresh 2025-26', balanced: 'balanced' }[reason] || reason;
    }
    return { low_audience: 'малая аудитория', thin_reviews: 'мало рецензий', fresh_release: 'свежий 2025–26', balanced: 'баланс' }[reason] || reason;
  }
</script>

<section class="grid grid-cols-1 lg:grid-cols-2 gap-6" id="v127-science">
  {#if ebDiff?.total_titles}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-xl space-y-4">
      <div class="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 class="text-base font-black text-indigo-300">
            {lang === 'en' ? 'Flat (v1.27) vs EB (v1.28+) — Diff Explorer' : 'Diff Explorer: Flat (v1.27) vs eb_log_members (v1.28+)'}
          </h2>
          <p class="text-[11px] text-slate-400 mt-0.5">
            {lang === 'en'
              ? `Mean |Δ|=${ebDiff.mean_abs_shift} across ${ebDiff.total_titles} titles (${ebDiff.model || 'eb_log_members'}, k=${ebDiff.eb_k}${ebDiff.zero_clamped_count != null ? `, w<1%: ${ebDiff.zero_clamped_count}` : ''}).`
              : `Средний |Δ|=${ebDiff.mean_abs_shift} по ${ebDiff.total_titles} тайтлам (${ebDiff.model || 'eb_log_members'}, k=${ebDiff.eb_k}${ebDiff.zero_clamped_count != null ? `, w<1%: ${ebDiff.zero_clamped_count}` : ''}).`}
          </p>
        </div>
        <div class="flex gap-1 text-[10px] font-mono">
          {#each [['top100', lang === 'en' ? 'Top-100' : 'Топ-100'], ['promoted', lang === 'en' ? 'Up' : 'Вверх'], ['demoted', lang === 'en' ? 'Down' : 'Вниз']] as [id, lbl]}
            <button
              type="button"
              onclick={() => (ebTab = id)}
              class={`rounded-lg px-2 py-1 border cursor-pointer transition ${ebTab === id ? 'border-indigo-500 bg-indigo-500/20 text-indigo-200 font-bold' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}`}
            >{lbl}</button>
          {/each}
        </div>
      </div>

      <div class="max-h-72 overflow-y-auto divide-y divide-slate-800/80 text-xs pr-1">
        {#each ebRows.slice(0, 14) as row}
          <div class="py-2 flex items-center justify-between gap-2">
            <div class="min-w-0">
              <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${row.mal_id}/`} class="font-semibold text-slate-100 hover:text-indigo-300 truncate block">
                {lang === 'en' ? row.en : (row.ru || row.en)}
              </a>
              <div class="text-[10px] font-mono text-slate-400">
                #{row.rank_flat} → #{row.rank_eb} · w={row.w_eb} · {reasonLabel(row.reason)} (n={row.n_revs})
              </div>
            </div>
            <span class={`font-mono font-bold shrink-0 ${row.shift >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
              {row.shift >= 0 ? '+' : ''}{row.shift.toFixed(3)}
            </span>
          </div>
        {/each}
      </div>
    </div>
  {/if}

  {#if bombing?.bombing_1_0?.length}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-xl space-y-4">
      <div class="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 class="text-base font-black text-emerald-300">
            {lang === 'en' ? 'Review Bombing Stress Test' : 'Стресс-тест против review bombing'}
          </h2>
          <p class="text-[11px] text-slate-400 mt-0.5">
            {lang === 'en'
              ? `MAE drift on ${bombing.n_real_titles} real MAL cohorts (20–40 reviews) under 0–25% injected outliers.`
              : `Сдвиг MAE на ${bombing.n_real_titles} реальных когортах MAL (20–40 отзывов) при вбросе 0–25% экстремальных оценок.`}
          </p>
        </div>
        <div class="flex gap-1 text-[10px] font-mono">
          <button
            type="button"
            onclick={() => (attackMode = 'bomb')}
            class={`rounded-lg px-2 py-1 border cursor-pointer transition ${attackMode === 'bomb' ? 'border-rose-500 bg-rose-500/20 text-rose-200 font-bold' : 'border-slate-700 bg-slate-950 text-slate-400'}`}
          >1.0 Bomb</button>
          <button
            type="button"
            onclick={() => (attackMode = 'astro')}
            class={`rounded-lg px-2 py-1 border cursor-pointer transition ${attackMode === 'astro' ? 'border-amber-500 bg-amber-500/20 text-amber-200 font-bold' : 'border-slate-700 bg-slate-950 text-slate-400'}`}
          >10.0 Hype</button>
        </div>
      </div>

      <svg viewBox="0 0 460 162" class="w-full h-44" role="img" aria-label="Review bombing MAE resistance curve">
        <line x1="44" y1="138" x2="438" y2="138" stroke="#334155" stroke-width="1" />
        <line x1="44" y1="24" x2="44" y2="138" stroke="#334155" stroke-width="1" />
        <polyline fill="none" stroke="#fb7185" stroke-width="2.5" stroke-linejoin="round" points={pts('mean_mae')} />
        <polyline fill="none" stroke="#f59e0b" stroke-width="2.5" stroke-dasharray="5 3" stroke-linejoin="round" points={pts('median_mae')} />
        <polyline fill="none" stroke="#34d399" stroke-width="3" stroke-linejoin="round" points={pts('student_t_mae')} />
        {#each curve as r, i}
          {@const x = 44 + (i / Math.max(1, curve.length - 1)) * 392}
          <text x={x} y="154" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">{r.attack_pct}%</text>
        {/each}
        <text x="40" y="28" text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">{maxMae.toFixed(2)}</text>
        <text x="40" y="140" text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">0.00</text>
      </svg>

      <div class="flex flex-wrap gap-4 text-[11px] font-mono">
        <span class="text-rose-400">■ Mean (25%: {curve[curve.length - 1]?.mean_mae.toFixed(3)})</span>
        <span class="text-amber-400">┈ Median (25%: {curve[curve.length - 1]?.median_mae.toFixed(3)})</span>
        <span class="text-emerald-400">■ Student-t ν=4 (25%: {curve[curve.length - 1]?.student_t_mae.toFixed(3)})</span>
      </div>
    </div>
  {/if}
</section>
