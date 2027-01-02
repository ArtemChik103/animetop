<script>
  import { hasCustomWeights } from '../utils/customPreset.js';
  import { tr } from '../utils/i18n.js';

  let {
    lang = 'en',
    query = $bindable(''),
    preset = $bindable('curator'),
    selectedGenre = $bindable('all'),
    selectedStudio = $bindable('all'),
    selectedOrigin = $bindable('all'),
    confFilter = $bindable('all'),
    yearMin = $bindable(1970),
    yearMax = $bindable(2026),
    gemsOnly = $bindable(false),
    standaloneOnly = $bindable(false),
    hideMvShorts = $bindable(false),
    includeRevAdj = $bindable(true),
    v2ShadowMode = $bindable(false),
    sortBy = $bindable('cqi'),
    genres = [],
    availableTropes = [],
    selectedTags = [],
    tropeLabels = {},
    tropeLabelsEn = {},
    customWeights = null,
    totalFound = 0,
    totalAll = 0,
    onToggleTag = () => {},
    onResetCustomPreset = () => {},
    onResetAll = () => {},
  } = $props();
</script>

<div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 sm:p-5 shadow-xl space-y-4">
  <div class="grid grid-cols-1 md:grid-cols-12 gap-3">
    <input
      type="text"
      bind:value={query}
      placeholder={lang === 'en' ? 'Search by EN / RU / JP title, studio, or tag...' : 'Поиск по EN / RU / JP названию, студии или тегу...'}
      class="md:col-span-5 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
    />
    <select
      aria-label={lang === 'en' ? 'Preset' : 'Пресет'}
      bind:value={preset}
      class="md:col-span-2 rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
    >
      <option value="curator">{tr(lang, 'presetCurator')}</option>
      <option value="critics">{tr(lang, 'presetCritics')}</option>
      <option value="reviews_first">{tr(lang, 'presetReviews')}</option>
      <option value="hall_of_fame">{tr(lang, 'presetHof')}</option>
    </select>
    <select
      aria-label={lang === 'en' ? 'Genre' : 'Жанр'}
      bind:value={selectedGenre}
      class="md:col-span-2 rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
    >
      <option value="all">{tr(lang, 'allGenres')}</option>
      {#each genres as g}
        <option value={g}>{g}</option>
      {/each}
    </select>
    <select
      aria-label={lang === 'en' ? 'Sort' : 'Сортировка'}
      bind:value={sortBy}
      class="md:col-span-3 rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
    >
      <option value="cqi">{lang === 'en' ? 'Sort: Honest CQI' : 'Сортировать: Honest CQI'}</option>
      <option value="genre_z">{lang === 'en' ? 'Sort: Within Genre (z_genre)' : 'Сортировать: Внутри жанра (z_genre)'}</option>
      <option value="delta">{lang === 'en' ? 'Sort: Δ Lift vs MAL' : 'Сортировать: Лифт Δ к MAL'}</option>
      <option value="rev">{lang === 'en' ? 'Sort: Review Voice' : 'Сортировать: Сила рецензий'}</option>
      <option value="mal">{lang === 'en' ? 'Sort: MAL Score' : 'Сортировать: Оценка MAL'}</option>
      <option value="year">{lang === 'en' ? 'Sort: Newest First' : 'Сортировать: Сначала новые'}</option>
    </select>
  </div>

  <div class="flex flex-wrap items-center gap-2 text-xs">
    <div class="flex items-center gap-1.5 font-mono text-slate-300">
      <span>{lang === 'en' ? 'Years:' : 'Годы:'}</span>
      <input type="number" min="1970" max="2026" bind:value={yearMin} aria-label={lang === 'en' ? 'Year from' : 'Год от'} class="w-16 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white" />
      <span>—</span>
      <input type="number" min="1970" max="2026" bind:value={yearMax} aria-label={lang === 'en' ? 'Year to' : 'Год до'} class="w-16 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white" />
    </div>

    <select aria-label={lang === 'en' ? 'Origin' : 'Страна'} bind:value={selectedOrigin} class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200">
      <option value="all">JP + CN</option>
      <option value="anime">{lang === 'en' ? 'Anime only (JP)' : 'Только аниме (JP)'}</option>
      <option value="donghua">{lang === 'en' ? 'Donghua only (CN)' : 'Только дунхуа (CN)'}</option>
    </select>

    <select aria-label={lang === 'en' ? 'Data confidence' : 'Уверенность данных'} bind:value={confFilter} class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200">
      <option value="all">{lang === 'en' ? 'Confidence: All' : 'Уверенность: все'}</option>
      <option value="no_low">{lang === 'en' ? 'Hide low confidence' : 'Скрыть low conf.'}</option>
      <option value="high">{lang === 'en' ? 'High confidence only' : 'Только high conf.'}</option>
    </select>

    {#if selectedStudio !== 'all'}
      <button type="button" onclick={() => (selectedStudio = 'all')} class="rounded-lg border border-amber-500/50 bg-amber-950/50 px-2.5 py-1 text-xs font-semibold text-amber-200 cursor-pointer">
        {selectedStudio} ×
      </button>
    {/if}

    <button type="button" aria-pressed={gemsOnly} onclick={() => (gemsOnly = !gemsOnly)} class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {gemsOnly ? 'border-emerald-500 bg-emerald-600/25 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}">
      {lang === 'en' ? 'GEM only' : 'Только GEM'}
    </button>

    <button type="button" aria-pressed={standaloneOnly} onclick={() => (standaloneOnly = !standaloneOnly)} class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {standaloneOnly ? 'border-purple-500 bg-purple-600/25 text-purple-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}">
      {lang === 'en' ? 'Standalone' : 'Без приквелов'}
    </button>

    <button type="button" aria-pressed={hideMvShorts} onclick={() => (hideMvShorts = !hideMvShorts)} class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {hideMvShorts ? 'border-cyan-500 bg-cyan-600/25 text-cyan-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}">
      {tr(lang, 'hideMvShorts')}
    </button>

    <button
      type="button"
      aria-pressed={!includeRevAdj}
      onclick={() => (includeRevAdj = !includeRevAdj)}
      class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {!includeRevAdj ? 'border-amber-500 bg-amber-600/25 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
      title={lang === 'en' ? 'Toggle review score adjustment (rev_adj). Off removes recent review drift (0–5y suggested & newest sit below MAL headline).' : 'Переключить поправку на рецензии (rev_adj). Выкл. убирает дрейф свежих отзывов (0–5y suggested и newest ниже MAL).'}
    >
      {includeRevAdj ? (lang === 'en' ? 'rev_adj: ON' : 'rev_adj: ВКЛ') : (lang === 'en' ? 'rev_adj: OFF' : 'rev_adj: ВЫКЛ')}
    </button>

    <button
      type="button"
      aria-pressed={v2ShadowMode}
      onclick={() => { v2ShadowMode = !v2ShadowMode; if (v2ShadowMode) includeRevAdj = true; }}
      class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {v2ShadowMode ? 'border-purple-500 bg-purple-600/25 text-purple-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
      title={lang === 'en' ? 'Read-only v2.0 shadow preview (half_under_6 age gate; v1.x stays default and frozen until Winter 2027 T+30).' : 'Read-only превью v2.0 shadow (half_under_6; дефолтный v1.x заморожен до T+30 Зимы 2027).'}
    >
      {v2ShadowMode ? 'v2-shadow: ON' : 'v2-shadow: OFF'}
    </button>

    {#if hasCustomWeights(customWeights)}
      <button type="button" onclick={onResetCustomPreset} class="rounded-lg border border-amber-500/60 bg-amber-950/50 hover:bg-amber-900/60 px-2.5 py-1 text-xs font-semibold text-amber-200 cursor-pointer">
        {lang === 'en' ? `My Preset (R×${customWeights.wRev.toFixed(1)} C×${customWeights.wCur.toFixed(1)} S×${customWeights.wSeq.toFixed(1)}) ×` : `Мой пресет (R×${customWeights.wRev.toFixed(1)} C×${customWeights.wCur.toFixed(1)} S×${customWeights.wSeq.toFixed(1)}) ×`}
      </button>
    {/if}

    <button type="button" onclick={onResetAll} class="rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-xs text-slate-300 cursor-pointer ml-auto">
      {lang === 'en' ? 'Reset' : 'Сбросить'}
    </button>
  </div>

  {#if availableTropes.length > 0}
    <div class="pt-3 border-t border-slate-800/80">
      <div class="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2">
        {lang === 'en' ? 'Multi-tag vibe & trope filter (AniList tags + reviews):' : 'Мульти-фильтр по вайбам и тропам (AniList tags + рецензии):'}
      </div>
      <div class="flex flex-wrap gap-1.5 content-start min-h-[96px] sm:min-h-[62px]">
        {#each availableTropes as [tKey, count] (tKey)}
          {@const active = selectedTags.includes(tKey)}
          <button
            type="button"
            aria-pressed={active}
            onclick={() => onToggleTag(tKey)}
            class="rounded-full border px-2.5 py-0.5 text-[11px] font-medium cursor-pointer transition {active ? 'border-indigo-400 bg-indigo-600/40 text-white' : 'border-slate-700/80 bg-slate-950/80 text-slate-300 hover:border-slate-500'}"
          >
            {(lang === 'en' ? tropeLabelsEn[tKey] : tropeLabels[tKey]) || tKey} <span class="text-slate-400 font-mono text-[10px]">{count}</span>
          </button>
        {/each}
      </div>
    </div>
  {/if}

  <div class="text-[11px] font-mono text-slate-400">
    {lang === 'en' ? 'Found:' : 'Найдено:'} <strong class="text-indigo-300">{totalFound}</strong> {lang === 'en' ? `of ${totalAll} unique titles` : `из ${totalAll} уникальных тайтлов`}
  </div>
</div>
