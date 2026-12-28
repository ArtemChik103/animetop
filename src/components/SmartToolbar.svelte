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
    newOnly = $bindable(false),
    hideMvShorts = $bindable(false),
    isSeasonalCollection = false,
    activePreset = $bindable('curator'),
    lang = 'ru',
    viewMode = $bindable('table'), // 'table' | 'grid' | 'gems' | 'clash' | 'timetest' | 'topology' | 'whatif' | 'analytics'
    density = $bindable('comfortable'), // 'compact' | 'comfortable' | 'detailed'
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

  let hasActiveFilters = $derived(
    selectedGenre !== 'all' ||
    selectedStudio !== 'all' ||
    selectedOrigin !== 'all' ||
    selectedTier !== 'all' ||
    selectedConf !== 'all' ||
    searchQuery.trim().length > 0
  );

  function resetFilters() {
    searchQuery = '';
    selectedGenre = 'all';
    selectedStudio = 'all';
    selectedOrigin = 'all';
    selectedTier = 'all';
    selectedConf = 'all';
  }
</script>

<div class="rounded-2xl border border-slate-800 bg-slate-900/95 sm:bg-slate-900/80 p-3.5 sm:p-4 shadow-xl sm:backdrop-blur-md space-y-3.5">
  <!-- Row 1: Search Bar + View Mode Switcher -->
  <div class="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
    <!-- Search Bar -->
    <div class="relative flex-1 min-w-0">
      <div class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-500">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
      </div>
      <input
        type="text"
        bind:value={searchQuery}
        placeholder={tr(lang, 'searchPlaceholder')}
        class="w-full pl-10 pr-9 py-2.5 text-xs rounded-xl border border-slate-700/80 bg-slate-950/70 text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition"
      />
      {#if searchQuery}
        <button
          type="button"
          aria-label={lang === 'en' ? 'Clear search' : 'Очистить поиск'}
          onclick={() => searchQuery = ''}
          class="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-500 hover:text-slate-300 cursor-pointer"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
      {/if}
    </div>

    <!-- View Mode Switcher (responsive 2x2 grid on mobile, single row on sm+) -->
    <div class="grid grid-cols-2 sm:inline-flex sm:flex-nowrap sm:overflow-x-auto items-center rounded-xl border border-slate-700/80 bg-slate-950/70 p-1 gap-1 sm:gap-0.5 shrink-0 max-w-full">
      <button
        type="button"
        onclick={() => viewMode = 'table'}
        class="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'table' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" /></svg>
        <span>{tr(lang, 'viewTable')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'grid'}
        class="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'grid' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" /></svg>
        <span>{tr(lang, 'viewGrid')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'gems'}
        class="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'gems' ? 'bg-teal-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" /></svg>
        <span>{tr(lang, 'viewGems')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'clash'}
        class="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'clash' ? 'bg-amber-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
        title={lang === 'en' ? 'East vs West — biggest connoisseur vs MAL gaps' : 'Витрина «Восток vs Запад» — главные расхождения знатоков и MAL'}
      >
        <span>{tr(lang, 'viewClash')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'timetest'}
        class="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'timetest' ? 'bg-cyan-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
        title={lang === 'en' ? 'Test of Time — risers & coolers across 2006–2026 dated reviews' : 'Проверка временем — кто вырос и кто остыл на реальных рецензиях 2006–2026'}
      >
        <span>{tr(lang, 'viewTime')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'hyperadar'}
        class="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'hyperadar' ? 'bg-rose-700 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
        title={lang === 'en' ? '2×2 Map: East−West gap × review trend slope' : 'Карта 2×2: разрыв Восток−Запад × тренд рецензий во времени'}
      >
        <span>{tr(lang, 'viewHypeRadar')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'topology'}
        class="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'topology' ? 'bg-purple-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" /></svg>
        <span>{tr(lang, 'viewTopology')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'whatif'}
        class="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'whatif' ? 'bg-amber-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" /></svg>
        <span>{tr(lang, 'viewWhatif')}</span>
      </button>

      <button
        type="button"
        onclick={() => viewMode = 'analytics'}
        class="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap {viewMode === 'analytics' ? 'bg-emerald-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'}"
      >
        <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 13h4v8H3v-8zm7-9h4v17h-4V4zm7 5h4v12h-4V9z" /></svg>
        <span>{tr(lang, 'viewAnalytics')}</span>
      </button>
    </div>
  </div>

  <!-- Row 2: CQI Analytical Tools & Personal Drawers -->
  <div class="flex flex-wrap items-center justify-between gap-2.5 pt-3 border-t border-slate-800/80">
    <div class="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onclick={onOpenQuiz}
        class="flex items-center gap-1.5 rounded-xl border border-indigo-700/60 bg-indigo-950/70 px-3 py-1.5 text-xs font-semibold text-indigo-300 hover:text-white hover:bg-indigo-900/60 transition shadow-sm cursor-pointer"
        title={lang === 'en' ? 'Tune personal taste weights via Bayesian bandit' : 'Настроить личные предпочтения через байесовский бандит'}
      >
        <span>{tr(lang, 'toolQuiz')}</span>
      </button>

      <button
        type="button"
        onclick={onOpenDag}
        class="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:border-slate-600 transition cursor-pointer"
        title={lang === 'en' ? 'Open franchise DAG & sequel attrition discounts' : 'Открыть граф франшиз и дисконт сиквелов'}
      >
        <span>{tr(lang, 'toolDag')}</span>
      </button>

      <button
        type="button"
        onclick={onOpenRadar}
        class="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:border-slate-600 transition cursor-pointer"
        title={lang === 'en' ? 'Open 5D taste compatibility radar' : 'Открыть 5D радар совместимости вкусов'}
      >
        <span>{tr(lang, 'toolRadar')}</span>
      </button>

      <button
        type="button"
        onclick={onOpenBinge}
        class="flex items-center gap-1.5 rounded-xl border border-indigo-700/60 bg-indigo-950/70 px-3 py-1.5 text-xs font-semibold text-indigo-300 hover:text-white hover:bg-indigo-900/60 transition shadow-sm cursor-pointer"
        title={lang === 'en' ? 'Choose watch mode: binge or weekly' : 'Выбрать режим просмотра: залпом или по серии в неделю'}
      >
        <span>{tr(lang, 'toolBinge')}</span>
      </button>

      <a
        href={`${(import.meta.env.BASE_URL || '/').replace(/\/+$/, '')}${lang === 'en' ? '/en' : ''}/catalog/`}
        class="flex items-center gap-1.5 rounded-xl border border-cyan-700/60 bg-cyan-950/50 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:text-white hover:bg-cyan-900/60 transition shadow-sm"
        title={lang === 'en' ? 'Open full global catalog with year and multi-tag filters' : 'Открыть полный глобальный каталог с фильтром по годам и мульти-тегам'}
      >
        <span>{tr(lang, 'globalCatalogLink')}</span>
      </a>
    </div>

    <div class="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onclick={onOpenWatchlist}
        class="flex items-center gap-1.5 rounded-xl border border-emerald-700/60 bg-emerald-950/50 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:text-white hover:bg-emerald-900/60 transition cursor-pointer"
        title={lang === 'en' ? 'Import MAL XML and hide watched titles locally' : 'Импорт MAL XML и скрытие просмотренных тайтлов (локально)'}
      >
        <span>{tr(lang, 'myWatchlist')}</span>
        {#if watchlistCount > 0}
          <span class="rounded-full bg-emerald-500/20 text-emerald-300 px-1.5 py-0.2 text-[10px] font-bold border border-emerald-500/40">
            {watchlistCount}
          </span>
        {/if}
      </button>

      <button
        type="button"
        onclick={onShareLink}
        class="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:border-slate-600 transition cursor-pointer"
        title="Скопировать ссылку на текущий вид, пресет и фильтры"
      >
        <span>{shareToast || tr(lang, 'shareLink')}</span>
      </button>

      <button
        type="button"
        onclick={onOpenBookmarks}
        class="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:border-slate-600 transition cursor-pointer"
      >
        <svg class="w-3.5 h-3.5 text-amber-400" fill="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" /></svg>
        <span>{tr(lang, 'bookmarks')}</span>
        {#if bookmarkCount > 0}
          <span class="rounded-full bg-amber-500/20 text-amber-300 px-1.5 py-0.2 text-[10px] font-bold border border-amber-500/40">
            {bookmarkCount}
          </span>
        {/if}
      </button>

      <button
        type="button"
        onclick={onOpenCompare}
        class="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:border-slate-600 transition cursor-pointer"
      >
        <svg class="w-3.5 h-3.5 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" /></svg>
        <span>{tr(lang, 'compare')}</span>
        {#if compareCount > 0}
          <span class="rounded-full bg-indigo-500/20 text-indigo-300 px-1.5 py-0.2 text-[10px] font-bold border border-indigo-500/40">
            {compareCount}
          </span>
        {/if}
      </button>
    </div>
  </div>

  <!-- Row 3: Dropdowns (Genre, Studio, Origin, Tier) + Density Toggle + Filter Status -->
  <div class="flex flex-wrap items-center justify-between gap-2.5 pt-3 border-t border-slate-800/80">
    <div class="flex flex-wrap items-center gap-2">
      <!-- Genre filter -->
      <select
        aria-label="Фильтр по жанру"
        bind:value={selectedGenre}
        class="max-w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allGenres')}</option>
        {#each genres as g}
          <option value={g}>{g}</option>
        {/each}
      </select>

      <!-- Studio filter -->
      <select
        aria-label="Фильтр по студии"
        bind:value={selectedStudio}
        class="max-w-[180px] sm:max-w-[220px] rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allStudios')}</option>
        {#each studios as s}
          <option value={s}>{s}</option>
        {/each}
      </select>

      <!-- Origin filter (Anime vs Donghua) -->
      <select
        aria-label="Фильтр по стране релиза"
        bind:value={selectedOrigin}
        class="max-w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allReleases')}</option>
        <option value="anime">{tr(lang, 'animeOnlyJp')}</option>
        <option value="donghua">{tr(lang, 'donghuaOnlyCn')}</option>
      </select>

      <!-- 4-Preset Scoring Lens Switcher -->
      <div class="inline-flex flex-wrap items-center rounded-xl border border-slate-700/80 bg-slate-950/80 p-0.5 gap-0.5" role="group" aria-label="Пресет формулы рейтинга">
        <button
          type="button"
          aria-pressed={activePreset === 'curator'}
          onclick={() => (activePreset = 'curator')}
          title={lang === 'en' ? 'Curator CQI v1.17: Connoisseurs 65% (up to 75%) / West 35%, CultResidual (±0.18), Excess 10s (±0.18), Δ_niche (up to +0.28), critics up to 28%, live rank (0.40·SE)' : 'Кураторский CQI v1.17: Знатоки 65% (до 75%) / Запад 35%, CultResidual (±0.18), Excess 10s (±0.18), Δ_niche (до +0.28), критики до 28%, живой ранг (0.40·SE)'}
          class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'curator'
            ? 'bg-emerald-700 text-white shadow'
            : 'text-slate-400 hover:text-slate-200'}"
        >
          {tr(lang, 'presetCurator')}
        </button>
        <button
          type="button"
          aria-pressed={activePreset === 'curator_eb'}
          onclick={() => (activePreset = 'curator_eb')}
          title={lang === 'en' ? 'Experimental East-blind 2D EB-Shrink (Δρ=+0.0054 vs flat, P=0.998): log(members) × n_eff/(n_eff+16)' : 'Экспериментальный 2D EB-Shrink без Востока (Δρ=+0.0054 к базовому, P=0.998): log(members) × n_eff/(n_eff+16)'}
          class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'curator_eb'
            ? 'bg-teal-600 text-white shadow'
            : 'text-slate-400 hover:text-slate-200'}"
        >
          EB-Shrink
        </button>
        <button
          type="button"
          aria-pressed={activePreset === 'safe_lcb'}
          onclick={() => (activePreset = 'safe_lcb')}
          title={lang === 'en' ? 'Conservative Lower Bound: ranks by CQI − EB-smoothed Mondrian 90% half-width (high ±0.43, med ±0.52, low ±0.46)' : 'Консервативная нижняя граница: сортировка по CQI − EB-сглаженной полуширине Mondrian 90% (high ±0.43, med ±0.52, low ±0.46)'}
          class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'safe_lcb'
            ? 'bg-sky-600 text-white shadow'
            : 'text-slate-400 hover:text-slate-200'}"
        >
          {lang === 'en' ? 'LCB −90%' : 'LCB −90%'}
        </button>
        <button
          type="button"
          aria-pressed={activePreset === 'critics'}
          onclick={() => (activePreset = 'critics')}
          title="Выбор критиков: Знатоки 75% (до 82%) / Запад 25%, усиленные CultResidual, Excess 10s и Δ_niche, критики до 38%, мягкий α_seq=0.06"
          class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'critics'
            ? 'bg-cyan-600/90 text-white shadow'
            : 'text-slate-400 hover:text-slate-200'}"
        >
          {tr(lang, 'presetCritics')}
        </button>
        <button
          type="button"
          aria-pressed={activePreset === 'reviews_first'}
          onclick={() => (activePreset = 'reviews_first')}
          title="Голос критиков: вес авторских рецензий до 58% (EB k=4.0, cap ±0.60), Знатоки 60% / Запад 40%, 0.35·SE"
          class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'reviews_first'
            ? 'bg-purple-600/90 text-white shadow'
            : 'text-slate-400 hover:text-slate-200'}"
        >
          {tr(lang, 'presetReviews')}
        </button>
        <button
          type="button"
          aria-pressed={activePreset === 'hall_of_fame'}
          onclick={() => (activePreset = 'hall_of_fame')}
          title="Строгий Зал славы (v1.0): 50/50 Запад/Восток, без нишевых/культовых надбавок, 1.25·SE, полный сиквел-штраф α_seq=0.18"
          class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition cursor-pointer whitespace-nowrap {activePreset === 'hall_of_fame'
            ? 'bg-amber-600/90 text-white shadow'
            : 'text-slate-400 hover:text-slate-200'}"
        >
          {tr(lang, 'presetHof')}
        </button>
      </div>

      <!-- 1 entry per franchise toggle -->
      <button
        type="button"
        aria-pressed={onePerFranchise}
        onclick={() => (onePerFranchise = !onePerFranchise)}
        title="Оставить по одному лучшему тайтлу на каждую франшизу (скрывает дублирующиеся сиквелы)"
        class="rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition {onePerFranchise
          ? 'border-emerald-500/60 bg-emerald-500/20 text-emerald-300 shadow-sm shadow-emerald-950'
          : 'border-slate-700 bg-slate-950 text-slate-400 hover:border-slate-600 hover:text-slate-200'}"
      >
        {tr(lang, 'onePerFranchise')}
      </button>

      <button
        type="button"
        aria-pressed={hideMvShorts}
        onclick={() => (hideMvShorts = !hideMvShorts)}
        title="Скрыть музыкальные клипы (MV), тизер-PV, трейлеры и короткие промо-ролики (фильмы остаются)"
        class="rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition cursor-pointer {hideMvShorts
          ? 'border-rose-500/60 bg-rose-500/20 text-rose-200 shadow-sm'
          : 'border-slate-700 bg-slate-950 text-slate-400 hover:border-slate-600 hover:text-slate-200'}"
      >
        {tr(lang, 'hideMvShorts')}
      </button>

      {#if isSeasonalCollection}
        <button
          type="button"
          aria-pressed={newOnly}
          onclick={() => (newOnly = !newOnly)}
          title="Скрыть долгие онгоинги старше 12 месяцев (оставить только новинки сезона)"
          class="rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition cursor-pointer {newOnly
            ? 'border-cyan-500/60 bg-cyan-500/20 text-cyan-200 shadow-sm shadow-cyan-950'
            : 'border-slate-700 bg-slate-950 text-slate-400 hover:border-slate-600 hover:text-slate-200'}"
        >
          {tr(lang, 'newOnly')}
        </button>
      {/if}

      <!-- Tier / Category filter -->
      <select
        aria-label="Фильтр по категории качества"
        bind:value={selectedTier}
        class="max-w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allTiers')}</option>
        <option value="top10">{tr(lang, 'tierTop10')}</option>
        <option value="curated">{tr(lang, 'tierCurated')}</option>
        <option value="gems">{tr(lang, 'tierGems')}</option>
        <option value="dpp">{tr(lang, 'tierDpp')}</option>
        <option value="wars">{tr(lang, 'tierWars')}</option>
      </select>

      <!-- Data Confidence Filter -->
      <select
        aria-label={lang === 'en' ? 'Data confidence filter' : 'Фильтр уверенности данных'}
        bind:value={selectedConf}
        class="max-w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{lang === 'en' ? 'Confidence: All' : 'Conf.: все'}</option>
        <option value="no_low">{lang === 'en' ? 'Hide low' : 'Без low'}</option>
        <option value="high">{lang === 'en' ? 'High only' : 'Только high'}</option>
      </select>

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

    <div class="flex items-center gap-2.5 ml-auto">
      {#if hasActiveFilters && (viewMode === 'table' || viewMode === 'grid')}
        <span class="text-[11px] font-mono text-slate-400">
          {tr(lang, 'foundLabel')} <strong class="text-indigo-300">{filteredCount}</strong> {lang === 'en' ? '' : pluralizeTitles(filteredCount) + ' '}{tr(lang, 'ofLabel')} {totalCount}
        </span>
      {/if}

      <!-- Density toggle (visible in grid mode) -->
      {#if viewMode === 'grid'}
        <div class="flex items-center gap-1 bg-slate-950 rounded-lg p-1 border border-slate-800">
          <span class="text-[10px] text-slate-500 px-1 font-semibold uppercase">{tr(lang, 'densityLabel')}</span>
          <button
            type="button"
            onclick={() => density = 'compact'}
            class="px-2 py-0.5 rounded text-[11px] font-medium cursor-pointer {density === 'compact' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {tr(lang, 'densityCompact')}
          </button>
          <button
            type="button"
            onclick={() => density = 'comfortable'}
            class="px-2 py-0.5 rounded text-[11px] font-medium cursor-pointer {density === 'comfortable' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {tr(lang, 'densityComfort')}
          </button>
          <button
            type="button"
            onclick={() => density = 'detailed'}
            class="px-2 py-0.5 rounded text-[11px] font-medium cursor-pointer {density === 'detailed' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {tr(lang, 'densityDetail')}
          </button>
        </div>
      {/if}
    </div>
  </div>
</div>
