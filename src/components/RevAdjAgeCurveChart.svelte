<script>
  import ageCurve from '../../public/data/rev_adj_age_curve.json';

  let { lang = 'en' } = $props();
  const isEn = $derived(lang === 'en');
  let selectedIdx = $state(1); // default highlight: 3–5y (2022–2024)

  const bks = ageCurve.buckets || [];
  const W = 680;
  const H = 220;
  const xAt = (i) => 70 + (i / Math.max(1, bks.length - 1)) * (W - 115);
  const yAt = (v) => 26 + ((0.018 - v) / 0.056) * 150;
  const zeroY = yAt(0);
  const active = $derived(bks[selectedIdx] || bks[0]);
</script>

<div class="rounded-2xl border border-slate-800 bg-slate-900/75 p-4 space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <div class="text-[10px] font-mono font-bold uppercase tracking-wider text-rose-300">
        {isEn ? 'Interactive rev_adj Age Curve' : 'Интерактивная возрастная кривая rev_adj'}
      </div>
      <div class="text-sm font-black text-white">
        {isEn ? 'Where sort=newest hurts East consensus' : 'Где sort=newest ухудшает согласие с Востоком'}
      </div>
    </div>
    <span class="rounded-lg border border-emerald-500/35 bg-emerald-950/40 px-2.5 py-1 text-[11px] font-mono text-emerald-200">
      {isEn ? `Crossover: ${ageCurve.crossover_bucket_positive}` : `Переход в +: ${ageCurve.crossover_bucket_positive}`}
    </span>
  </div>

  <div class="overflow-x-auto">
    <svg viewBox={`0 0 ${W} ${H}`} class="w-full min-w-[500px] h-auto" role="img" aria-label={isEn ? 'rev_adj Spearman delta by release age bucket' : 'Сдвиг Spearman ρ от rev_adj по возрасту релиза'}>
      <line x1="48" y1={zeroY} x2={W - 24} y2={zeroY} stroke="#64748b" stroke-dasharray="4 4" stroke-width="1" />
      <text x="42" y={zeroY + 4} fill="#94a3b8" font-size="9" text-anchor="end" font-family="monospace">0.000</text>
      <text x="42" y={yAt(0.015) + 4} fill="#6ee7b7" font-size="9" text-anchor="end" font-family="monospace">+0.015</text>
      <text x="42" y={yAt(-0.03) + 4} fill="#fda4af" font-size="9" text-anchor="end" font-family="monospace">−0.030</text>
      <polyline
        fill="none"
        stroke="#38bdf8"
        stroke-width="2"
        stroke-opacity="0.7"
        points={bks.map((b, i) => `${xAt(i).toFixed(1)},${yAt(b.delta_rho_on_minus_off).toFixed(1)}`).join(' ')}
      />
      {#each bks as b, i (b.bucket)}
        {@const cx = xAt(i)}
        {@const cy = yAt(b.delta_rho_on_minus_off)}
        {@const yLo = yAt(b.ci95_delta_rho[0])}
        {@const yHi = yAt(b.ci95_delta_rho[1])}
        {@const col = b.hurts_sig ? '#fb7185' : b.delta_rho_on_minus_off > 0 ? '#34d399' : '#818cf8'}
        <g role="presentation" onclick={() => { selectedIdx = i; }} style="cursor:pointer">
          <line x1={cx} y1={yHi} x2={cx} y2={yLo} stroke={col} stroke-width="2.2" />
          <line x1={cx - 5} y1={yHi} x2={cx + 5} y2={yHi} stroke={col} stroke-width="2" />
          <line x1={cx - 5} y1={yLo} x2={cx + 5} y2={yLo} stroke={col} stroke-width="2" />
          <circle cx={cx} cy={cy} r={selectedIdx === i ? 8 : 5.5} fill={col} stroke="#0b1120" stroke-width="2" />
          <text x={cx} y={H - 18} fill={selectedIdx === i ? '#f8fafc' : '#cbd5e1'} font-size="10.5" font-weight={selectedIdx === i ? '700' : '400'} text-anchor="middle" font-family="monospace">
            {b.bucket.split(' ')[0]}
          </text>
          <text x={cx} y={H - 5} fill="#94a3b8" font-size="8.5" text-anchor="middle" font-family="monospace">n={b.n}</text>
        </g>
      {/each}
    </svg>
  </div>

  <div class="flex flex-wrap gap-1.5" role="group" aria-label={isEn ? 'Select age bucket' : 'Выбор возрастного окна'}>
    {#each bks as b, i (b.bucket)}
      <button
        type="button"
        aria-pressed={selectedIdx === i}
        onclick={() => { selectedIdx = i; }}
        class={`rounded-lg border px-2 py-1 text-[10.5px] font-mono cursor-pointer transition ${selectedIdx === i ? 'border-cyan-400 bg-cyan-950/60 text-cyan-100 font-bold' : 'border-slate-700 bg-slate-950/70 text-slate-300 hover:border-slate-500'}`}
      >
        {b.bucket.split(' ')[0]}
      </button>
    {/each}
  </div>

  {#if active}
    <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-[11px] font-mono">
      <span class="text-slate-200 font-bold">{active.bucket}</span>
      <span class={active.hurts_sig ? 'text-rose-300 font-bold' : active.delta_rho_on_minus_off > 0 ? 'text-emerald-300 font-bold' : 'text-indigo-200'}>
        Δρ {active.delta_rho_on_minus_off >= 0 ? '+' : ''}{active.delta_rho_on_minus_off.toFixed(4)}{active.hurts_sig ? '*' : ''}
        <span class="text-slate-400 font-normal">CI [{active.ci95_delta_rho[0].toFixed(4)}, {active.ci95_delta_rho[1].toFixed(4)}]</span>
      </span>
      <span class="text-slate-400">
        {isEn ? 'mean rev_adj:' : 'средн. rev_adj:'} {active.mean_rev_adj_active >= 0 ? '+' : ''}{active.mean_rev_adj_active.toFixed(4)}
      </span>
    </div>
  {/if}
</div>
