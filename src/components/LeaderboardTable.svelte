<script>
  import { onMount } from 'svelte';
  import { handleImageError } from '../utils/imageFallback.js';
  import { formatCulturalBadge, formatEdtBadge, formatReleaseType } from '../utils/formatters.js';
  import { tr } from '../utils/i18n.js';

  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let sourceByAnime = $state(/** @type {Record<string, any>} */ ({}));
  onMount(() => {
    fetch(`${basePrefix}/data/reading_lookup.json`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d && d.by_anime && typeof d.by_anime === 'object') sourceByAnime = d.by_anime;
      })
      .catch(() => {});
  });

  let {
    animeList = [],
    bookmarks = [],
    compareIds = [],
    malRankMap = new Map(),
    hofRankMap = new Map(),
    activePreset = 'curator',
    lang = 'ru',
    isGlobalSearch = false,
    dedupActive = false,
    onSelectAnime = null,
    onToggleBookmark = null,
    onToggleCompare = null,
    onResetFilters = null
  } = $props();

  let kRankLabel = $derived(
    activePreset === 'critics' ? '0.30'
      : activePreset === 'reviews_first' ? '0.35'
      : activePreset === 'hall_of_fame' ? '1.25'
      : '0.40'
  );

  let sortColumn = $state('rank');
  let sortAsc = $state(true);

  function handleSort(col) {
    if (sortColumn === col) {
      sortAsc = !sortAsc;
    } else {
      sortColumn = col;
      sortAsc = (col === 'rank');
    }
  }

  function showForecastRow(item) {
    const rankScore = item.cqi_rank ?? item.cqi ?? 0;
    const pointScore = item.cqi ?? rankScore;
    return Math.abs(pointScore - rankScore) >= 0.03;
  }

  function displayDelta(item) {
    if (showForecastRow(item)) {
      return Number(item.delta ?? 0);
    }
    const r = Number((item.cqi_rank ?? item.cqi ?? 0).toFixed(2));
    const m = Number((item.mal_score ?? 0).toFixed(2));
    return r - m;
  }

  let sortedList = $derived.by(() => {
    const list = [...animeList];
    list.sort((a, b) => {
      let va = a[sortColumn];
      let vb = b[sortColumn];

      if (sortColumn === 'cqi') {
        va = a.cqi_rank ?? a.cqi ?? 0;
        vb = b.cqi_rank ?? b.cqi ?? 0;
      } else if (sortColumn === 'retention') {
        va = a.retention?.retention_rate || 90;
        vb = b.retention?.retention_rate || 90;
      } else if (sortColumn === 'cri') {
        va = a.cultural?.cri || 1.0;
        vb = b.cultural?.cri || 1.0;
      } else if (sortColumn === 'kemeny_rank') {
        va = a.kemeny_rank ?? 999;
        vb = b.kemeny_rank ?? 999;
      }

      if (sortColumn === 'en') {
        const cmp = String(a.en || '').localeCompare(String(b.en || ''));
        return sortAsc ? cmp : -cmp;
      }
      if (va < vb) return sortAsc ? -1 : 1;
      if (va > vb) return sortAsc ? 1 : -1;
      return 0;
    });
    return list;
  });
</script>

<div class="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/95 sm:bg-slate-900/80 shadow-2xl sm:backdrop-blur-md">
  <div class="overflow-x-auto">
    <table class="w-full text-left text-xs border-collapse">
      <thead>
        <tr class="border-b border-slate-800 bg-slate-950/80 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
          <th scope="col" aria-sort={sortColumn === 'rank' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="sticky left-0 z-10 bg-slate-950/95 py-3.5 px-2.5 text-center cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('rank')}>
            {tr(lang, 'rank')} {sortColumn === 'rank' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'en' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-3 cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('en')}>
            {tr(lang, 'titleStudio')} {sortColumn === 'en' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'cqi' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-2.5 text-right cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('cqi')} title={lang === 'en' ? `Conservative ranking score Honest CQI_rank (point forecast − ${kRankLabel}·SE_total)` : `Консервативный ранжирующий скор Honest CQI_rank (точечный прогноз − ${kRankLabel}·SE_total)`}>
            CQI {sortColumn === 'cqi' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'kemeny_rank' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-2 text-center cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('kemeny_rank')}>
            Kemeny {sortColumn === 'kemeny_rank' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'mal_score' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-2.5 text-right cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('mal_score')}>
            MAL {sortColumn === 'mal_score' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'delta' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-2.5 text-right cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('delta')}>
            {tr(lang, 'delta')} {sortColumn === 'delta' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'retention' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-2.5 text-center cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('retention')}>
            {tr(lang, 'retention')} {sortColumn === 'retention' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" aria-sort={sortColumn === 'cri' ? (sortAsc ? 'ascending' : 'descending') : 'none'} class="py-3.5 px-2.5 text-center cursor-pointer hover:text-white whitespace-nowrap" onclick={() => handleSort('cri')}>
            {tr(lang, 'cri')} {sortColumn === 'cri' ? (sortAsc ? '▲' : '▼') : ''}
          </th>
          <th scope="col" class="py-3.5 px-2.5 text-center whitespace-nowrap">
            {tr(lang, 'verdict')}
          </th>
          <th scope="col" class="py-3.5 px-3 text-center whitespace-nowrap">
            {tr(lang, 'actions')}
          </th>
        </tr>
      </thead>
      <tbody class="divide-y divide-slate-800/60">
        {#if sortedList.length === 0}
          <tr>
            <td colspan="10" class="py-12 px-4 text-center">
              <div class="text-sm font-bold text-slate-300">{tr(lang, 'noResults')}</div>
              <p class="text-xs text-slate-400 mt-1">{lang === 'en' ? 'Try changing the search query or resetting filters.' : 'Попробуйте изменить поисковый запрос или сбросить фильтры.'}</p>
              {#if onResetFilters}
                <button
                  type="button"
                  onclick={onResetFilters}
                  class="mt-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-xs font-semibold text-white transition cursor-pointer"
                >
                  {tr(lang, 'resetFilters')}
                </button>
              {/if}
            </td>
          </tr>
        {:else}
          {#each sortedList as item, idx (item.id)}
            {@const isBookmarked = bookmarks.includes(item.id)}
            {@const isCompared = compareIds.includes(item.id)}
            {@const displayRank = (dedupActive && sortColumn === 'rank' && sortAsc) ? idx + 1 : item.rank}
            {@const mRank = isGlobalSearch ? null : malRankMap.get(item.id)}
            {@const hRank = isGlobalSearch ? null : hofRankMap.get(item.id)}
            {@const shift = mRank != null ? mRank - item.rank : 0}
            <tr class="perf-row group hover:bg-slate-800/40 transition duration-150">
              <!-- Rank + shift badge vs MAL -->
              <td class="sticky left-0 z-10 bg-slate-900/95 group-hover:bg-slate-800/95 py-3 px-2.5 text-center font-mono whitespace-nowrap">
                <div class="inline-flex flex-col items-center leading-tight" title={mRank != null ? (lang === 'en' ? `Collection rank: #${item.rank} | MAL in collection: #${mRank}${hRank != null ? ` | Hall of Fame: #${hRank}` : ''}` : `Ранг в коллекции: #${item.rank} | MAL в коллекции: #${mRank}${hRank != null ? ` | Зал славы: #${hRank}` : ''}`) : (lang === 'en' ? `Rank: #${item.rank}` : `Ранг: #${item.rank}`)}>
                  {#if displayRank === 1}
                    <span class="inline-flex h-6 w-6 items-center justify-center rounded-full bg-amber-400/20 text-amber-300 font-bold border border-amber-400/40 shadow-sm shadow-amber-500/20">1</span>
                  {:else if displayRank === 2}
                    <span class="inline-flex h-6 w-6 items-center justify-center rounded-full bg-slate-300/20 text-slate-200 font-bold border border-slate-300/40">2</span>
                  {:else if displayRank === 3}
                    <span class="inline-flex h-6 w-6 items-center justify-center rounded-full bg-amber-700/20 text-amber-500 font-bold border border-amber-600/40">3</span>
                  {:else}
                    <span class="text-slate-300 font-semibold">{displayRank}</span>
                  {/if}
                  {#if mRank != null && Math.abs(shift) >= 2}
                    <span class="text-[9px] font-bold mt-0.5 {shift > 0 ? 'text-emerald-400' : 'text-rose-400'}">
                      {shift > 0 ? `▲${shift}` : `▼${Math.abs(shift)}`}
                    </span>
                  {/if}
                </div>
              </td>

              <!-- Title & Poster -->
              <td class="py-3 px-3 min-w-[200px] max-w-[260px] xl:max-w-[310px]">
                <div class="flex items-center gap-3 min-w-0">
                  <button
                    type="button"
                    onclick={() => onSelectAnime && onSelectAnime(item)}
                    aria-label={lang === 'en' ? `Open ${item.en}` : `Открыть ${item.en}`}
                    class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-md overflow-hidden"
                  >
                    <img
                      src={item.poster || item.image}
                      alt={item.en}
                      width="40"
                      height="56"
                      class="h-14 w-10 block object-cover border border-slate-700/80 shadow-md group-hover:border-slate-500 transition bg-slate-900 rounded-md"
                      loading={idx < 5 ? 'eager' : 'lazy'}
                      decoding={idx < 3 ? 'sync' : 'async'}
                      fetchpriority={idx === 0 ? 'high' : undefined}
                      referrerpolicy="no-referrer"
                      onerror={(e) => handleImageError(e, item.en, item.primary_genre, item.studio)}
                    />
                  </button>
                  <div class="min-w-0 flex-1">
                    <div class="flex flex-wrap items-center gap-1 mb-0.5">
                      <span class="text-[10px] font-semibold text-slate-400 uppercase truncate max-w-[130px]">{item.studio || 'Unknown'}</span>
                      <span class="text-[10px] text-slate-600">•</span>
                      <span class="text-[10px] text-slate-400">{formatReleaseType(item.format_type || item.category, lang)}</span>
                      {#if item.is_donghua || item.country === 'CN'}
                        <span class="rounded bg-rose-500/20 px-1.5 py-0.2 text-[9px] font-bold text-rose-300 border border-rose-500/40" title={lang === 'en' ? 'Chinese animation (Donghua)' : 'Китайская анимация (Дунхуа)'}>{lang === 'en' ? 'DONGHUA' : 'ДУНХУА'}</span>
                      {/if}
                      {#if item.is_dpp_diverse_pick}
                        <span class="rounded bg-indigo-500/20 px-1.5 py-0.2 text-[9px] font-bold text-indigo-300 border border-indigo-500/40" title={lang === 'en' ? 'DPP diverse pick' : 'DPP-выборка'}>DPP</span>
                      {/if}
                      {#if item.is_hidden_gem}
                        <span class="rounded bg-emerald-500/20 px-1.5 py-0.2 text-[9px] font-bold text-emerald-400 border border-emerald-500/40">GEM</span>
                      {/if}
                      {#if sourceByAnime[String(item.mal_id || '')]}
                        {@const srcHit = sourceByAnime[String(item.mal_id || '')]}
                        <a
                          href={`${basePrefix}${lang === 'en' ? '/en' : ''}/reading/${srcHit.id}/`}
                          onclick={(e) => e.stopPropagation()}
                          aria-label={lang === 'en' ? `SRC: ${srcHit.en || 'Source material'}` : `КНИГА: ${srcHit.en || 'Первоисточник'}`}
                          class="inline-flex items-center justify-center min-h-[24px] min-w-[24px] rounded bg-amber-950/90 hover:bg-amber-900 px-1.5 py-0.5 text-[10px] leading-none font-mono font-bold text-amber-200 border border-amber-500/60 transition"
                          title={lang === 'en' ? `Source material: ${srcHit.en || ''} (Reading CQI ${Number(srcHit.cqi_rank ?? 0).toFixed(2)})` : `Первоисточник: ${srcHit.en || ''} (Reading CQI ${Number(srcHit.cqi_rank ?? 0).toFixed(2)})`}
                        >{lang === 'en' ? 'SRC' : 'КНИГА'}</a>
                      {/if}
                      {#if item.is_review_bombed}
                        <span class="rounded bg-rose-500/20 px-1.5 py-0.2 text-[9px] font-bold text-rose-400 border border-rose-500/40" title={lang === 'en' ? 'High score polarization' : 'Аномальная поляризация оценок'}>WAR</span>
                      {/if}
                      {#if item.confidence_tier}
                        {@const ct = item.confidence_tier}
                        {@const cs = item.confidence_score ?? 0}
                        <span
                          class="rounded px-1 py-0.2 text-[9px] font-mono font-bold border {ct === 'high' ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35' : ct === 'medium' ? 'bg-amber-500/15 text-amber-300 border-amber-500/35' : 'bg-slate-800 text-slate-300 border-slate-600'}"
                          title={lang === 'en' ? `Data confidence: ${cs}/100 (${ct}) • ${(item.cultural?.observed_platforms || []).length}/5 platforms • ${(item.absa_models || []).length >= 2 ? '2-model ABSA' : (item.absa_is_llm ? '1-model ABSA' : 'Lexicon/none')}` : `Надёжность данных: ${cs}/100 (${ct === 'high' ? 'высокая' : ct === 'medium' ? 'средняя' : 'предварительная'}) • ${(item.cultural?.observed_platforms || []).length}/5 платформ • ${(item.absa_models || []).length >= 2 ? '2-мод. ABSA' : (item.absa_is_llm ? '1-мод. ABSA' : 'без LLM-ABSA')}`}
                        >{ct === 'high' ? '●H' : ct === 'medium' ? '◐M' : '○L'}</span>
                      {/if}
                    </div>
                    <button
                      type="button"
                      class="block max-w-full font-bold text-slate-100 group-hover:text-indigo-300 transition truncate cursor-pointer text-sm text-left bg-transparent border-0 p-0"
                      onclick={() => onSelectAnime && onSelectAnime(item)}
                      title={item.en}
                    >
                      {item.en}
                    </button>
                    {#if item.ru && item.ru.trim().toLowerCase() !== String(item.en || '').trim().toLowerCase()}
                      <div class="text-[11px] text-slate-400 truncate mt-0.5" title={item.ru}>{item.ru}</div>
                    {/if}
                    <div class="sm:hidden mt-1 flex flex-wrap items-center gap-1.5 font-mono text-[10px]">
                      <span class="rounded bg-indigo-500/20 border border-indigo-500/40 px-1.5 py-0.5 font-extrabold text-indigo-300">
                        CQI {(item.cqi_rank ?? item.cqi)?.toFixed(2)}
                      </span>
                      <span class="text-slate-400">MAL {item.mal_score?.toFixed(2)}</span>
                      <span class={displayDelta(item) > 0.001 ? 'text-emerald-400 font-semibold' : displayDelta(item) < -0.001 ? 'text-rose-400 font-semibold' : 'text-slate-400'}>
                        {displayDelta(item) > 0.001 ? '+' : ''}{displayDelta(item).toFixed(2)}
                      </span>
                    </div>
                  </div>
                </div>
              </td>

              <!-- Honest CQI_rank + Point Forecast & 95% CI (2-decimal consistent precision) -->
              <td class="py-3 px-2.5 text-right whitespace-nowrap">
                <div class="inline-flex items-center justify-end gap-1 font-mono text-base font-extrabold text-indigo-400" title={item.ci_95 ? (lang === 'en' ? `CQI rank: ${(item.cqi_rank ?? item.cqi)?.toFixed(2)} | Forecast: ${item.cqi?.toFixed(2)} (95% CI: [${item.ci_95[0]?.toFixed(2)}, ${item.ci_95[1]?.toFixed(2)}], age: ${item.age_months ?? '—'} mo.)` : `Ранг CQI: ${(item.cqi_rank ?? item.cqi)?.toFixed(2)} | Прогноз: ${item.cqi?.toFixed(2)} (95% ДИ: [${item.ci_95[0]?.toFixed(2)}, ${item.ci_95[1]?.toFixed(2)}], возраст: ${item.age_months ?? '—'} мес.)`) : (lang === 'en' ? 'Conservative ranking score CQI_rank' : 'Консервативный ранжирующий скор CQI_rank')}>
                  {#if showForecastRow(item)}
                    <span class="text-xs text-amber-400" title={lang === 'en' ? `Higher score uncertainty (age: ${item.age_months ?? '—'} mo.)` : `Повышенная неопределённость оценки (возраст: ${item.age_months ?? '—'} мес.)`}>⏳</span>
                  {/if}
                  <span>{(item.cqi_rank ?? item.cqi)?.toFixed(2)}</span>
                </div>
                {#if showForecastRow(item)}
                  {@const halfCi = item.ci_95 ? (item.ci_95[1] - item.ci_95[0]) / 2.0 : null}
                  <div class="font-mono text-[10px] text-slate-400 whitespace-nowrap" title={item.ci_95 ? (lang === 'en' ? `95% forecast CI: [${item.ci_95[0]?.toFixed(2)}, ${item.ci_95[1]?.toFixed(2)}]` : `95% ДИ прогноза: [${item.ci_95[0]?.toFixed(2)}, ${item.ci_95[1]?.toFixed(2)}]`) : ''}>
                    {lang === 'en' ? 'est.' : 'прогноз'} {item.cqi?.toFixed(2)}{halfCi !== null ? ` ± ${halfCi.toFixed(2)}` : ''}
                  </div>
                {/if}
              </td>

              <!-- Kemeny-Young Condorcet Rank -->
              <td class="py-3 px-2 text-center font-mono whitespace-nowrap">
                {#if item.kemeny_rank}
                  {@const rankDiff = item.rank - item.kemeny_rank}
                  <div class="inline-flex items-center gap-1">
                    <span class="font-bold text-slate-200">#{item.kemeny_rank}</span>
                    {#if rankDiff !== 0}
                      <span class="text-[9px] font-bold px-1 rounded {rankDiff > 0 ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/40' : 'bg-rose-950 text-rose-400 border border-rose-800/40'}" title={lang === 'en' ? 'Kemeny vs CQI diff' : 'Разница Kemeny vs CQI'}>
                        {rankDiff > 0 ? '▲' : '▼'}{Math.abs(rankDiff)}
                      </span>
                    {/if}
                  </div>
                {:else}
                  <span class="text-slate-400 text-xs">—</span>
                {/if}
              </td>

              <!-- MAL Score -->
              <td class="py-3 px-2.5 text-right font-mono font-medium text-slate-200 whitespace-nowrap">
                {item.mal_score?.toFixed(2)}
              </td>

              <!-- Delta (synced with displayed score to eliminate 0.01 rounding mismatch) -->
              <td class="py-3 px-2.5 text-right font-mono font-semibold whitespace-nowrap" title={lang === 'en' ? `Forecast delta vs MAL: ${(item.delta ?? 0) > 0 ? '+' : ''}${(item.delta ?? 0).toFixed(3)}` : `Дельта прогноза к MAL: ${(item.delta ?? 0) > 0 ? '+' : ''}${(item.delta ?? 0).toFixed(3)}`}>
                <span class={displayDelta(item) > 0.001 ? 'text-emerald-400' : displayDelta(item) < -0.001 ? 'text-rose-400' : 'text-slate-400'}>
                  {displayDelta(item) > 0.001 ? '+' : ''}{displayDelta(item).toFixed(2)}
                </span>
              </td>

              <!-- Retention -->
              <td class="py-3 px-2.5 text-center font-mono whitespace-nowrap">
                <div class="font-semibold text-slate-200">{item.retention?.retention_rate}%</div>
                <div class="text-[10px] text-slate-400">drop {item.retention?.drop_rate}%</div>
              </td>

              <!-- Cultural CRI -->
              <td class="py-3 px-2.5 text-center whitespace-nowrap">
                <span class="inline-block rounded-md bg-slate-800/80 px-2 py-0.5 font-mono text-[10px] text-slate-300 border border-slate-700/60 whitespace-nowrap">
                  {formatCulturalBadge(item.cultural?.badge, lang) || 'CRI 1.00'}
                </span>
              </td>

              <!-- EDT Status -->
              <td class="py-3 px-2.5 text-center max-w-[160px]">
                {#if item.edt}
                  <span class="inline-block rounded-md px-2 py-1 text-[10px] leading-snug font-medium {item.edt.edt_regime === 'POSITIVE_DISCONFIRMATION' ? 'bg-emerald-950/60 text-emerald-300 border border-emerald-800/60' : item.edt.edt_regime === 'NEGATIVE_DISCONFIRMATION' ? 'bg-rose-950/60 text-rose-300 border border-rose-800/60' : 'bg-slate-800 text-slate-300 border border-slate-700'}">
                    {formatEdtBadge(item.edt.status_badge, lang)}
                  </span>
                {:else}
                  <span class="text-slate-400 text-[10px]">—</span>
                {/if}
              </td>

              <!-- Actions -->
              <td class="py-3 px-3 text-center whitespace-nowrap">
                <div class="flex items-center justify-center gap-1.5">
                  <!-- Bookmark -->
                  <button
                    type="button"
                    onclick={() => onToggleBookmark && onToggleBookmark(item.id)}
                    title={isBookmarked ? (lang === 'en' ? 'Remove bookmark' : 'Удалить из закладок') : (lang === 'en' ? 'Bookmark' : 'В закладки')}
                    class="p-1.5 rounded-lg border transition cursor-pointer {isBookmarked ? 'bg-amber-400/20 text-amber-300 border-amber-400/40' : 'bg-slate-800/60 text-slate-400 border-slate-700/60 hover:text-white'}"
                  >
                    <svg class="w-3.5 h-3.5" fill={isBookmarked ? "currentColor" : "none"} stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" /></svg>
                  </button>

                  <!-- Compare -->
                  <button
                    type="button"
                    onclick={() => onToggleCompare && onToggleCompare(item.id)}
                    title={isCompared ? (lang === 'en' ? 'Remove from compare' : 'Убрать из сравнения') : (lang === 'en' ? 'Compare 1v1' : 'Сравнить 1v1')}
                    class="p-1.5 rounded-lg border transition cursor-pointer {isCompared ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-800/60 text-slate-400 border-slate-700/60 hover:text-white'}"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" /></svg>
                  </button>

                  <!-- Inspect -->
                  <button
                    type="button"
                    onclick={() => onSelectAnime && onSelectAnime(item)}
                    title={lang === 'en' ? 'Detailed audit' : 'Подробный аудит'}
                    class="p-1.5 rounded-lg bg-indigo-600/80 text-white hover:bg-indigo-500 transition shadow-sm cursor-pointer"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" /></svg>
                  </button>
                </div>
              </td>
            </tr>
          {/each}
        {/if}
      </tbody>
    </table>
  </div>
</div>
