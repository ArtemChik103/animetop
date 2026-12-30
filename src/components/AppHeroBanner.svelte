<script>
  import { pluralizeTitles } from '../utils/formatters.js';
  import { tr } from '../utils/i18n.js';

  let {
    activeManifestItem,
    activeCollectionId = '',
    hydratedCollections = {},
    animeList = [],
    presetRankedList = [],
    leaderItem = null,
    isLoadingCollection = false,
    dppCount = 10,
    activeAvgCqi = '8.00',
    rankDiff = null,
    lang = 'en',
    basePrefix = '',
  } = $props();

  const effectiveLeader = $derived(leaderItem || presetRankedList[0] || null);
  const topRisers = $derived((rankDiff?.risers || []).filter((mv) => Number(mv.rank_delta) > 0).slice(0, 2));
  const topFallers = $derived((rankDiff?.fallers || []).filter((mv) => Number(mv.rank_delta) < 0).slice(0, 2));
  const lp = $derived(lang === 'en' ? '' : '/ru');
</script>

<!-- Compact Hero Header -->
<section class="rounded-2xl border border-slate-800/80 bg-slate-900/70 p-3 sm:p-5 relative overflow-hidden">
  {#if isLoadingCollection}
    <div class="absolute inset-0 bg-[#080c14]/75 backdrop-blur-xs flex items-center justify-center z-20">
      <div class="flex items-center gap-3 px-5 py-2.5 rounded-xl bg-slate-900/90 border border-indigo-500/50 shadow-2xl">
        <span class="inline-block w-4 h-4 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin"></span>
        <span class="text-xs font-bold text-emerald-300">{lang === 'en' ? `Loading ${activeManifestItem.label_en || activeManifestItem.label}...` : `Загрузка ${activeManifestItem.label}...`}</span>
      </div>
    </div>
  {/if}

  <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-2.5 sm:gap-4">
    <div class="max-w-2xl min-w-0">
      <h1 class="text-lg sm:text-3xl font-black text-white tracking-tight leading-tight">
        {#if activeManifestItem.group === 'all_time'}
          {lang === 'en' ? `All-Time Top-${activeManifestItem.items_count || animeList.length}: Honest CQI` : `Топ-${activeManifestItem.items_count || animeList.length} лучших аниме всех времён`}
        {:else if activeManifestItem.group === 'years_archive'}
          {lang === 'en' ? `Best Anime of ${activeManifestItem.year}` : `Итоговый рейтинг ${activeManifestItem.year} года`}
        {:else}
          {lang === 'en' ? `${activeManifestItem.label_en || activeManifestItem.label}: Anime Ranking` : `${activeManifestItem.label}: честный рейтинг аниме`}
        {/if}
      </h1>
      <p class="hidden sm:block text-[13px] text-slate-400 mt-1.5 leading-relaxed">
        {lang === 'en'
          ? 'Cross-platform anime ranking balanced across MAL, AniList, Bangumi, AniDB, Filmarks, and reviews.'
          : 'Кросс-платформенный рейтинг на данных MAL, AniList, Bangumi, AniDB, Filmarks и пользовательских рецензий.'}
      </p>
    </div>

    <!-- Compact Metrics Row -->
    <div class="grid grid-cols-4 gap-1.5 sm:gap-2 shrink-0 text-left">
      <div class="rounded-xl bg-slate-950/60 px-2 py-1.5 sm:px-3 sm:py-2 border border-slate-800/80">
        <div class="text-[10px] sm:text-[10px] font-semibold text-slate-400 truncate">{tr(lang, 'analyzed')}</div>
        <div class="text-xs sm:text-base font-extrabold text-white font-mono whitespace-nowrap">
          {activeManifestItem.items_count && !hydratedCollections[activeCollectionId] ? activeManifestItem.items_count : animeList.length}
        </div>
      </div>
      <div class="rounded-xl bg-slate-950/60 px-2 py-1.5 sm:px-3 sm:py-2 border border-slate-800/80 min-w-0 max-w-[160px]">
        <div class="text-[10px] sm:text-[10px] font-semibold text-slate-400">{lang === 'en' ? 'Leader' : 'Лидер'}</div>
        <div class="text-[11px] sm:text-sm font-bold text-amber-300 mt-0.5 truncate" title={lang === 'en' ? (effectiveLeader?.en || activeManifestItem.top_title) : (effectiveLeader?.ru || effectiveLeader?.en || activeManifestItem.top_title)}>
          {lang === 'en'
            ? (effectiveLeader?.en || activeManifestItem.top_title || 'N/A')
            : (effectiveLeader?.ru || effectiveLeader?.en || activeManifestItem.top_title || 'N/A')}
        </div>
      </div>
      <div class="rounded-xl bg-slate-950/60 px-2 py-1.5 sm:px-3 sm:py-2 border border-slate-800/80" title={lang === 'en' ? 'Diverse picks chosen via DPP' : 'Подборка разнообразных тайтлов (DPP)'}>
        <div class="text-[10px] sm:text-[10px] font-semibold text-slate-400 truncate">{lang === 'en' ? 'Diverse' : 'Подборка'}</div>
        <div class="text-xs sm:text-base font-extrabold text-emerald-400 font-mono whitespace-nowrap">
          {dppCount}
        </div>
      </div>
      <div class="rounded-xl bg-slate-950/60 px-2 py-1.5 sm:px-3 sm:py-2 border border-slate-800/80">
        <div class="text-[10px] sm:text-[10px] font-semibold text-slate-400 truncate">{lang === 'en' ? 'Avg CQI' : 'Средний'}</div>
        <div class="text-xs sm:text-base font-extrabold text-indigo-300 font-mono whitespace-nowrap">
          {activeAvgCqi}
        </div>
      </div>
    </div>
  </div>

  {#if rankDiff && (topRisers.length > 0 || topFallers.length > 0)}
    <div class="mt-2 sm:mt-3 pt-2 sm:pt-2.5 border-t border-slate-800/70 flex flex-wrap items-center justify-between gap-2 text-[10px] sm:text-[11px] font-mono">
      <div class="flex flex-wrap items-center gap-x-3 gap-y-0.5 min-w-0">
        <a href={`${basePrefix}${lp}/movers/`} class="inline-flex items-center min-h-[24px] font-semibold text-slate-400 hover:text-indigo-300 whitespace-nowrap">
          {tr(lang, 'weeklyMovers')} ({rankDiff.updated_at})
        </a>
        {#each topRisers as mv}
          <a href={`${basePrefix}${lp}/anime/${mv.mal_id}/`} class="inline-flex items-center min-h-[24px] text-emerald-400 hover:underline truncate max-w-[180px]">↑{mv.rank_delta} {mv.en}</a>
        {/each}
        {#each topFallers as mv}
          <a href={`${basePrefix}${lp}/anime/${mv.mal_id}/`} class="inline-flex items-center min-h-[24px] text-rose-400 hover:underline truncate max-w-[180px]">↓{Math.abs(mv.rank_delta)} {mv.en}</a>
        {/each}
      </div>
      <a href={`${basePrefix}${lp}/movers/`} class="inline-flex items-center min-h-[24px] text-indigo-300 hover:underline font-sans font-semibold whitespace-nowrap">
        {lang === 'en' ? 'All movers' : 'Все сдвиги'}
      </a>
    </div>
  {/if}
</section>
