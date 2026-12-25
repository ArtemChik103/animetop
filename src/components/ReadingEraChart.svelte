<script>
  let { report = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  const COLORS = {
    anime: '#818cf8',
    manga: '#22d3ee',
    light_novel: '#fbbf24',
    manhwa: '#fb7185',
    manhua: '#34d399',
    web_novel: '#e879f9',
  };
  const LABELS = {
    anime: 'Anime',
    manga: 'Manga',
    light_novel: 'Light Novel',
    manhwa: 'Manhwa',
    manhua: 'Manhua',
    web_novel: 'Web Novel',
  };

  let enabled = $state(/** @type {Record<string, boolean>} */ ({
    anime: true,
    manga: true,
    light_novel: true,
    manhwa: true,
    manhua: true,
    web_novel: false,
  }));

  const eras = $derived(Array.isArray(report?.eras) ? report.eras : []);
  const W = 620;
  const H = 220;
  const PL = 42;
  const PR = 20;
  const PT = 16;
  const PB = 34;
  const minY = 6.8;
  const maxY = 9.0;

  /** @param {number} idx */
  const sx = (idx) => PL + (eras.length > 1 ? (idx / (eras.length - 1)) * (W - PL - PR) : (W - PL - PR) / 2);
  /** @param {number} val */
  const sy = (val) => H - PB - ((Math.max(minY, Math.min(maxY, val)) - minY) / (maxY - minY)) * (H - PT - PB);

  /** @param {string} cat */
  function buildPoints(cat) {
    const pts = [];
    eras.forEach((e, i) => {
      const s = e.series?.[cat];
      if (s && s.n >= 3 && s.mean_cqi != null) {
        pts.push(`${sx(i).toFixed(1)},${sy(Number(s.mean_cqi)).toFixed(1)}`);
      }
    });
    return pts.join(' ');
  }
</script>

{#if report && eras.length > 0}
  <section id="reading-era-evolution" class="rounded-3xl border border-slate-800 bg-slate-900/85 p-5 sm:p-6 space-y-4 shadow-xl">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-cyan-300">
          {isEn ? 'Cross-Media Era Comparison (n≥3 per era)' : 'Эволюция эпох: Аниме vs Чтение (n≥3)'}
        </div>
        <h2 class="text-lg sm:text-xl font-black text-white mt-0.5">
          {isEn ? 'Peak Eras: Manga vs Light Novels vs Manhwa vs Anime' : 'Пиковые эпохи: манга, ранобэ, манхва, маньхуа и аниме'}
        </h2>
      </div>
      <div class="flex flex-wrap gap-1.5 text-[11px] font-mono">
        {#each report.categories || [] as cat (cat)}
          <button
            type="button"
            onclick={() => (enabled[cat] = !enabled[cat])}
            class="inline-flex items-center gap-1.5 rounded-lg border px-2 py-1 cursor-pointer transition {enabled[cat] ? 'border-slate-500 bg-slate-800 text-white' : 'border-slate-800 bg-slate-950 text-slate-400 line-through'}"
          >
            <span class="inline-block w-2 h-2 rounded-full" style="background:{COLORS[cat] || '#94a3b8'}"></span>
            {LABELS[cat] || cat}
          </button>
        {/each}
      </div>
    </div>

    <div class="rounded-2xl border border-slate-800 bg-slate-950/85 p-3 overflow-x-auto">
      <svg viewBox="0 0 {W} {H}" class="w-full h-auto max-h-64" role="img" aria-label={isEn ? 'Cross-media mean Honest CQI by era' : 'Средний Honest CQI по эпохам и форматам'}>
        {#each [7.0, 7.5, 8.0, 8.5, 9.0] as tick (tick)}
          <line x1={PL} y1={sy(tick)} x2={W - PR} y2={sy(tick)} stroke="#1e293b" stroke-dasharray="3 3" />
          <text x={PL - 6} y={sy(tick) + 3} text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">{tick.toFixed(1)}</text>
        {/each}
        {#each eras as e, idx (e.era)}
          <text x={sx(idx)} y={H - 12} text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="monospace">{e.era}</text>
        {/each}
        {#each report.categories || [] as cat (cat)}
          {#if enabled[cat]}
            {@const pts = buildPoints(cat)}
            {#if pts}
              <polyline fill="none" stroke={COLORS[cat] || '#94a3b8'} stroke-width="2.2" stroke-linejoin="round" points={pts} />
              {#each eras as e, idx (e.era)}
                {@const s = e.series?.[cat]}
                {#if s && s.n >= 3 && s.mean_cqi != null}
                  <circle cx={sx(idx)} cy={sy(Number(s.mean_cqi))} r="3.4" fill={COLORS[cat] || '#94a3b8'} stroke="#0f172a" stroke-width="1">
                    <title>{LABELS[cat] || cat} {e.era}: {s.mean_cqi} (n={s.n})</title>
                  </circle>
                {/if}
              {/each}
            {/if}
          {/if}
        {/each}
      </svg>
    </div>

    {#if report.peaks}
      <div class="flex flex-wrap gap-2 font-mono text-[11px]">
        {#each Object.entries(report.peaks) as [cat, p] (cat)}
          <span class="rounded-xl border border-slate-800 bg-slate-950 px-2.5 py-1 text-slate-300">
            <span class="inline-block w-2 h-2 rounded-full mr-1" style="background:{COLORS[cat] || '#94a3b8'}"></span>
            <strong class="text-white">{LABELS[cat] || cat}</strong>: peak <span class="text-emerald-300">{p.era}</span> ({Number(p.mean_cqi).toFixed(2)}, n={p.n})
          </span>
        {/each}
      </div>
    {/if}
  </section>
{/if}
