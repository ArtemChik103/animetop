<script>
  import { saveCustomWeights } from '../utils/customPreset.js';

  let {
    viewMode = $bindable('table'),
    filteredList = [],
    presetRankedList = [],
    globalCatalog = [],
    density = 'comfortable',
    lang = 'en',
    bookmarks = [],
    compareIds = [],
    activePreset = 'curator',
    customWeights = $bindable(null),
    onSelectAnime = null,
    onToggleBookmark = null,
    onToggleCompare = null,
    onResetFilters = null,
  } = $props();
</script>

{#if viewMode === 'grid'}
  {#await import('./AnimeGrid.svelte') then { default: AnimeGrid }}
    <AnimeGrid
      animeList={filteredList}
      {density}
      {lang}
      {bookmarks}
      {compareIds}
      {onSelectAnime}
      {onToggleBookmark}
      {onToggleCompare}
      {onResetFilters}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load grid view. Check your connection and reload.' : 'Не удалось загрузить модуль карточек. Проверьте соединение и обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'gems'}
  {#await import('./GemRadarView.svelte') then { default: GemRadarView }}
    <GemRadarView
      animeList={filteredList}
      {compareIds}
      {lang}
      {onSelectAnime}
      {onToggleCompare}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load Gem Radar. Reload the page.' : 'Не удалось загрузить «Радар находок». Обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'clash'}
  {#await import('./EastWestClashView.svelte') then { default: EastWestClashView }}
    <EastWestClashView
      animeList={presetRankedList}
      {globalCatalog}
      {compareIds}
      {lang}
      {onSelectAnime}
      {onToggleCompare}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load East vs West view. Reload the page.' : 'Не удалось загрузить витрину «Восток vs Запад». Обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'timetest'}
  {#await import('./TimeTestView.svelte') then { default: TimeTestView }}
    <TimeTestView
      animeList={presetRankedList}
      {globalCatalog}
      {lang}
      {onSelectAnime}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load Time Test view. Reload the page.' : 'Не удалось загрузить витрину «Проверка временем». Обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'hyperadar'}
  {#await import('./HypeRadarView.svelte') then { default: HypeRadarView }}
    <HypeRadarView
      animeList={presetRankedList}
      {globalCatalog}
      {lang}
      {onSelectAnime}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load Hype Radar. Reload the page.' : 'Не удалось загрузить «Радар хайпа». Обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'topology'}
  {#await import('./TopologicalMap.svelte') then { default: TopologicalMap }}
    <TopologicalMap
      animeList={presetRankedList}
      {lang}
      {onSelectAnime}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load topological map. Reload the page.' : 'Не удалось загрузить топологическую карту. Обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'whatif'}
  {#await import('./WhatIfSimulator.svelte') then { default: WhatIfSimulator }}
    <WhatIfSimulator
      animeList={presetRankedList}
      {activePreset}
      {lang}
      initialWeights={customWeights}
      {onSelectAnime}
      onApplyWeights={(w) => {
        customWeights = w;
        saveCustomWeights(w);
        viewMode = 'table';
      }}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load What-If simulator. Reload the page.' : 'Не удалось загрузить симулятор What-If. Обновите страницу.'}
    </div>
  {/await}
{:else if viewMode === 'analytics'}
  {#await import('./StudioDecadeAnalytics.svelte') then { default: StudioDecadeAnalytics }}
    <StudioDecadeAnalytics
      animeList={presetRankedList}
      {lang}
      {onSelectAnime}
    />
  {:catch}
    <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
      {lang === 'en' ? 'Failed to load Analytics view. Reload the page.' : 'Не удалось загрузить вкладку аналитики. Обновите страницу.'}
    </div>
  {/await}
{/if}
