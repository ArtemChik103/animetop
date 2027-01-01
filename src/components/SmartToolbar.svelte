<script>
  import { pluralizeTitles } from '../utils/formatters.js';
  import { tr } from '../utils/i18n.js';

  let {
    searchQuery = $bindable(''),
    selectedGenre = $bindable('all'),
    selectedStudio = $bindable('all'),
    selectedOrigin = $bindable('all'),
    selectedTier = $bindable('all'),
    selectedConf = $bindable('all'),
    onePerFranchise = $bindable(false),
    includeRevAdj = $bindable(true),
    newOnly = $bindable(false),
    hideMvShorts = $bindable(false),
    isSeasonalCollection = false,
    activePreset = $bindable('curator'),
    lang = 'en',
    viewMode = $bindable('table'),
    density = $bindable('comfortable'),
    genres = [],
    studios = [],
    totalCount = 0,
    filteredCount = 0,
    bookmarkCount = 0,
    compareCount = 0,
    watchlistCount = 0,
    shareToast = '',
    onOpenBookmarks = null,
    onOpenCompare = null,
    onOpenQuiz = null,
    onOpenDag = null,
    onOpenRadar = null,
    onOpenBinge = null,
    onOpenWatchlist = null,
    onShareLink = null,
  } = $props();

  const isEn = $derived(lang === 'en');
  let showMoreViews = $state(false);
  let showAdvanced = $state(false);

  const EXTRA_VIEWS = $derived([
    { id: 'clash', label: tr(lang, 'viewClash'), title: isEn ? 'East vs West — biggest connoisseur vs MAL gaps' : 'Восток vs Запад — главные расхождения знатоков и MAL' },
    { id: 'timetest', label: tr(lang, 'viewTime'), title: isEn ? 'Test of Time — risers & coolers across dated reviews' : 'Проверка временем — кто вырос и кто остыл на рецензиях' },
    { id: 'hyperadar', label: tr(lang, 'viewHypeRadar'), title: isEn ? '2×2 Map: East−West gap × review trend slope' : 'Карта 2×2: разрыв Восток−Запад × тренд рецензий' },
    { id: 'topology', label: tr(lang, 'viewTopology'), title: isEn ? '2D/3D similarity topology map' : 'Топологическая карта сходства 2D/3D' },
    { id: 'whatif', label: tr(lang, 'viewWhatif'), title: isEn ? 'Interactive weight simulator (What-If)' : 'Симулятор весов (What-If)' },
    { id: 'analytics', label: tr(lang, 'viewAnalytics'), title: isEn ? 'Studio and era analytics' : 'Аналитика студий и эпох' },
  ]);

  let isExtraViewActive = $derived(EXTRA_VIEWS.some((v) => v.id === viewMode));
  let activeExtraLabel = $derived(EXTRA_VIEWS.find((v) => v.id === viewMode)?.label || '');

  let hasActiveFilters = $derived(
    selectedGenre !== 'all' ||
    selectedStudio !== 'all' ||
    selectedOrigin !== 'all' ||
    selectedTier !== 'all' ||
    selectedConf !== 'all' ||
    hideMvShorts ||
    searchQuery.trim().length > 0
  );

  let advancedActiveCount = $derived(
    (selectedOrigin !== 'all' ? 1 : 0) +
    (selectedTier !== 'all' ? 1 : 0) +
    (selectedConf !== 'all' ? 1 : 0) +
    (hideMvShorts ? 1 : 0) +
    (activePreset !== 'curator' ? 1 : 0)
  );

  function resetFilters() {
    searchQuery = '';
    selectedGenre = 'all';
    selectedStudio = 'all';
    selectedOrigin = 'all';
    selectedTier = 'all';
    selectedConf = 'all';
    hideMvShorts = false;
  }

  function handleKeydown(e) {
    if (e.key === 'Escape') showMoreViews = false;
  }
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-3 sm:p-3.5 shadow-lg space-y-2.5">
  <!-- Row 1: Search Bar + Primary View Switcher -->
  <div class="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2.5">
    <div class="relative flex-1 min-w-[160px]">
      <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
      </div>
      <input
        type="text"
        bind:value={searchQuery}
        placeholder={tr(lang, 'searchPlaceholder')}
        class="w-full pl-9 pr-8 py-2 text-xs rounded-xl border border-slate-700/80 bg-slate-950/70 text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition"
      />
      {#if searchQuery}
        <button
          type="button"
          aria-label={isEn ? 'Clear search' : 'Очистить поиск'}
          onclick={() => searchQuery = ''}
          class="absolute inset-y-0 right-0 pr-2.5 flex items-center text-slate-500 hover:text-slate-300 cursor-pointer"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
      {/if}
    </div>

    <!-- Primary Views + More Views Dropdown -->
    <div class="flex items-center gap-0.5 sm:gap-1 rounded-xl border border-slate-700/80 bg-slate-950/70 p-1 shrink-0 max-w-full">
      <button
        type="button"
        onclick={() => { viewMode = 'table'; showMoreViews = false; }}
        class="flex-1 sm:flex-none flex items-center justify-center gap-1 px-2 sm:px-2.5 py-1.5 rounded-lg text-[11px] sm:text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'table' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="hidden sm:block w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" /></svg>
        <span>{tr(lang, 'viewTable')}</span>
      </button>

      <button
        type="button"
        onclick={() => { viewMode = 'grid'; showMoreViews = false; }}
        class="flex-1 sm:flex-none flex items-center justify-center gap-1 px-2 sm:px-2.5 py-1.5 rounded-lg text-[11px] sm:text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'grid' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="hidden sm:block w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" /></svg>
        <span>{tr(lang, 'viewGrid')}</span>
      </button>

      <button
        type="button"
        onclick={() => { viewMode = 'gems'; showMoreViews = false; }}
        class="flex-1 sm:flex-none flex items-center justify-center gap-1 px-2 sm:px-2.5 py-1.5 rounded-lg text-[11px] sm:text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'gems' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <span>{tr(lang, 'viewGems')}</span>
      </button>

      <div class="relative flex-1 sm:flex-none">
        <button
          type="button"
          onclick={() => (showMoreViews = !showMoreViews)}
          aria-expanded={showMoreViews}
          class="relative z-30 w-full flex items-center justify-center gap-1 px-2 sm:px-2.5 py-1.5 rounded-lg text-[11px] sm:text-xs font-semibold transition cursor-pointer whitespace-nowrap {isExtraViewActive ? 'bg-indigo-600 text-white shadow' : 'text-slate-300 hover:text-white hover:bg-slate-800'}"
        >
          {#if isExtraViewActive}
            <span>{activeExtraLabel}</span>
          {:else}
            <span class="hidden sm:inline">{isEn ? 'Views' : 'Ещё виды'}</span>
            <span class="sm:hidden">{isEn ? 'More' : 'Ещё'}</span>
          {/if}
          <span class="text-[10px] opacity-80">▾</span>
        </button>
        {#if showMoreViews}
          <button type="button" aria-label={isEn ? 'Close views menu' : 'Закрыть меню видов'} class="fixed inset-0 z-20 bg-transparent border-0 cursor-default" onclick={() => (showMoreViews = false)}></button>
          <div class="absolute right-0 mt-1.5 z-30 w-52 rounded-xl border border-slate-700 bg-[#0b1120] p-1.5 shadow-2xl space-y-0.5 text-xs">
            {#each EXTRA_VIEWS as v (v.id)}
              <button
                type="button"
                onclick={() => { viewMode = v.id; showMoreViews = false; }}
                title={v.title}
                class="w-full text-left rounded-lg px-2.5 py-1.5 font-medium transition cursor-pointer {viewMode === v.id ? 'bg-indigo-600/30 text-white font-semibold' : 'text-slate-300 hover:bg-slate-800 hover:text-white'}"
              >
                {v.label}
              </button>
            {/each}
          </div>
        {/if}
      </div>
    </div>
  </div>

  <!-- Row 2: Essential Filters + Expandable Advanced Controls + Personal Actions -->
  <div class="flex flex-wrap items-center justify-between gap-2 pt-2.5 border-t border-slate-800/70">
    <div class="flex flex-wrap items-center gap-1.5">
      <select
        aria-label={isEn ? 'Filter by genre' : 'Фильтр по жанру'}
        bind:value={selectedGenre}
        class="max-w-[140px] rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allGenres')}</option>
        {#each genres as g}
          <option value={g}>{g}</option>
        {/each}
      </select>

      <select
        aria-label={isEn ? 'Filter by studio' : 'Фильтр по студии'}
        bind:value={selectedStudio}
        class="max-w-[155px] rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allStudios')}</option>
        {#each studios as s}
          <option value={s}>{s}</option>
        {/each}
      </select>

      <button
        type="button"
        aria-pressed={onePerFranchise}
        onclick={() => (onePerFranchise = !onePerFranchise)}
        title={isEn ? 'Keep one best entry per franchise' : 'Оставить по одному лучшему тайтлу на каждую франшизу (скрывает дублирующиеся сиквелы)'}
        class="rounded-lg border px-2.5 py-1.5 text-xs font-medium transition cursor-pointer whitespace-nowrap {onePerFranchise
          ? 'border-indigo-500/70 bg-indigo-500/20 text-indigo-200'
          : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
      >
        {tr(lang, 'onePerFranchise')}
      </button>

      <button
        type="button"
        aria-pressed={!includeRevAdj}
        onclick={() => (includeRevAdj = !includeRevAdj)}
        title={isEn
          ? 'Toggle review-sentiment adjustment (rev_adj). Off removes noisy recent 2020s review drift.'
          : 'Переключить поправку на рецензии (rev_adj). Выключение убирает шумный дрейф свежих отзывов 2020-х.'}
        class="rounded-lg border px-2.5 py-1.5 text-xs font-mono font-medium transition cursor-pointer whitespace-nowrap {!includeRevAdj
          ? 'border-amber-500/70 bg-amber-500/20 text-amber-200'
          : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
      >
        {includeRevAdj ? 'rev_adj: ON' : 'rev_adj: OFF'}
      </button>

      {#if isSeasonalCollection}
        <button
          type="button"
          aria-pressed={newOnly}
          onclick={() => (newOnly = !newOnly)}
          title={isEn ? 'Hide long-running series older than 12 months' : 'Скрыть долгие онгоинги старше 12 месяцев (оставить только новинки сезона)'}
          class="rounded-lg border px-2.5 py-1.5 text-xs font-medium transition cursor-pointer whitespace-nowrap {newOnly
            ? 'border-indigo-500/70 bg-indigo-500/20 text-indigo-200'
            : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
        >
          {tr(lang, 'newOnly')}
        </button>
      {/if}

      <!-- Collapsible Advanced Filters, Formula Presets & Tools -->
      <button
        type="button"
        aria-expanded={showAdvanced}
        onclick={() => (showAdvanced = !showAdvanced)}
        class="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition cursor-pointer whitespace-nowrap {showAdvanced || advancedActiveCount > 0 ? 'border-slate-500 bg-slate-800 text-white' : 'border-slate-700 bg-slate-950 text-slate-300 hover:text-white'}"
      >
        <span>{isEn ? 'More filters & tools' : 'Фильтры и формула'}</span>
        {#if advancedActiveCount > 0}
          <span class="rounded-full bg-indigo-500/30 px-1.5 text-[10px] font-bold text-indigo-200">{advancedActiveCount}</span>
        {/if}
        <span class="text-[10px] opacity-80">{showAdvanced ? '▴' : '▾'}</span>
      </button>

      {#if hasActiveFilters}
        <button
          type="button"
          onclick={resetFilters}
          class="rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-[11px] font-medium text-slate-300 hover:text-white hover:bg-slate-700 transition cursor-pointer"
        >
          {tr(lang, 'clearFiltersShort')}
        </button>
      {/if}
    </div>

    <div class="flex items-center gap-1.5 ml-auto">
      {#if hasActiveFilters && (viewMode === 'table' || viewMode === 'grid')}
        <span class="hidden md:inline text-[11px] font-mono text-slate-400 mr-1">
          {tr(lang, 'foundLabel')} <strong class="text-slate-200">{filteredCount}</strong> {isEn ? '' : pluralizeTitles(filteredCount) + ' '}{tr(lang, 'ofLabel')} {totalCount}
        </span>
      {/if}

      <button
        type="button"
        onclick={onOpenWatchlist}
        class="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950/80 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 transition cursor-pointer whitespace-nowrap"
        title={isEn ? 'Import MAL XML and hide watched titles locally' : 'Импорт MAL XML и скрытие просмотренных тайтлов (локально)'}
      >
        <span>{tr(lang, 'myWatchlist')}</span>
        {#if watchlistCount > 0}
          <span class="rounded-full bg-emerald-500/20 text-emerald-300 px-1.5 text-[10px] font-bold">{watchlistCount}</span>
        {/if}
      </button>

      <button
        type="button"
        onclick={onOpenBookmarks}
        class="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950/80 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 transition cursor-pointer whitespace-nowrap"
        aria-label={tr(lang, 'bookmarks')}
      >
        <svg class="w-3.5 h-3.5 text-amber-400 shrink-0" fill="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" /></svg>
        <span class="hidden sm:inline">{tr(lang, 'bookmarks')}</span>
        {#if bookmarkCount > 0}
          <span class="rounded-full bg-amber-500/20 text-amber-300 px-1.5 text-[10px] font-bold">{bookmarkCount}</span>
        {/if}
      </button>

      <button
        type="button"
        onclick={onOpenCompare}
        class="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950/80 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 transition cursor-pointer whitespace-nowrap"
        aria-label={tr(lang, 'compare')}
      >
        <svg class="w-3.5 h-3.5 text-indigo-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" /></svg>
        <span class="hidden sm:inline">{tr(lang, 'compare')}</span>
        {#if compareCount > 0}
          <span class="rounded-full bg-indigo-500/20 text-indigo-300 px-1.5 text-[10px] font-bold">{compareCount}</span>
        {/if}
      </button>
    </div>
  </div>

  <!-- Expandable Secondary Panel (Power-user filters, formula lenses, analytical tools) -->
  {#if showAdvanced}
    <div class="pt-3 border-t border-slate-800/80 space-y-3">
      <!-- Scoring Presets -->
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-[11px] font-semibold text-slate-400">{isEn ? 'Scoring lens:' : 'Режим формулы:'}</span>
        <div class="inline-flex flex-wrap items-center rounded-xl border border-slate-700/80 bg-slate-950/80 p-0.5 gap-0.5" role="group" aria-label={isEn ? 'Scoring formula preset' : 'Пресет формулы рейтинга'}>
          <button type="button" aria-pressed={activePreset === 'curator'} onclick={() => (activePreset = 'curator')} title={isEn ? 'Curator: balanced East/West consensus, review adjustment, and sequel funnel correction' : 'Кураторский: сбалансированный консенсус Восток/Запад, рецензии и поправка на сиквелы'} class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'curator' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'presetCurator')}</button>
          <button type="button" aria-pressed={activePreset === 'critics'} onclick={() => (activePreset = 'critics')} title={isEn ? 'Critics Choice: stronger weight on East connoisseurs and reviews' : 'Выбор критиков: выше вес восточных платформ и рецензий'} class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'critics' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'presetCritics')}</button>
          <button type="button" aria-pressed={activePreset === 'reviews_first'} onclick={() => (activePreset = 'reviews_first')} title={isEn ? 'Reviews First: prioritizes author-centered review text signals' : 'Голос критиков: приоритет текстовых рецензий'} class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'reviews_first' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'presetReviews')}</button>
          <button type="button" aria-pressed={activePreset === 'hall_of_fame'} onclick={() => (activePreset = 'hall_of_fame')} title={isEn ? 'Strict Hall of Fame: 50/50 East/West without niche lifts, stronger sequel penalty' : 'Строгий Зал славы: 50/50 Восток/Запад без нишевых надбавок'} class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'hall_of_fame' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'presetHof')}</button>
          <button type="button" aria-pressed={activePreset === 'curator_eb'} onclick={() => (activePreset = 'curator_eb')} title={isEn ? 'Experimental East-blind 2D EB-Shrink: shrinks thin-evidence titles harder' : 'Экспериментальный 2D EB-Shrink без Востока: сильнее сжимает редкие тайтлы'} class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'curator_eb' ? 'bg-slate-700 text-white shadow' : 'text-slate-500 hover:text-slate-300'}">EB-Shrink</button>
          <button type="button" aria-pressed={activePreset === 'safe_lcb'} onclick={() => (activePreset = 'safe_lcb')} title={isEn ? 'Conservative Lower Bound (90% conformal interval)' : 'Консервативная нижняя граница (коридор 90%)'} class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'safe_lcb' ? 'bg-slate-700 text-white shadow' : 'text-slate-500 hover:text-slate-300'}">LCB −90%</button>
        </div>
      </div>

      <!-- Secondary Selects & Toggles -->
      <div class="flex flex-wrap items-center gap-2">
        <select aria-label={isEn ? 'Filter by origin country' : 'Фильтр по стране релиза'} bind:value={selectedOrigin} class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none">
          <option value="all">{tr(lang, 'allReleases')}</option>
          <option value="anime">{tr(lang, 'animeOnlyJp')}</option>
          <option value="donghua">{tr(lang, 'donghuaOnlyCn')}</option>
        </select>

        <select aria-label={isEn ? 'Filter by quality tier' : 'Фильтр по категории качества'} bind:value={selectedTier} class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none">
          <option value="all">{tr(lang, 'allTiers')}</option>
          <option value="top10">{tr(lang, 'tierTop10')}</option>
          <option value="curated">{tr(lang, 'tierCurated')}</option>
          <option value="gems">{tr(lang, 'tierGems')}</option>
          <option value="dpp">{tr(lang, 'tierDpp')}</option>
          <option value="wars">{tr(lang, 'tierWars')}</option>
        </select>

        <select aria-label={isEn ? 'Data confidence filter' : 'Фильтр уверенности данных'} bind:value={selectedConf} class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none">
          <option value="all">{isEn ? 'Data confidence: All' : 'Полнота данных: все'}</option>
          <option value="no_low">{isEn ? 'Hide low confidence' : 'Скрыть неполные'}</option>
          <option value="high">{isEn ? 'High confidence only' : 'Только полные'}</option>
        </select>

        <button
          type="button"
          aria-pressed={hideMvShorts}
          onclick={() => (hideMvShorts = !hideMvShorts)}
          title={isEn ? 'Hide music videos, trailers, and promo shorts' : 'Скрыть музыкальные клипы (MV), тизер-PV, трейлеры и короткие промо-ролики'}
          class="rounded-lg border px-2.5 py-1.5 text-xs font-medium transition cursor-pointer {hideMvShorts ? 'border-indigo-500/70 bg-indigo-500/20 text-indigo-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
        >
          {tr(lang, 'hideMvShorts')}
        </button>

        {#if viewMode === 'grid'}
          <div class="flex items-center gap-1 bg-slate-950 rounded-lg p-1 border border-slate-800 ml-auto">
            <span class="text-[10px] text-slate-500 px-1 font-semibold uppercase">{tr(lang, 'densityLabel')}</span>
            <button type="button" onclick={() => density = 'compact'} class="px-2 py-0.5 rounded text-[11px] font-medium cursor-pointer {density === 'compact' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'densityCompact')}</button>
            <button type="button" onclick={() => density = 'comfortable'} class="px-2 py-0.5 rounded text-[11px] font-medium cursor-pointer {density === 'comfortable' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'densityComfort')}</button>
            <button type="button" onclick={() => density = 'detailed'} class="px-2 py-0.5 rounded text-[11px] font-medium cursor-pointer {density === 'detailed' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}">{tr(lang, 'densityDetail')}</button>
          </div>
        {/if}
      </div>

      <!-- Discovery Tools & Sharing -->
      <div class="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-800/60">
        <span class="text-[11px] font-semibold text-slate-400">{isEn ? 'Tools:' : 'Инструменты:'}</span>
        <button type="button" onclick={onOpenQuiz} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition cursor-pointer">{tr(lang, 'toolQuiz')}</button>
        <button type="button" onclick={onOpenDag} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition cursor-pointer">{tr(lang, 'toolDag')}</button>
        <button type="button" onclick={onOpenRadar} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition cursor-pointer">{tr(lang, 'toolRadar')}</button>
        <button type="button" onclick={onOpenBinge} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition cursor-pointer">{tr(lang, 'toolBinge')}</button>
        <a href={`${(import.meta.env.BASE_URL || '/').replace(/\/+$/, '')}${isEn ? '' : '/ru'}/catalog/`} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition">{isEn ? 'Global Catalog' : 'Глобальный каталог'}</a>
        <button type="button" onclick={onShareLink} title={isEn ? 'Copy link to current view and filters' : 'Скопировать ссылку на текущий вид, пресет и фильтры'} class="ml-auto rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-300 transition cursor-pointer">
          {shareToast || tr(lang, 'shareLink')}
        </button>
      </div>
    </div>
  {/if}
</div>
