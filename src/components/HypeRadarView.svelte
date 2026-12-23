<script>
  let { animeList = [], globalCatalog = [], lang = 'ru', onSelectAnime = null } = $props();
  const isEn = $derived(lang === 'en');
  let scope = $state('global'); // 'global' | 'collection'
  let pool = $derived(scope === 'global' && globalCatalog.length > 0 ? globalCatalog : animeList);

  let points = $derived.by(() => {
    /** @type {Array<{ it: any, x: number, y: number, gap: number, trend: number, war: boolean, quad: string }>} */
    const out = [];
    for (const it of pool) {
      const c = it.cultural || {};
      const ez = c.z_east ?? it.east_z;
      const wz = c.z_west ?? it.west_z;
      const hasEW = ez != null && wz != null;
      const gap = hasEW ? Number(ez) - Number(wz) : Number(it.delta ?? 0) * 1.4;
      const trend = Number(it.timeline_trend ?? 0);
      const war = Boolean(it.is_review_bombed) || Number(it.cross_sigma ?? 0) >= 1.5;
      if (!hasEW && !it.timeline_trend) continue;
      let quad = 'timeless';
      if (trend >= 0.01 && gap >= -0.05) quad = 'timeless';
      else if (trend < 0.01 && gap >= 0.2) quad = 'sleeper';
      else if (trend < -0.03 && gap < 0.2) quad = 'hype';
      else quad = war || gap < -0.25 ? 'polarizing' : 'timeless';
      out.push({
        it,
        x: Math.max(-2.2, Math.min(2.2, gap)),
        y: Math.max(-0.5, Math.min(0.5, trend)),
        gap,
        trend,
        war,
        quad,
      });
    }
    return out;
  });

  const quadMeta = $derived([
    {
      id: 'timeless',
      title: isEn ? 'Timeless Classics' : 'Шедевры на все времена',
      desc: isEn ? 'Stable or rising ratings + Eastern acclaim' : 'Стабильный/растущий тренд + высокий Восток',
      color: 'border-emerald-700/60 bg-emerald-950/25',
      text: 'text-emerald-300',
      rows: [...points].filter((p) => p.quad === 'timeless').sort((a, b) => Number(b.it.cqi_rank ?? 0) - Number(a.it.cqi_rank ?? 0)).slice(0, 6),
    },
    {
      id: 'sleeper',
      title: isEn ? 'Hidden Sleepers' : 'Скрытая классика',
      desc: isEn ? 'Loved far more by connoisseurs than MAL' : 'Знатоки ценят сильно выше массового MAL',
      color: 'border-cyan-700/60 bg-cyan-950/25',
      text: 'text-cyan-300',
      rows: [...points].filter((p) => p.quad === 'sleeper').sort((a, b) => b.gap - a.gap).slice(0, 6),
    },
    {
      id: 'hype',
      title: isEn ? 'Cooled Hype' : 'Перегретый хайп',
      desc: isEn ? 'Review score slope trending down over years' : 'Наклон оценок рецензий идёт вниз со временем',
      color: 'border-rose-700/60 bg-rose-950/25',
      text: 'text-rose-300',
      rows: [...points].filter((p) => p.quad === 'hype').sort((a, b) => a.trend - b.trend).slice(0, 6),
    },
    {
      id: 'polarizing',
      title: isEn ? 'Polarizing Cults' : 'Спорные культы',
      desc: isEn ? 'Big East/West gap or high rating polarization' : 'Сильный раскол Восток/Запад или поляризация',
      color: 'border-amber-700/60 bg-amber-950/25',
      text: 'text-amber-300',
      rows: [...points].filter((p) => p.quad === 'polarizing').sort((a, b) => Math.abs(b.gap) - Math.abs(a.gap)).slice(0, 6),
    },
  ]);

  const toSx = (/** @type {number} */ v) => 60 + ((v + 2.2) / 4.4) * 620;
  const toSy = (/** @type {number} */ v) => 270 - ((v + 0.5) / 1.0) * 230;
  const QUAD_FILL = { timeless: '#34d399', sleeper: '#22d3ee', hype: '#fb7185', polarizing: '#fbbf24' };
</script>

<div class="space-y-5">
  <div class="rounded-2xl border border-rose-800/50 bg-gradient-to-r from-rose-950/30 via-slate-900/90 to-emerald-950/30 p-5 shadow-xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-rose-300 mb-1">
          {isEn ? 'Hype & Overrating Radar • 2×2 Map' : 'Радар хайпа и переоценёнок • Карта 2×2'}
        </div>
        <h2 class="text-xl font-black text-white">
          {isEn ? 'East−West Gap × Longitudinal Review Trend' : 'Разрыв Восток−Запад × Тренд рецензий во времени'}
        </h2>
        <p class="text-xs text-slate-400 mt-1">
          {isEn
            ? `Plotted across ${points.length} titles with observed East/West or multi-year review timelines.`
            : `Построено по ${points.length} тайтлам с наблюдаемыми оценками Восток/Запад или многолетними таймлайнами рецензий.`}
        </p>
      </div>
      <div class="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
        <button type="button" onclick={() => (scope = 'global')} class="px-2.5 py-1 rounded font-semibold cursor-pointer {scope === 'global' ? 'bg-indigo-600 text-white' : 'text-slate-400'}">
          {isEn ? 'Full Archive' : 'Весь архив'}
        </button>
        <button type="button" onclick={() => (scope = 'collection')} class="px-2.5 py-1 rounded font-semibold cursor-pointer {scope === 'collection' ? 'bg-indigo-600 text-white' : 'text-slate-400'}">
          {isEn ? 'Collection' : 'Коллекция'}
        </button>
      </div>
    </div>

    <div class="mt-4 overflow-x-auto">
      <svg viewBox="0 0 720 310" class="w-full min-w-[540px] h-auto rounded-xl bg-slate-950/80 border border-slate-800" role="img" aria-label="Hype and overrating 2x2 scatter map">
        <line x1={toSx(0)} y1="30" x2={toSx(0)} y2="280" stroke="#334155" stroke-dasharray="4 4" />
        <line x1="50" y1={toSy(0)} x2="690" y2={toSy(0)} stroke="#334155" stroke-dasharray="4 4" />
        <text x="64" y="48" fill="#fbbf24" font-size="10" font-family="monospace">{isEn ? 'WEST-FAVORED / RISING' : 'ЗАПАД / РОСТ'}</text>
        <text x="676" y="48" text-anchor="end" fill="#34d399" font-size="10" font-family="monospace">{isEn ? 'TIMELESS CLASSICS' : 'НА ВСЕ ВРЕМЕНА'}</text>
        <text x="64" y="272" fill="#fb7185" font-size="10" font-family="monospace">{isEn ? 'COOLED HYPE' : 'ПЕРЕГРЕТЫЙ ХАЙП'}</text>
        <text x="676" y="272" text-anchor="end" fill="#22d3ee" font-size="10" font-family="monospace">{isEn ? 'HIDDEN SLEEPERS' : 'СКРЫТАЯ КЛАССИКА'}</text>
        {#each points.slice(0, 350) as pt (pt.it.mal_id || pt.it.id)}
          <circle
            cx={toSx(pt.x).toFixed(1)}
            cy={toSy(pt.y).toFixed(1)}
            r="4"
            fill={QUAD_FILL[pt.quad] || '#818cf8'}
            fill-opacity="0.72"
            class="cursor-pointer"
            role="button"
            tabindex="0"
            aria-label={`${pt.it.en} (CQI ${Number(pt.it.cqi_rank ?? 0).toFixed(2)})`}
            onclick={() => onSelectAnime?.(pt.it)}
            onkeydown={(e) => e.key === 'Enter' && onSelectAnime?.(pt.it)}
          >
            <title>{`${pt.it.en}: gap=${pt.gap.toFixed(2)}, trend=${pt.trend.toFixed(3)}, CQI=${Number(pt.it.cqi_rank ?? 0).toFixed(2)}`}</title>
          </circle>
        {/each}
        <text x="370" y="300" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">Z_East − Z_West →</text>
        <text x="18" y="155" transform="rotate(-90 18 155)" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">timeline_trend →</text>
      </svg>
    </div>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
    {#each quadMeta as q (q.id)}
      <section class={`rounded-2xl border ${q.color} p-4 space-y-2.5 shadow-lg`}>
        <div>
          <h3 class={`text-sm font-black ${q.text}`}>{q.title}</h3>
          <p class="text-[11px] text-slate-400">{q.desc}</p>
        </div>
        <div class="space-y-1.5">
          {#each q.rows as r (r.it.mal_id || r.it.id)}
            <button
              type="button"
              onclick={() => onSelectAnime?.(r.it)}
              class="w-full flex items-center justify-between gap-2 rounded-lg bg-slate-950/75 hover:bg-slate-900 border border-slate-800/80 px-3 py-1.5 text-left text-xs cursor-pointer transition"
            >
              <span class="truncate text-slate-200 font-semibold">{r.it.en}</span>
              <span class="font-mono text-[10px] shrink-0 text-slate-300">
                gap {r.gap >= 0 ? '+' : ''}{r.gap.toFixed(2)} • tr {r.trend >= 0 ? '+' : ''}{r.trend.toFixed(2)}
              </span>
            </button>
          {/each}
        </div>
      </section>
    {/each}
  </div>
</div>
