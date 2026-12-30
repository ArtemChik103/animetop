<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { tr } from '../utils/i18n.js';

  let {
    animeList = [],
    globalCatalog = [],
    lang = 'en',
    onSelectAnime = null,
  } = $props();

  let scope = $state('global'); // 'collection' | 'global'
  let minSpanYears = $state(3);

  let pool = $derived(
    scope === 'global' && globalCatalog?.length > 0 ? globalCatalog : animeList
  );

  let entries = $derived.by(() => {
    const rows = [];
    for (const it of pool) {
      const tl = Array.isArray(it.rating_timeline) && it.rating_timeline.length >= 2
        ? it.rating_timeline
        : (Array.isArray(it.tl) ? it.tl.map((pt, idx) => ({ year: pt[0], mean: pt[1], count: Number((it.tl_c || [])[idx] ?? 0) })) : []);
      if (tl.length < 2) continue;
      const span = Number(tl[tl.length - 1].year) - Number(tl[0].year);
      if (span < minSpanYears) continue;
      const trend = Number(it.timeline_trend);
      if (!Number.isFinite(trend)) continue;
      const totalReviews = tl.reduce((acc, p) => acc + Number(p.count || 0), 0);
      if (totalReviews < 6) continue;
      rows.push({ item: it, tl, span, trend, totalReviews });
    }
    return rows;
  });

  let growers = $derived([...entries].filter((r) => r.trend > 0.05).sort((a, b) => b.trend - a.trend).slice(0, 15));
  let coolers = $derived([...entries].filter((r) => r.trend < -0.05).sort((a, b) => a.trend - b.trend).slice(0, 15));

  /** @param {Array<{year: number, mean: number, count: number}>} tl */
  function sparkPoints(tl) {
    const ys = tl.map((p) => Number(p.mean));
    const minY = Math.min(...ys) - 0.2;
    const maxY = Math.max(...ys) + 0.2;
    const spanY = Math.max(0.4, maxY - minY);
    return tl.map((p, i) => {
      const x = tl.length === 1 ? 60 : (i / (tl.length - 1)) * 120;
      const y = 32 - ((Number(p.mean) - minY) / spanY) * 28;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
  }
</script>

<div class="space-y-5">
  <div class="rounded-2xl border border-cyan-800/50 bg-gradient-to-r from-cyan-950/35 via-slate-900/90 to-emerald-950/30 p-5 shadow-xl">
    <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
      <div>
        <div class="inline-flex items-center gap-1.5 rounded-full bg-cyan-500/15 border border-cyan-500/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300 mb-2">
          {tr(lang, 'timeTestBadge')}
        </div>
        <h2 class="text-xl font-black text-white tracking-tight">{tr(lang, 'timeTestHeading')}</h2>
        <p class="text-xs text-slate-300 mt-1 max-w-2xl">
          {#if lang === 'en'}
            Dynamics of dated MAL reviews over time. Trend equals the difference between later and early year averages.
          {:else}
            Динамика реальных датированных рецензий MAL во времени. Тренд считается как разница средних последних и ранних лет.
          {/if}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 shrink-0">
        <div class="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
          <button
            type="button"
            onclick={() => (scope = 'global')}
            class="px-2.5 py-1 rounded-md font-semibold cursor-pointer {scope === 'global' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {tr(lang, 'timeTestScopeGlobal')}
          </button>
          <button
            type="button"
            onclick={() => (scope = 'collection')}
            class="px-2.5 py-1 rounded-md font-semibold cursor-pointer {scope === 'collection' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {tr(lang, 'timeTestScopeCol')}
          </button>
        </div>

        <select
          aria-label={lang === 'en' ? 'Minimum history span' : 'Минимальный интервал лет'}
          bind:value={minSpanYears}
          class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
        >
          <option value={2}>{lang === 'en' ? '≥ 2 years span' : '≥ 2 лет истории'}</option>
          <option value={3}>{lang === 'en' ? '≥ 3 years span' : '≥ 3 лет истории'}</option>
          <option value={5}>{lang === 'en' ? '≥ 5 years span' : '≥ 5 лет истории'}</option>
          <option value={10}>{lang === 'en' ? '≥ 10 years span' : '≥ 10 лет истории'}</option>
        </select>
      </div>
    </div>

    <div class="mt-3 text-[11px] font-mono text-slate-400">
      {lang === 'en' ? `Titles with ≥ ${minSpanYears} yrs:` : `Тайтлов с историей ≥ ${minSpanYears} лет:`} <strong class="text-white">{entries.length}</strong> •
      {lang === 'en' ? 'Risers:' : 'Выросли:'} <strong class="text-emerald-300">{growers.length}</strong> •
      {lang === 'en' ? 'Coolers:' : 'Остыли:'} <strong class="text-rose-300">{coolers.length}</strong>
    </div>
  </div>

  {#if entries.length === 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center text-sm text-slate-400">
      {lang === 'en'
        ? 'No titles with sufficient multi-year review history in this slice. Try "Full Catalog" or shorten the year span.'
        : 'Нет тайтлов с достаточной многолетней историей рецензий в текущем срезе. Попробуйте «Весь каталог» или уменьшите интервал лет.'}
    </div>
  {:else}
    <div class="grid grid-cols-1 xl:grid-cols-2 gap-5">
      <section class="space-y-3">
        <h3 class="text-sm font-extrabold uppercase tracking-wider text-emerald-300 flex items-center gap-2">
          <span class="h-2.5 w-2.5 rounded-full bg-emerald-400"></span>
          {tr(lang, 'timeTestGrowers')} ({growers.length})
        </h3>
        <div class="space-y-2.5">
          {#each growers as row (row.item.id)}
            {@const it = row.item}
            <div class="flex items-center gap-3 rounded-2xl border border-emerald-900/50 bg-slate-900/80 hover:border-emerald-500/60 p-3 transition">
              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(it)}
                class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-lg overflow-hidden"
                aria-label={`${lang === 'en' ? 'Open' : 'Открыть'} ${it.en}`}
              >
                <img
                  src={it.poster || it.image}
                  alt={it.en}
                  width="48"
                  height="68"
                  loading="lazy"
                  referrerpolicy="no-referrer"
                  onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)}
                  class="w-12 h-[68px] object-cover rounded-lg border border-slate-700 bg-slate-950"
                />
              </button>
              <div class="flex-1 min-w-0">
                <button
                  type="button"
                  onclick={() => onSelectAnime && onSelectAnime(it)}
                  class="block max-w-full text-left font-bold text-sm text-white hover:text-emerald-300 truncate bg-transparent border-0 p-0 cursor-pointer"
                >
                  {it.en}
                </button>
                <div class="text-[10px] font-mono text-slate-400 mt-0.5">
                  {row.tl[0].year}–{row.tl[row.tl.length - 1].year} • {row.totalReviews} {lang === 'en' ? 'rev.' : 'рец.'} • CQI {(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)}
                </div>
                <span class="inline-block mt-1 rounded bg-emerald-500/15 border border-emerald-500/30 px-1.5 py-0.5 text-[10px] font-mono font-bold text-emerald-300">
                  +{row.trend.toFixed(2)} {lang === 'en' ? `over ${row.span} yrs` : `за ${row.span} лет`}
                </span>
              </div>
              <svg viewBox="0 0 120 36" class="w-28 h-9 shrink-0" aria-hidden="true">
                <polyline points={sparkPoints(row.tl)} fill="none" stroke="#34d399" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </div>
          {/each}
        </div>
      </section>

      <section class="space-y-3">
        <h3 class="text-sm font-extrabold uppercase tracking-wider text-rose-300 flex items-center gap-2">
          <span class="h-2.5 w-2.5 rounded-full bg-rose-400"></span>
          {tr(lang, 'timeTestCoolers')} ({coolers.length})
        </h3>
        <div class="space-y-2.5">
          {#each coolers as row (row.item.id)}
            {@const it = row.item}
            <div class="flex items-center gap-3 rounded-2xl border border-rose-900/50 bg-slate-900/80 hover:border-rose-500/60 p-3 transition">
              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(it)}
                class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-lg overflow-hidden"
                aria-label={`${lang === 'en' ? 'Open' : 'Открыть'} ${it.en}`}
              >
                <img
                  src={it.poster || it.image}
                  alt={it.en}
                  width="48"
                  height="68"
                  loading="lazy"
                  referrerpolicy="no-referrer"
                  onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)}
                  class="w-12 h-[68px] object-cover rounded-lg border border-slate-700 bg-slate-950"
                />
              </button>
              <div class="flex-1 min-w-0">
                <button
                  type="button"
                  onclick={() => onSelectAnime && onSelectAnime(it)}
                  class="block max-w-full text-left font-bold text-sm text-white hover:text-rose-300 truncate bg-transparent border-0 p-0 cursor-pointer"
                >
                  {it.en}
                </button>
                <div class="text-[10px] font-mono text-slate-400 mt-0.5">
                  {row.tl[0].year}–{row.tl[row.tl.length - 1].year} • {row.totalReviews} {lang === 'en' ? 'rev.' : 'рец.'} • CQI {(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)}
                </div>
                <span class="inline-block mt-1 rounded bg-rose-500/15 border border-rose-500/30 px-1.5 py-0.5 text-[10px] font-mono font-bold text-rose-300">
                  {row.trend.toFixed(2)} {lang === 'en' ? `over ${row.span} yrs` : `за ${row.span} лет`}
                </span>
              </div>
              <svg viewBox="0 0 120 36" class="w-28 h-9 shrink-0" aria-hidden="true">
                <polyline points={sparkPoints(row.tl)} fill="none" stroke="#fb7185" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </div>
          {/each}
        </div>
      </section>
    </div>
  {/if}
</div>
