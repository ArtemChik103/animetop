<script>
  import { pluralizeTitles } from '../utils/formatters.js';
  import { tr } from '../utils/i18n.js';

  let {
    activeManifestItem,
    activeCollectionId = '',
    hydratedCollections = {},
    animeList = [],
    presetRankedList = [],
    isLoadingCollection = false,
    dppCount = 10,
    activeAvgCqi = '8.00',
    rankDiff = null,
    lang = 'ru',
    basePrefix = '',
  } = $props();
</script>

<!-- Hero Banner / Stats Summary -->
<div class="rounded-3xl border border-slate-800/80 bg-gradient-to-r from-indigo-950/60 via-purple-950/30 to-slate-900/90 sm:from-indigo-950/40 sm:via-purple-950/20 sm:to-slate-900/60 p-6 sm:p-8 shadow-2xl sm:backdrop-blur-md relative overflow-hidden">
  {#if isLoadingCollection}
    <div class="absolute inset-0 bg-[#080c14]/75 backdrop-blur-xs flex items-center justify-center z-20">
      <div class="flex items-center gap-3 px-5 py-2.5 rounded-xl bg-slate-900/90 border border-indigo-500/50 shadow-2xl">
        <span class="inline-block w-4 h-4 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin"></span>
        <span class="text-xs font-bold text-emerald-300">{lang === 'en' ? `Loading Honest CQI (${activeManifestItem.label_en || activeManifestItem.label})...` : `Загрузка данных Honest CQI (${activeManifestItem.label})...`}</span>
      </div>
    </div>
  {/if}

  <div class="max-w-3xl">
    <span class="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-bold text-emerald-400 border border-emerald-500/20 mb-3">
      <span class="h-2 w-2 rounded-full bg-emerald-400"></span>
      {#if activeManifestItem.group === 'all_time'}
        {lang === 'en' ? 'Hall of Fame • Historical Consensus • Honest CQI' : 'Зал славы аниме • Исторический консенсус • Honest CQI'}
      {:else if activeManifestItem.group === 'season_2026'}
        {lang === 'en' ? `Season Audit: ${activeManifestItem.label_en || activeManifestItem.label} • ${activeManifestItem.status_badge_en || activeManifestItem.status_badge}` : `Сезонный аудит: ${activeManifestItem.label} • ${activeManifestItem.status_badge}`}
      {:else}
        {lang === 'en' ? `${activeManifestItem.label_en || activeManifestItem.label} • ${activeManifestItem.status_badge_en || activeManifestItem.status_badge}` : `Годовой архив: ${activeManifestItem.label} • ${activeManifestItem.status_badge}`}
      {/if}
    </span>
    <h1 class="text-2xl sm:text-4xl font-black text-white tracking-tight leading-tight">
      {#if activeManifestItem.group === 'all_time'}
        {lang === 'en' ? `All-Time Top-${activeManifestItem.items_count || animeList.length} Anime: Honest CQI` : `Топ-${activeManifestItem.items_count || animeList.length} лучших аниме всех времён: индекс Honest CQI`}
      {:else if activeManifestItem.group === 'years_archive'}
        {lang === 'en' ? `Best Anime of ${activeManifestItem.year}: Honest CQI` : `Итоговый рейтинг ${activeManifestItem.year} года: индекс Honest CQI`}
      {:else}
        {lang === 'en' ? `${activeManifestItem.label_en || activeManifestItem.label}: Honest CQI Ranking` : `${activeManifestItem.label}: рейтинг аниме без накруток и фандомного смещения`}
      {/if}
    </h1>
    <p class="text-xs sm:text-sm text-slate-300 mt-2.5 leading-relaxed">
      {lang === 'en'
        ? (activeManifestItem.description_en || 'Honest CQI computes a zero-drift cross-platform consensus (Median/MAD + ECDF) with sequel funnel adjustment, author-centered reviews, and blind 5D ABSA.')
        : (activeManifestItem.description || 'Ядро Honest CQI вычисляет робастный кросс-платформенный консенсус с нулевым сдвигом (Median/MAD + ECDF), учитывает отсев аудитории в сиквелах, темпоральное сжатие онгоингов и честный ABSA без шаблонных заглушек.')}
    </p>
  </div>

  <!-- Quick Metrics Bar -->
  <div class="mt-6 grid grid-cols-2 sm:grid-cols-4 gap-3 border-t border-slate-800/80 pt-5">
    <div class="rounded-xl bg-slate-950/60 p-3 border border-slate-800/80">
      <div class="text-[10px] uppercase font-bold text-slate-400">{tr(lang, 'analyzed')}</div>
      <div class="text-xl font-black text-white mt-0.5 font-mono">{activeManifestItem.items_count && !hydratedCollections[activeCollectionId] ? activeManifestItem.items_count : animeList.length} {pluralizeTitles(activeManifestItem.items_count && !hydratedCollections[activeCollectionId] ? activeManifestItem.items_count : animeList.length, lang)}</div>
    </div>
    <div class="rounded-xl bg-slate-950/60 p-3 border border-slate-800/80">
      <div class="text-[10px] uppercase font-bold text-slate-400">{tr(lang, 'leader')}</div>
      <div class="text-sm font-black text-amber-400 mt-1 font-mono truncate" title={lang === 'en' ? (presetRankedList[0]?.en || activeManifestItem.top_title) : (presetRankedList[0]?.ru || presetRankedList[0]?.en || activeManifestItem.top_title)}>
        {lang === 'en'
          ? (presetRankedList[0]?.en || activeManifestItem.top_title || 'N/A')
          : (presetRankedList[0]?.ru || presetRankedList[0]?.en || activeManifestItem.top_title || 'N/A')}
      </div>
    </div>
    <div class="rounded-xl bg-slate-950/60 p-3 border border-slate-800/80">
      <div class="text-[10px] uppercase font-bold text-slate-400">{tr(lang, 'dppPick')}</div>
      <div class="text-xl font-black text-emerald-400 mt-0.5 font-mono">
        {dppCount} {pluralizeTitles(dppCount, lang)}
      </div>
    </div>
    <div class="rounded-xl bg-slate-950/60 p-3 border border-slate-800/80">
      <div class="text-[10px] uppercase font-bold text-slate-400">{tr(lang, 'avgCqi')}</div>
      <div class="text-xl font-black text-indigo-400 mt-0.5 font-mono">
        {activeAvgCqi} / 10
      </div>
    </div>
  </div>
  {#if rankDiff && (rankDiff.risers?.length > 0 || rankDiff.fallers?.length > 0)}
    <div class="mt-4 rounded-xl border border-indigo-500/30 bg-indigo-950/30 px-3.5 py-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] font-mono">
      <span class="font-bold text-indigo-300 uppercase">{tr(lang, 'weeklyMovers')} ({rankDiff.updated_at}):</span>
      {#each (rankDiff.risers || []).slice(0, 3) as mv}
        <a href={`${basePrefix}/anime/${mv.mal_id}/`} class="text-emerald-300 hover:underline truncate max-w-[200px]">↑{mv.rank_delta} {mv.en}</a>
      {/each}
      {#each (rankDiff.fallers || []).slice(0, 3) as mv}
        <a href={`${basePrefix}/anime/${mv.mal_id}/`} class="text-rose-300 hover:underline truncate max-w-[200px]">↓{Math.abs(mv.rank_delta)} {mv.en}</a>
      {/each}
    </div>
  {/if}
</div>
