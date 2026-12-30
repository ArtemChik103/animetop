<script>
  let {
    inflation = null,
    studioSpec = null,
    divisive = null,
    lengthFormat = null,
    sequelDecay = null,
    absaImpact = null,
    lang = 'ru',
    basePrefix = '',
  } = $props();

  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');
  const cleanBase = $derived((basePrefix || '').replace(/\/+$/, ''));

  let specMode = $state('top'); // 'top' | 'volume'
  let divTab = $state('east'); // 'east' | 'west' | 'overall'

  const CORE_GENRES = ['Action', 'Adventure', 'Comedy', 'Drama', 'Fantasy', 'Romance', 'Sci-Fi', 'Supernatural'];

  const DECADE_LABELS = {
    '1980s_and_earlier': '≤1980s',
    '1990s': '1990s',
    '2000s': '2000s',
    '2010s': '2010s',
    '2020s': '2020s',
  };

  const studioList = $derived.by(() => {
    const src = specMode === 'volume' ? (studioSpec?.by_volume || []) : (studioSpec?.by_cqi || []);
    return src.slice(0, 12);
  });

  const divRows = $derived.by(() => {
    if (!divisive) return [];
    if (divTab === 'west') return (divisive.west_favored_outliers || []).slice(0, 10);
    if (divTab === 'overall') return (divisive.most_divisive_overall || []).slice(0, 10);
    return (divisive.east_cult_classics || []).slice(0, 10);
  });

  /** @param {number | null | undefined} val */
  function cellColor(val) {
    if (val == null) return 'bg-slate-950/40 text-slate-600';
    if (val >= 0.16) return 'bg-emerald-500/35 text-emerald-100';
    if (val >= 0.06) return 'bg-emerald-500/20 text-emerald-200';
    if (val <= -0.16) return 'bg-rose-500/35 text-rose-100';
    if (val <= -0.06) return 'bg-rose-500/20 text-rose-200';
    return 'bg-slate-800/70 text-slate-200';
  }

  /** @param {any} st @param {string} genre */
  function findPair(st, genre) {
    return (st?.genres || []).find((/** @type {any} */ g) => g.genre === genre) || null;
  }

  /** @param {number | null | undefined} v */
  function fmtSigned(v, digits = 2) {
    if (v == null || Number.isNaN(Number(v))) return '—';
    const n = Number(v);
    return `${n >= 0 ? '+' : ''}${n.toFixed(digits)}`;
  }

  const TREND_ERAS = ['1990s', '2000s', '2010s', '2020s'];
  function trendPoints(sourceRows, key) {
    const map = new Map((sourceRows || []).map((/** @type {any} */ r) => [r.decade, r[key]]));
    const minY = 6.3;
    const maxY = 8.6;
    const pts = [];
    for (let i = 0; i < TREND_ERAS.length; i++) {
      const val = map.get(TREND_ERAS[i]);
      if (val == null) continue;
      const x = 60 + (i / (TREND_ERAS.length - 1)) * 520;
      const y = 165 - ((Math.max(minY, Math.min(maxY, Number(val))) - minY) / (maxY - minY)) * 130;
      pts.push({ x, y, v: Number(val), era: TREND_ERAS[i] });
    }
    return pts;
  }
  const animeBgmPts = $derived(trendPoints(inflation?.anime_rows, 'bangumi_mean'));
  const readBgmPts = $derived(trendPoints(inflation?.reading_rows, 'bangumi_mean'));
  const animeAlPts = $derived(trendPoints(inflation?.anime_rows, 'anilist_mean'));
  const readAlPts = $derived(trendPoints(inflation?.reading_rows, 'anilist_mean'));
  const toPolyline = (pts) => pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
</script>

{#if inflation}
  <section id="reading-vs-anime-inflation" class="rounded-2xl border border-cyan-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div>
      <span class="inline-flex items-center rounded-full border border-cyan-500/35 bg-cyan-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300">
        {isEn ? `Opposite Sign • Reading n=${inflation.reading_total_dated} vs Anime n=${inflation.anime_total}` : `Обратный знак • Чтение n=${inflation.reading_total_dated} vs Аниме n=${inflation.anime_total}`}
      </span>
      <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
        {isEn ? 'Reading vs Anime Score Trends (1990s → 2020s)' : 'Тренды оценок: Чтение vs Аниме (1990-е → 2020-е)'}
      </h2>
      <p class="text-xs text-slate-300 mt-1 max-w-3xl">
        {isEn
          ? 'Descriptive cross-era contrast: while observed Anime platform averages climb from the 1990s to the 2020s, Reading Edition shows the opposite slope on AniList, Bangumi, and Honest CQI.'
          : 'Описательное сравнение эпох: средние баллы аниме на платформах растут от 1990-х к 2020-м, тогда как в Reading Edition на AniList, Bangumi и Honest CQI наблюдается обратный наклон.'}
      </p>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs font-mono">
      {#each [['anilist', 'AniList'], ['bangumi', 'Bangumi'], ['cqi', 'Honest CQI']] as [key, lbl]}
        {@const c = inflation.comparable_1990s_to_2020s?.[key] || {}}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 space-y-1.5">
          <div class="font-sans font-bold text-slate-200">{lbl} (1990s → 2020s)</div>
          <div class="flex justify-between">
            <span class="text-slate-400">{isEn ? 'Anime' : 'Аниме'}</span>
            <strong class="text-emerald-400">{fmtSigned(c.anime_1990s_to_2020s, 3)}</strong>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-400">{isEn ? 'Reading' : 'Чтение'}</span>
            <strong class="text-rose-400">{fmtSigned(c.reading_1990s_to_2020s, 3)}</strong>
          </div>
        </div>
      {/each}
    </div>

    <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3 sm:p-4 space-y-2">
      <div class="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono">
        <span class="font-sans font-semibold text-slate-200">{isEn ? '1990s → 2020s Observed Platform Means (Anime solid vs Reading dashed)' : 'Средние баллы платформ 1990-е → 2020-е (аниме сплошная, чтение пунктир)'}</span>
        <div class="flex flex-wrap gap-3">
          <span class="text-rose-300">— Bangumi</span>
          <span class="text-cyan-300">— AniList</span>
        </div>
      </div>
      <svg viewBox="0 0 640 198" class="w-full h-auto max-h-56 overflow-visible" role="img" aria-label={isEn ? 'Anime vs Reading decade trends on Bangumi and AniList' : 'Тренды аниме и чтения по десятилетиям на Bangumi и AniList'}>
        {#each [6.5, 7.0, 7.5, 8.0, 8.5] as tick (tick)}
          {@const ty = 165 - ((tick - 6.3) / 2.3) * 130}
          <line x1="50" y1={ty} x2="590" y2={ty} stroke="#1e293b" stroke-width="1" />
          <text x="42" y={ty + 3} text-anchor="end" fill="#64748b" font-size="10" font-family="monospace">{tick.toFixed(1)}</text>
        {/each}
        {#each TREND_ERAS as era, i (era)}
          {@const tx = 60 + (i / (TREND_ERAS.length - 1)) * 520}
          <text x={tx} y="186" text-anchor="middle" fill="#cbd5e1" font-size="11" font-family="monospace">{era}</text>
        {/each}
        <polyline fill="none" stroke="#fb7185" stroke-width="2.5" points={toPolyline(animeBgmPts)} />
        <polyline fill="none" stroke="#fb7185" stroke-width="2.5" stroke-dasharray="6 4" points={toPolyline(readBgmPts)} />
        <polyline fill="none" stroke="#22d3ee" stroke-width="2.5" points={toPolyline(animeAlPts)} />
        <polyline fill="none" stroke="#22d3ee" stroke-width="2.5" stroke-dasharray="6 4" points={toPolyline(readAlPts)} />
        {#each animeBgmPts as p (p.era)}
          <circle cx={p.x} cy={p.y} r="3.5" fill="#fb7185" />
        {/each}
        {#each readBgmPts as p (p.era)}
          <circle cx={p.x} cy={p.y} r="3.5" fill="#0f172a" stroke="#fb7185" stroke-width="2" />
        {/each}
        {#each animeAlPts as p (p.era)}
          <circle cx={p.x} cy={p.y} r="3.5" fill="#22d3ee" />
        {/each}
        {#each readAlPts as p (p.era)}
          <circle cx={p.x} cy={p.y} r="3.5" fill="#0f172a" stroke="#22d3ee" stroke-width="2" />
        {/each}
      </svg>
    </div>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div tabindex="0" role="region" aria-label={isEn ? 'Reading decade means table' : 'Таблица средних оценок чтения по десятилетиям'} class="overflow-x-auto rounded-xl border border-slate-800">
      <table class="w-full text-xs text-left font-mono">
        <thead class="bg-slate-950 text-[10px] uppercase text-slate-400">
          <tr>
            <th scope="col" class="px-3 py-2">{isEn ? 'Era' : 'Эпоха'}</th>
            <th scope="col" class="px-2 py-2 text-right">n</th>
            <th scope="col" class="px-2 py-2 text-right">AniList</th>
            <th scope="col" class="px-2 py-2 text-right">Shikimori</th>
            <th scope="col" class="px-2 py-2 text-right">Bangumi</th>
            <th scope="col" class="px-2 py-2 text-right">MangaDex</th>
            <th scope="col" class="px-3 py-2 text-right">CQI</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/70">
          {#each inflation.reading_rows || [] as row (row.decade)}
            <tr class="hover:bg-slate-800/35">
              <th scope="row" class="px-3 py-2 text-white font-semibold">{DECADE_LABELS[row.decade] || row.decade}</th>
              <td class="px-2 py-2 text-right text-slate-300">{row.n}</td>
              <td class="px-2 py-2 text-right text-cyan-200">{row.anilist_mean?.toFixed(2) ?? '—'}</td>
              <td class="px-2 py-2 text-right text-slate-200">{row.shikimori_mean?.toFixed(2) ?? '—'}</td>
              <td class="px-2 py-2 text-right text-rose-200">{row.bangumi_mean?.toFixed(2) ?? '—'}</td>
              <td class="px-2 py-2 text-right text-amber-200">{row.mangadex_mean?.toFixed(2) ?? '—'}</td>
              <td class="px-3 py-2 text-right font-bold text-emerald-400">{row.cqi_rank_mean?.toFixed(2) ?? '—'}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="text-[11px] font-mono text-slate-400">
      {isEn ? 'Reading slopes/dec:' : 'Наклон чтения/дес.:'}
      Bangumi {fmtSigned(inflation.reading_trends?.bangumi?.slope_per_decade, 3)} (ρ={fmtSigned(inflation.reading_trends?.bangumi?.spearman_year_vs_score, 3)}) •
      AniList {fmtSigned(inflation.reading_trends?.anilist?.slope_per_decade, 3)} •
      CQI {fmtSigned(inflation.reading_trends?.cqi_rank?.slope_per_decade, 3)}
    </p>
  </section>
{/if}

{#if studioSpec && (studioSpec.by_cqi?.length || 0) > 0}
  <section id="studio-genre-specialization" class="rounded-2xl border border-indigo-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <span class="inline-flex items-center rounded-full border border-indigo-500/35 bg-indigo-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-indigo-300">
          {isEn ? `Empirical Bayes (k=${studioSpec.shrink_k}) • ${studioSpec.studios_count} Studios / ${studioSpec.pairs_count} Pairs` : `Байесовское сжатие (k=${studioSpec.shrink_k}) • ${studioSpec.studios_count} студий / ${studioSpec.pairs_count} пар`}
        </span>
        <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
          {isEn ? 'Studio × Genre Specialization Matrix' : 'Матрица специализации студий по жанрам'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-3xl">
          {isEn
            ? 'Within-studio specialization relative to each studio’s own average and the genre baseline (min 10 titles per studio, min 3 per pair).'
            : 'Специализация студии относительно её собственного среднего и базового уровня жанра (минимум 10 тайтлов на студию, 3 на пару).'}
        </p>
      </div>
      <div class="flex gap-1.5 text-xs shrink-0">
        <button type="button" onclick={() => (specMode = 'top')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {specMode === 'top' ? 'border-indigo-400 bg-indigo-950/60 text-indigo-100' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Top CQI' : 'Топ CQI'}</button>
        <button type="button" onclick={() => (specMode = 'volume')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {specMode === 'volume' ? 'border-indigo-400 bg-indigo-950/60 text-indigo-100' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Largest (n)' : 'Крупнейшие (n)'}</button>
      </div>
    </div>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div tabindex="0" role="region" aria-label={isEn ? 'Studio by genre specialization heatmap' : 'Тепловая карта специализации студий по жанрам'} class="overflow-x-auto rounded-xl border border-slate-800">
      <table class="w-full text-[11px] font-mono border-collapse">
        <thead class="bg-slate-950 text-[10px] uppercase text-slate-400">
          <tr>
            <th scope="col" class="px-3 py-2 text-left whitespace-nowrap">{isEn ? 'Studio' : 'Студия'}</th>
            {#each CORE_GENRES as g (g)}
              <th scope="col" class="px-2 py-2 text-center whitespace-nowrap">{g === 'Supernatural' ? 'Supernat.' : g}</th>
            {/each}
            <th scope="col" class="px-3 py-2 text-left whitespace-nowrap">{isEn ? 'Signature' : 'Сильный'}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/70">
          {#each studioList as st (st.studio)}
            <tr>
              <th scope="row" class="px-3 py-2 text-left font-sans font-semibold text-white whitespace-nowrap">
                <a href={`${cleanBase}${lp}/catalog/?studio=${encodeURIComponent(st.studio)}`} class="hover:text-cyan-300 hover:underline">{st.studio}</a>
                <span class="font-mono text-[10px] text-slate-400 ml-1">({st.total_titles})</span>
              </th>
              {#each CORE_GENRES as g (g)}
                {@const cell = findPair(st, g)}
                <td class="px-1.5 py-1.5 text-center">
                  {#if cell}
                    <span title={`${st.studio} × ${g}: n=${cell.n}, CQI ${cell.mean_cqi}`} class="inline-block w-full rounded px-1.5 py-1 font-bold {cellColor(cell.eb_specialization)}">
                      {fmtSigned(cell.eb_specialization, 2)}
                    </span>
                  {:else}
                    <span class="text-slate-600">·</span>
                  {/if}
                </td>
              {/each}
              <td class="px-3 py-2 text-left whitespace-nowrap text-emerald-300 font-semibold">
                {st.signature_genre?.genre || '—'}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
{/if}

{#if divisive}
  <section id="most-divisive" class="rounded-2xl border border-rose-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <span class="inline-flex items-center rounded-full border border-rose-500/35 bg-rose-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-rose-300">
          {isEn ? `Notable ≥25k Members • n=${divisive.notable_count} / ${divisive.total_eligible}` : `Заметные ≥25 тыс. зрителей • n=${divisive.notable_count} / ${divisive.total_eligible}`}
        </span>
        <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
          {isEn ? 'Most Divisive & Culturally Polarizing (1960–2026)' : 'Самые спорные и культурно полярные (1960–2026)'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-3xl">
          {isEn
            ? 'Titles where East and West diverge sharply or where blind Qwen and Gemini 5D review audits strongly disagree.'
            : 'Тайтлы с наибольшим разрывом Восток − Запад или максимальным расхождением между слепыми аудитами Qwen и Gemini.'}
        </p>
      </div>
      <div class="flex flex-wrap gap-1.5 text-xs shrink-0">
        <button type="button" onclick={() => (divTab = 'east')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {divTab === 'east' ? 'border-emerald-400 bg-emerald-950/60 text-emerald-100' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'East Cult (+)' : 'Культ Востока (+)'}</button>
        <button type="button" onclick={() => (divTab = 'west')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {divTab === 'west' ? 'border-rose-400 bg-rose-950/60 text-rose-100' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'West Fav (−)' : 'Выбор Запада (−)'}</button>
        <button type="button" onclick={() => (divTab = 'overall')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {divTab === 'overall' ? 'border-amber-400 bg-amber-950/60 text-amber-100' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Highest Div' : 'Индекс споров'}</button>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
      {#each divRows as r (r.mal_id)}
        <a href={`${cleanBase}${lp}/anime/${r.mal_id}/`} class="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/80 hover:border-rose-500/45 px-3 py-2.5 transition">
          <div class="min-w-0">
            <div class="font-semibold text-white truncate">{isEn ? r.en : (r.ru || r.en)}</div>
            <div class="text-[10px] font-mono text-slate-400">
              {r.year} • MAL {Number(r.mal_score).toFixed(2)} • CQI {Number(r.cqi_rank).toFixed(2)}{r.absa_mae != null ? ` • MAE ${Number(r.absa_mae).toFixed(2)}` : ''}
            </div>
          </div>
          <div class="text-right font-mono shrink-0">
            <div class="font-bold {divTab === 'overall' ? 'text-amber-300' : (r.east_minus_west >= 0 ? 'text-emerald-400' : 'text-rose-400')}">
              {divTab === 'overall' ? `div ${Number(r.divisiveness_index).toFixed(2)}` : `E−W ${fmtSigned(r.east_minus_west, 2)}`}
            </div>
            <div class="text-[10px] text-slate-400">{Math.round(Number(r.members) / 1000)}k</div>
          </div>
        </a>
      {/each}
    </div>
  </section>
{/if}

{#if lengthFormat && (lengthFormat.by_length_bucket?.length || 0) > 0}
  <section id="length-format-effect" class="rounded-2xl border border-amber-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div>
      <span class="inline-flex items-center rounded-full border border-amber-500/35 bg-amber-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300">
        {isEn ? `Length & Format Audit • n=${lengthFormat.total_titles}` : `Длина и формат • n=${lengthFormat.total_titles}`}
      </span>
      <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
        {isEn ? 'Episode Length, Format & Sequel Effect (1960–2026)' : 'Влияние длины, формата и статуса сиквела (1960–2026)'}
      </h2>
      <p class="text-xs text-slate-300 mt-1 max-w-3xl">
        {isEn
          ? 'How episode count, movie format, and sequel status relate to Honest CQI, raw MAL score, retention, and East−West taste gap.'
          : 'Как число серий, формат фильма и статус сиквела связаны с Honest CQI, баллом MAL, удержанием и разрывом Восток−Запад.'}
      </p>
    </div>

    {#if lengthFormat.standalone_vs_sequel}
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono">
        {#each [['standalone', isEn ? 'Standalone / Entry' : 'Самостоятельные / старт', 'text-cyan-300'], ['sequel', isEn ? 'Sequel / Continuation' : 'Сиквелы / продолжения', 'text-amber-300']] as [k, lbl, col]}
          {@const s = lengthFormat.standalone_vs_sequel[k]}
          {#if s}
            <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 space-y-1">
              <div class="font-sans font-bold {col}">{lbl} <span class="text-slate-400 font-mono text-[10px]">(n={s.n})</span></div>
              <div class="flex flex-wrap gap-x-4 gap-y-1 text-[11px]">
                <span>CQI <strong class="text-emerald-400">{s.cqi_mean?.toFixed(3)}</strong></span>
                <span>MAL <strong class="text-slate-200">{s.mal_mean?.toFixed(3)}</strong></span>
                <span>Δ <strong class="text-indigo-300">{fmtSigned(s.delta_mean, 3)}</strong></span>
                <span>Ret <strong class="text-cyan-300">{s.retention_mean != null ? `${s.retention_mean.toFixed(1)}%` : '—'}</strong></span>
              </div>
            </div>
          {/if}
        {/each}
      </div>
    {/if}

    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div tabindex="0" role="region" aria-label={isEn ? 'Anime length bucket breakdown table' : 'Таблица распределения аниме по длине'} class="overflow-x-auto rounded-xl border border-slate-800">
      <table class="w-full text-xs text-left font-mono">
        <thead class="bg-slate-950 text-[10px] uppercase text-slate-400">
          <tr>
            <th scope="col" class="px-3 py-2">{isEn ? 'Length / Format' : 'Длина / формат'}</th>
            <th scope="col" class="px-2 py-2 text-right">n</th>
            <th scope="col" class="px-2 py-2 text-right">CQI</th>
            <th scope="col" class="px-2 py-2 text-right">MAL</th>
            <th scope="col" class="px-2 py-2 text-right">Δ</th>
            <th scope="col" class="px-2 py-2 text-right">E−W</th>
            <th scope="col" class="px-2 py-2 text-right">Ret</th>
            <th scope="col" class="px-3 py-2 text-right">{isEn ? 'Sequel %' : 'Сиквелы %'}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/70">
          {#each lengthFormat.by_length_bucket as row (row.bucket)}
            <tr class="hover:bg-slate-800/35">
              <th scope="row" class="px-3 py-2 font-sans font-semibold text-white whitespace-nowrap">{row.bucket}</th>
              <td class="px-2 py-2 text-right text-slate-300">{row.n}</td>
              <td class="px-2 py-2 text-right font-bold text-emerald-400">{row.cqi_mean?.toFixed(2) ?? '—'}</td>
              <td class="px-2 py-2 text-right text-slate-200">{row.mal_mean?.toFixed(2) ?? '—'}</td>
              <td class="px-2 py-2 text-right text-indigo-300">{fmtSigned(row.delta_mean, 2)}</td>
              <td class="px-2 py-2 text-right text-cyan-300">{fmtSigned(row.ew_gap_mean, 2)}</td>
              <td class="px-2 py-2 text-right text-amber-200">{row.retention_mean != null ? `${row.retention_mean.toFixed(1)}%` : '—'}</td>
              <td class="px-3 py-2 text-right text-slate-300">{row.sequel_share_pct}%</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
{/if}

{#if sequelDecay && (sequelDecay.by_step?.length || 0) > 0}
  {@const ov = sequelDecay.overall_paired || {}}
  <section id="within-franchise-sequel-decay" class="rounded-2xl border border-purple-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div>
      <span class="inline-flex items-center rounded-full border border-purple-500/35 bg-purple-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-purple-300">
        {isEn
          ? `Paired Within-IP • ${sequelDecay.franchises_count} Franchises / ${sequelDecay.paired_sequels_count} Sequels`
          : `Внутри одной франшизы • ${sequelDecay.franchises_count} франшиз / ${sequelDecay.paired_sequels_count} сиквелов`}
      </span>
      <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
        {isEn ? 'Within-Franchise Sequel Decay (S1 → S2 → S3 → S4+)' : 'Кривая сиквелов внутри франшизы (S1 → S2 → S3 → S4+)'}
      </h2>
      <p class="text-xs text-slate-300 mt-1 max-w-3xl">
        {isEn
          ? 'Controlling for the exact same IP: raw MAL climbs on surviving audiences while Honest CQI declines even after removing the explicit funnel attrition discount.'
          : 'Сравнение строго с собственным первым сезоном (S1): на MAL балл растёт из-за эффекта выжившего, а Honest CQI снижается даже без явного штрафа воронки.'}
      </p>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs font-mono">
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
        <div class="text-[10px] text-slate-400 font-sans">ΔMAL vs S1</div>
        <div class="text-lg font-black text-emerald-400">{fmtSigned(ov.mean_d_mal, 3)}</div>
        <div class="text-[10px] text-slate-400">[{ov.d_mal_ci95?.[0]}, {ov.d_mal_ci95?.[1]}]</div>
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
        <div class="text-[10px] text-slate-400 font-sans">{isEn ? 'ΔCQI raw vs S1' : 'ΔCQI итого vs S1'}</div>
        <div class="text-lg font-black text-rose-400">{fmtSigned(ov.mean_d_cqi, 3)}</div>
        <div class="text-[10px] text-slate-400">[{ov.d_cqi_ci95?.[0]}, {ov.d_cqi_ci95?.[1]}]</div>
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
        <div class="text-[10px] text-slate-400 font-sans">{isEn ? 'ΔCQI ex-funnel' : 'ΔCQI без воронки'}</div>
        <div class="text-lg font-black text-cyan-300">{fmtSigned(ov.mean_d_cqi_ex_discount, 3)}</div>
        <div class="text-[10px] text-slate-400">disc: −{Number(ov.mean_funnel_discount || 0).toFixed(3)}</div>
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
        <div class="text-[10px] text-slate-400 font-sans">{isEn ? 'Beat S1 (MAL / CQI)' : 'Выше S1 (MAL / CQI)'}</div>
        <div class="text-lg font-black text-amber-300">{ov.pct_beat_root_mal}% / {ov.pct_beat_root_cqi}%</div>
        <div class="text-[10px] text-slate-400">ΔBias {fmtSigned(ov.mean_d_bias, 3)}</div>
      </div>
    </div>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div tabindex="0" role="region" aria-label={isEn ? 'Within-franchise sequel step table' : 'Таблица шагов сиквелов внутри франшизы'} class="overflow-x-auto rounded-xl border border-slate-800">
      <table class="w-full text-xs text-left font-mono">
        <thead class="bg-slate-950 text-[10px] uppercase text-slate-400">
          <tr>
            <th scope="col" class="px-3 py-2">{isEn ? 'Step' : 'Шаг'}</th>
            <th scope="col" class="px-2 py-2 text-right">n</th>
            <th scope="col" class="px-2 py-2 text-right">ΔMAL</th>
            <th scope="col" class="px-2 py-2 text-right">ΔCQI</th>
            <th scope="col" class="px-2 py-2 text-right">{isEn ? 'ex-disc' : 'без вор.'}</th>
            <th scope="col" class="px-2 py-2 text-right">{isEn ? 'Survive' : 'Охват'}</th>
            <th scope="col" class="px-2 py-2 text-right">{isEn ? 'Beat MAL' : 'MAL > S1'}</th>
            <th scope="col" class="px-3 py-2 text-right">{isEn ? 'Beat CQI' : 'CQI > S1'}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/70">
          {#each sequelDecay.by_step as row (row.step)}
            <tr class="hover:bg-slate-800/35">
              <th scope="row" class="px-3 py-2 font-sans font-semibold text-white whitespace-nowrap">{row.step}</th>
              <td class="px-2 py-2 text-right text-slate-300">{row.n_pairs}</td>
              <td class="px-2 py-2 text-right text-emerald-400 font-bold">{fmtSigned(row.mean_d_mal, 3)}</td>
              <td class="px-2 py-2 text-right text-rose-400 font-bold">{fmtSigned(row.mean_d_cqi, 3)}</td>
              <td class="px-2 py-2 text-right text-cyan-300">{fmtSigned(row.mean_d_cqi_ex_discount, 3)}</td>
              <td class="px-2 py-2 text-right text-slate-300">{Math.round(Number(row.median_mem_ratio) * 100)}%</td>
              <td class="px-2 py-2 text-right text-emerald-200">{row.pct_beat_root_mal}%</td>
              <td class="px-3 py-2 text-right text-rose-200">{row.pct_beat_root_cqi}%</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
{/if}

{#if absaImpact && (absaImpact.targets?.length || 0) > 0}
  <section id="absa-impact-decomposition" class="rounded-2xl border border-cyan-500/35 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div>
      <span class="inline-flex items-center rounded-full border border-cyan-500/35 bg-cyan-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300">
        {isEn ? 'Standardized Ridge (λ=1.0) • 5-Fold CV + Bootstrap 95% CI' : 'Стандартизованная Ridge (λ=1.0) • 5-Fold CV + Bootstrap 95% CI'}
      </span>
      <h2 class="text-lg sm:text-xl font-black text-white mt-1.5">
        {isEn ? 'ABSA 5D Impact on East−West Gap & MAL Bias' : 'Вклад 5D-аспектов ABSA в разрыв Восток−Запад и сдвиг MAL'}
      </h2>
      <p class="text-xs text-slate-300 mt-1 max-w-3xl">
        {isEn
          ? 'Which blind 5D review criteria actually predict East−West divergence and MAL over-scoring? Negative β leans West / MAL; positive β leans East / CQI.'
          : 'Какие слепые 5D-оценки рецензий предсказывают спор Восток−Запад и перекос MAL? Отрицательный β — перевес Запада / MAL, положительный — Востока / CQI.'}
      </p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-3.5 text-xs">
      {#each absaImpact.targets.slice(0, 3) as tgt (tgt.id)}
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2.5">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <div class="font-bold text-white">{tgt.label}</div>
            <div class="font-mono text-[10px] text-slate-400">n={tgt.n} • CV R²={tgt.cv5_r2.toFixed(3)}</div>
          </div>
          <div class="space-y-1.5 font-mono">
            {#each tgt.aspects as a (a.aspect)}
              {@const w = Math.min(100, Math.abs(Number(a.beta_std)) * 520)}
              <div class="grid grid-cols-[88px_1fr_72px] items-center gap-2 text-[11px]">
                <span class="font-sans text-slate-200 capitalize">{a.aspect}</span>
                <div class="h-2 rounded-full bg-slate-800 overflow-hidden relative">
                  <div class="h-full rounded-full {a.significant_95 ? (a.beta_std >= 0 ? 'bg-emerald-400' : 'bg-rose-400') : 'bg-slate-500'}" style={`width:${Math.max(4, w)}%`}></div>
                </div>
                <span class="text-right {a.significant_95 ? (a.beta_std >= 0 ? 'text-emerald-300 font-bold' : 'text-rose-300 font-bold') : 'text-slate-400'}">
                  {fmtSigned(a.beta_std, 3)}{a.significant_95 ? '*' : ''}
                </span>
              </div>
            {/each}
          </div>
        </div>
      {/each}
    </div>
    <p class="text-[11px] font-mono text-slate-400">
      {isEn
        ? '* 95% bootstrap CI excludes 0. Model-estimated 2–4Y decay target (n=130): CV R²=0.000 (null predictive power).'
        : '* 95% bootstrap ДИ не пересекает 0. Прогнозный таргет просадки 2–4 года (n=130): CV R²=0.000 (нулевая предсказательная сила).'}
    </p>
  </section>
{/if}
