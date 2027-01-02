<script>
  import mechData from '../../public/data/review_sort_mechanics_v182.json';
  import mixedData from '../../public/data/rev_adj_newest_vs_suggested.json';

  let { lang = 'en' } = $props();
  let isEn = $derived(lang === 'en');
  let tab = $state('gap');
  let hoveredIdx = $state(/** @type {number | null} */ (null));

  const buckets = mechData.anime_live_buckets || [];
  const mixed = mixedData.buckets || [];
  const readingRows = mechData.reading_cross_corpus || [];

  const tabs = [
    { id: 'gap', en: 'Live vs Mixed', ru: 'Live vs Jikan' },
    { id: 'low4', en: '% ≤4★ Share', ru: 'Доля ≤4★' },
    { id: 'std', en: 'Score Std', ru: 'Разброс (std)' },
    { id: 'help', en: 'Helpful Votes', ru: 'Полезность' },
    { id: 'reading', en: 'Reading Corpus', ru: 'Reading-корпус' },
  ];

  const W = 680;
  const H = 225;
  const padL = 52;
  const padR = 24;
  const padT = 22;
  const padB = 42;
  const xAt = (i, len) => padL + ((i + 0.5) / Math.max(1, len)) * (W - padL - padR);
  const yLin = (v, lo, hi) => padT + ((hi - v) / (hi - lo)) * (H - padT - padB);
</script>

<div class="rounded-2xl border border-purple-500/35 bg-slate-900/90 p-4 sm:p-5 space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <div class="text-xs font-black uppercase tracking-wider text-purple-300">
        {isEn ? 'Interactive Review-Sort Explorer (v1.82–v1.83)' : 'Интерактивный разбор сортировок MAL (v1.82–v1.83)'}
      </div>
      <p class="text-[11px] text-slate-400">
        {isEn
          ? `Strictly disjoint usernames · n=${mechData.total_live_paired_anime} live HTML pairs (zero Jikan mixing in cyan series).`
          : `Строго непересекающиеся авторы · n=${mechData.total_live_paired_anime} живых HTML-пар (без примеси Jikan в голубой серии).`}
      </p>
    </div>
    <div class="flex flex-wrap gap-1.5" role="group" aria-label={isEn ? 'Metric selector' : 'Выбор метрики'}>
      {#each tabs as t (t.id)}
        <button
          type="button"
          aria-pressed={tab === t.id}
          onclick={() => { tab = t.id; hoveredIdx = null; }}
          class="rounded-lg border px-2.5 py-1 text-[11px] font-semibold cursor-pointer transition {tab === t.id ? 'border-purple-400 bg-purple-600/30 text-white' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
        >
          {isEn ? t.en : t.ru}
        </button>
      {/each}
    </div>
  </div>

  <div class="overflow-x-auto">
    {#if tab === 'gap'}
      {@const zeroY = yLin(0, -0.6, 1.35)}
      <svg viewBox={`0 0 ${W} ${H}`} class="w-full min-w-[500px] h-auto" role="img" aria-label={isEn ? 'Live HTML vs mixed Jikan newest minus suggested' : 'Live HTML против смешанного Jikan newest минус suggested'}>
        <line x1={padL} y1={zeroY} x2={W - padR} y2={zeroY} stroke="#64748b" stroke-dasharray="4 4" stroke-width="1" />
        <text x={padL - 8} y={zeroY + 4} fill="#94a3b8" font-size="10" text-anchor="end" font-family="monospace">0.0</text>
        <text x={padL - 8} y={yLin(1.0, -0.6, 1.35) + 4} fill="#94a3b8" font-size="10" text-anchor="end" font-family="monospace">+1.0</text>
        <text x={padL - 8} y={yLin(-0.4, -0.6, 1.35) + 4} fill="#94a3b8" font-size="10" text-anchor="end" font-family="monospace">-0.4</text>
        <polyline fill="none" stroke="#38bdf8" stroke-width="2.8" points={buckets.map((b, i) => `${xAt(i, buckets.length).toFixed(1)},${yLin(b.newest_minus_suggested, -0.6, 1.35).toFixed(1)}`).join(' ')} />
        <polyline fill="none" stroke="#fbbf24" stroke-width="2" stroke-dasharray="5 3" points={mixed.map((m, i) => `${xAt(i, mixed.length).toFixed(1)},${yLin(m.mean_newest_minus_helpful, -0.6, 1.35).toFixed(1)}`).join(' ')} />
        {#each buckets as b, i (b.bucket)}
          {@const cx = xAt(i, buckets.length)}
          {@const cyL = yLin(b.newest_minus_suggested, -0.6, 1.35)}
          {@const cyM = yLin(mixed[i]?.mean_newest_minus_helpful ?? 0, -0.6, 1.35)}
          <g role="presentation" onmouseenter={() => (hoveredIdx = i)} onmouseleave={() => (hoveredIdx = null)}>
            <line x1={cx} y1={yLin(b.ci95_newest_minus_suggested[0], -0.6, 1.35)} x2={cx} y2={yLin(b.ci95_newest_minus_suggested[1], -0.6, 1.35)} stroke="#7dd3fc" stroke-width="1.6" />
            <circle cx={cx} cy={cyL} r={hoveredIdx === i ? 6 : 4.5} fill="#38bdf8" />
            <rect x={cx - 3.5} y={cyM - 3.5} width="7" height="7" fill="#fbbf24" />
            <text x={cx} y={yLin(b.ci95_newest_minus_suggested[1], -0.6, 1.35) - 6} fill="#38bdf8" font-size="9.5" text-anchor="middle" font-family="monospace">+{b.newest_minus_suggested.toFixed(2)}</text>
            <text x={cx} y={cyM + (i <= 1 ? 15 : 13)} fill="#fbbf24" font-size="9" text-anchor="middle" font-family="monospace">{(mixed[i]?.mean_newest_minus_helpful ?? 0) >= 0 ? '+' : ''}{(mixed[i]?.mean_newest_minus_helpful ?? 0).toFixed(2)}</text>
            <text x={cx} y={H - 20} fill="#cbd5e1" font-size="10" text-anchor="middle" font-family="monospace">{b.bucket.split(' ')[0]}</text>
            <text x={cx} y={H - 7} fill="#64748b" font-size="8.5" text-anchor="middle" font-family="monospace">n={b.n_live_paired}</text>
          </g>
        {/each}
      </svg>
    {:else if tab === 'reading'}
      {@const zeroY = yLin(0, -0.6, 0.25)}
      <svg viewBox={`0 0 ${W} ${H}`} class="w-full min-w-[500px] h-auto" role="img" aria-label={isEn ? 'Reading Edition newest minus suggested' : 'Reading Edition newest минус suggested'}>
        <line x1={padL} y1={zeroY} x2={W - padR} y2={zeroY} stroke="#64748b" stroke-dasharray="4 4" stroke-width="1" />
        <text x={padL - 8} y={zeroY + 4} fill="#94a3b8" font-size="10" text-anchor="end" font-family="monospace">0.0</text>
        <text x={padL - 8} y={yLin(-0.3, -0.6, 0.25) + 4} fill="#94a3b8" font-size="10" text-anchor="end" font-family="monospace">-0.3</text>
        {#each readingRows as r, i (r.bucket)}
          {@const cx = xAt(i, readingRows.length)}
          {@const barTop = r.newest_minus_suggested >= 0 ? yLin(r.newest_minus_suggested, -0.6, 0.25) : zeroY}
          {@const barH = Math.abs(yLin(r.newest_minus_suggested, -0.6, 0.25) - zeroY)}
          <g role="presentation" onmouseenter={() => (hoveredIdx = i)} onmouseleave={() => (hoveredIdx = null)}>
            <rect x={cx - 34} y={barTop} width="68" height={Math.max(2, barH)} rx="6" fill="#22d3ee" fill-opacity="0.82" />
            <text x={cx} y={barTop + barH + 14} fill="#67e8f9" font-size="10" text-anchor="middle" font-family="monospace">{r.newest_minus_suggested.toFixed(3)}★</text>
            <text x={cx} y={H - 20} fill="#cbd5e1" font-size="10" text-anchor="middle" font-family="monospace">{r.bucket}</text>
            <text x={cx} y={H - 7} fill="#64748b" font-size="8.5" text-anchor="middle" font-family="monospace">n={r.n_paired}</text>
          </g>
        {/each}
      </svg>
    {:else}
      {@const maxV = tab === 'low4' ? 32 : tab === 'std' ? 2.9 : 230}
      {@const unit = tab === 'low4' ? '%' : ''}
      {@const getN = (b) => tab === 'low4' ? b.newest_low4_pct : tab === 'std' ? b.newest_score_std : b.newest_mean_helpful}
      {@const getS = (b) => tab === 'low4' ? b.suggested_low4_pct : tab === 'std' ? b.suggested_score_std : b.suggested_mean_helpful}
      <svg viewBox={`0 0 ${W} ${H}`} class="w-full min-w-[500px] h-auto" role="img" aria-label={isEn ? 'Comparison of sort=newest and sort=suggested metrics' : 'Сравнение метрик sort=newest и sort=suggested'}>
        {#each buckets as b, i (b.bucket)}
          {@const cx = xAt(i, buckets.length)}
          {@const nv = getN(b)}
          {@const sv = getS(b)}
          {@const nh = Math.max(2, (nv / maxV) * (H - padT - padB))}
          {@const sh = Math.max(2, (sv / maxV) * (H - padT - padB))}
          <g role="presentation" onmouseenter={() => (hoveredIdx = i)} onmouseleave={() => (hoveredIdx = null)}>
            <rect x={cx - 32} y={H - padB - nh} width="29" height={nh} rx="4" fill="#34d399" fill-opacity="0.88" />
            <rect x={cx + 3} y={H - padB - sh} width="29" height={sh} rx="4" fill="#fb7185" fill-opacity="0.88" />
            <text x={cx - 17.5} y={H - padB - nh - 5} fill="#6ee7b7" font-size="9" text-anchor="middle" font-family="monospace">{tab === 'std' ? nv.toFixed(2) : nv.toFixed(1)}{unit}</text>
            <text x={cx + 17.5} y={H - padB - sh - 5} fill="#fda4af" font-size="9" text-anchor="middle" font-family="monospace">{tab === 'std' ? sv.toFixed(2) : sv.toFixed(1)}{unit}</text>
            <text x={cx} y={H - 20} fill="#cbd5e1" font-size="10" text-anchor="middle" font-family="monospace">{b.bucket.split(' ')[0]}</text>
            <text x={cx} y={H - 7} fill="#64748b" font-size="8.5" text-anchor="middle" font-family="monospace">n={b.n_live_paired}</text>
          </g>
        {/each}
      </svg>
    {/if}
  </div>

  <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-slate-400">
    {#if tab === 'gap'}
      <div class="flex flex-wrap gap-3">
        <span><span class="inline-block w-3 h-0.5 bg-sky-400 align-middle mr-1"></span>{isEn ? 'Live HTML only (95% CI)' : 'Только live HTML (95% ДИ)'}</span>
        <span><span class="inline-block w-3 h-0.5 border-t-2 border-dashed border-amber-400 align-middle mr-1"></span>{isEn ? 'Mixed Jikan (v1.81)' : 'Смешанный Jikan (v1.81)'}</span>
      </div>
    {:else if tab === 'reading'}
      <span>{isEn ? 'Cross-corpus Reading Edition shows flat ~−0.28★ shift across 6–16+y.' : 'Reading Edition показывает плоский сдвиг ~−0.28★ на 6–16+y.'}</span>
    {:else}
      <div class="flex flex-wrap gap-3">
        <span><span class="inline-block w-2.5 h-2.5 rounded-sm bg-emerald-400 align-middle mr-1"></span>sort=newest</span>
        <span><span class="inline-block w-2.5 h-2.5 rounded-sm bg-rose-400 align-middle mr-1"></span>sort=suggested</span>
      </div>
    {/if}
    {#if hoveredIdx !== null && tab !== 'reading' && buckets[hoveredIdx]}
      {@const hb = buckets[hoveredIdx]}
      <span class="text-slate-200">{hb.bucket}: words {hb.newest_mean_words.toFixed(0)}/{hb.suggested_mean_words.toFixed(0)} · helpful {hb.newest_mean_helpful.toFixed(1)}/{hb.suggested_mean_helpful.toFixed(1)}</span>
    {/if}
  </div>
</div>
