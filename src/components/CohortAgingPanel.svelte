<script>
  let { report = null, lang = 'ru', basePrefix = '' } = $props();
  const colors = ['#22d3ee', '#34d399', '#a78bfa', '#f59e0b'];
  let cohorts = $derived(report?.cohorts || []);

  /** @param {Array<any>} points */
  function poly(points) {
    return points
      .map((p) => {
        const x = 44 + (Number(p.age) / 5) * 392;
        const y = 96 - (Number(p.mean_delta) / 0.8) * 70;
        return `${x.toFixed(1)},${Math.max(12, Math.min(156, y)).toFixed(1)}`;
      })
      .join(' ');
  }
</script>

{#if cohorts.length > 0}
  <section class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-5" id="cohort-aging">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <div>
        <h2 class="text-lg font-black text-cyan-300">
          {lang === 'en' ? 'How Anime Ratings Age (2010–2024 Cohorts)' : 'Как стареют оценки аниме (когорты 2010–2024)'}
        </h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {lang === 'en'
            ? 'Mean review score shift relative to launch year (+0y → +5y+) from real timestamped reviews.'
            : 'Средний сдвиг оценки рецензий относительно года выхода (+0 → +5+ лет) по реальным датам отзывов.'}
        </p>
      </div>
      <div class="flex flex-wrap gap-3 text-[11px] font-mono">
        {#each cohorts as c, idx}
          <span style={`color:${colors[idx % colors.length]}`}>■ {c.cohort} (n={c.n_titles})</span>
        {/each}
      </div>
    </div>

    <svg viewBox="0 0 460 176" class="w-full h-44" role="img" aria-label="Cohort rating aging curves">
      <line x1="44" y1="96" x2="438" y2="96" stroke="#475569" stroke-width="1" stroke-dasharray="4 3" />
      {#each cohorts as c, idx}
        <polyline fill="none" stroke={colors[idx % colors.length]} stroke-width="2.5" stroke-linejoin="round" points={poly(c.points || [])} />
      {/each}
      {#each [0, 1, 2, 3, 4, 5] as a}
        <text x={44 + (a / 5) * 392} y="168" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">{a === 5 ? '+5y+' : `+${a}y`}</text>
      {/each}
      <text x="40" y="99" text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">0.0</text>
      <text x="40" y="29" text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">+0.8</text>
      <text x="40" y="156" text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">−0.7</text>
    </svg>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
      <div class="rounded-xl border border-emerald-900/50 bg-emerald-950/20 p-4 space-y-2">
        <div class="font-bold uppercase tracking-wider text-emerald-400 text-[11px]">
          {lang === 'en' ? 'Aged Like Fine Wine' : 'Выдержали проверку временем'}
        </div>
        {#each (report.aged_like_wine || []).slice(0, 6) as t}
          <div class="flex items-center justify-between gap-2">
            <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${t.mal_id}/`} class="truncate text-slate-200 hover:text-emerald-300">
              {lang === 'en' ? t.en : (t.ru || t.en)} ({t.year})
            </a>
            <span class="font-mono font-bold text-emerald-400 shrink-0">+{t.drift.toFixed(2)}</span>
          </div>
        {/each}
      </div>
      <div class="rounded-xl border border-rose-900/50 bg-rose-950/20 p-4 space-y-2">
        <div class="font-bold uppercase tracking-wider text-rose-400 text-[11px]">
          {lang === 'en' ? 'Post-Hype Cooling' : 'Остыли после хайпа'}
        </div>
        {#each (report.post_hype_fade || []).slice(0, 6) as t}
          <div class="flex items-center justify-between gap-2">
            <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${t.mal_id}/`} class="truncate text-slate-200 hover:text-rose-300">
              {lang === 'en' ? t.en : (t.ru || t.en)} ({t.year})
            </a>
            <span class="font-mono font-bold text-rose-400 shrink-0">{t.drift.toFixed(2)}</span>
          </div>
        {/each}
      </div>
    </div>
  </section>
{/if}
