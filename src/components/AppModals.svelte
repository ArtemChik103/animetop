<script>
  let {
    animeList = [],
    filteredList = [],
    presetRankedList = [],
    globalCatalog = [],
    bookmarks = [],
    lang = 'ru',
    watchlist = { entries: {}, updatedAt: null },
    hideWatched = $bindable(false),
    isCompareOpen = $bindable(false),
    compareIds = $bindable([]),
    isBookmarksOpen = $bindable(false),
    isFormulaOpen = $bindable(false),
    isDagOpen = $bindable(false),
    isRadarOpen = $bindable(false),
    isQuizOpen = $bindable(false),
    isBingeOpen = $bindable(false),
    isWatchlistOpen = $bindable(false),
    inspectedAnime = $bindable(null),
    onToggleBookmark = () => {},
    onShareCompare = () => {},
    onApplyRanking = () => {},
    onUpdateWatchlist = () => {},
    onSelectAnime = () => {},
  } = $props();
</script>

<!-- 1v1 Compare Modal -->
{#if isCompareOpen}
  {#await import('./CompareModal.svelte') then { default: CompareModal }}
    <CompareModal
      {animeList}
      {globalCatalog}
      {compareIds}
      {lang}
      onChangeCompare={(idx, newId) => {
        const next = [...compareIds];
        next[idx] = newId;
        compareIds = next;
      }}
      onClose={() => (isCompareOpen = false)}
      {onShareCompare}
    />
  {/await}
{/if}

<!-- Bookmarks Drawer -->
{#if isBookmarksOpen}
  {#await import('./BookmarksDrawer.svelte') then { default: BookmarksDrawer }}
    <BookmarksDrawer
      isOpen={true}
      {animeList}
      {bookmarks}
      {lang}
      onClose={() => (isBookmarksOpen = false)}
      onSelectAnime={(item) => (inspectedAnime = item)}
      {onToggleBookmark}
    />
  {/await}
{/if}

<!-- Formula & Methodology Modal -->
{#if isFormulaOpen}
  {#await import('./FormulaModal.svelte') then { default: FormulaModal }}
    <FormulaModal isOpen={true} {lang} onClose={() => (isFormulaOpen = false)} />
  {/await}
{/if}

<!-- Franchise DAG Viewer Modal -->
{#if isDagOpen}
  {#await import('./FranchiseDagViewer.svelte') then { default: FranchiseDagViewer }}
    <FranchiseDagViewer
      animeList={filteredList}
      selectedAnime={inspectedAnime}
      {lang}
      onClose={() => (isDagOpen = false)}
      onSelectAnime={(item) => {
        inspectedAnime = item;
      }}
    />
  {/await}
{/if}

<!-- 5D Radar Compatibility Modal -->
{#if isRadarOpen}
  {#await import('./RadarCompatibilityOverlay.svelte') then { default: RadarCompatibilityOverlay }}
    <RadarCompatibilityOverlay
      anime={inspectedAnime || animeList[0]}
      {lang}
      onClose={() => (isRadarOpen = false)}
    />
  {/await}
{/if}

<!-- Taste Discovery Bandit Quiz Modal -->
{#if isQuizOpen}
  {#await import('./TasteBanditQuiz.svelte') then { default: TasteBanditQuiz }}
    <TasteBanditQuiz
      {animeList}
      {lang}
      onClose={() => (isQuizOpen = false)}
      {onApplyRanking}
    />
  {/await}
{/if}

<!-- Binge vs Weekly Viewing Advisor Modal -->
{#if isBingeOpen}
  {#await import('./BingeWeeklyAdvisorModal.svelte') then { default: BingeWeeklyAdvisorModal }}
    <BingeWeeklyAdvisorModal
      isOpen={true}
      animeList={filteredList}
      selectedAnime={inspectedAnime}
      {lang}
      onClose={() => (isBingeOpen = false)}
      onSelectAnime={(item) => (inspectedAnime = item)}
    />
  {/await}
{/if}

<!-- Local MAL XML Watchlist Drawer -->
{#if isWatchlistOpen}
  {#await import('./WatchlistDrawer.svelte') then { default: WatchlistDrawer }}
    <WatchlistDrawer
      isOpen={true}
      animeList={presetRankedList}
      {globalCatalog}
      {lang}
      {watchlist}
      bind:hideWatched
      {onUpdateWatchlist}
      {onSelectAnime}
      onClose={() => (isWatchlistOpen = false)}
    />
  {/await}
{/if}

<!-- Title Detail Modal (kept last so it layers cleanly above DAG/Binge/Compare) -->
{#if inspectedAnime}
  {#await import('./AnimeModal.svelte') then { default: AnimeModal }}
    <AnimeModal
      anime={inspectedAnime}
      {animeList}
      {lang}
      {onSelectAnime}
      onClose={() => (inspectedAnime = null)}
    />
  {/await}
{/if}
