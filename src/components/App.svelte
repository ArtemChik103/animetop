<script>
  import { onMount, untrack } from 'svelte';
  import { readUrlState, writeUrlState } from '../utils/urlState.js';
  import { loadWatchlist, saveWatchlist } from '../utils/watchlist.js';
  import { computePresetRankedList, filterLeaderboardItems } from '../utils/leaderboardFilter.js';
  import {
    loadCustomWeights,
    saveCustomWeights,
    clearCustomWeights,
  } from '../utils/customPreset.js';
  import { loadLang, saveLang } from '../utils/i18n.js';
  import { hydrateCatalogLite, mergeCatalogText } from '../utils/catalogLite.js';
  import {
    buildAnimeSearchIndex,
    buildMalRankMap,
    buildHofRankMap,
    filterSeasonalLongRunning,
  } from '../utils/appRankHelpers.js';
  import Navbar from './Navbar.svelte';
  import SmartToolbar from './SmartToolbar.svelte';
  import LeaderboardTable from './LeaderboardTable.svelte';
  import AppModals from './AppModals.svelte';
  import AppStatusBanners from './AppStatusBanners.svelte';
  import AppHeroBanner from './AppHeroBanner.svelte';

  let { initialData = [], manifest = [], initialRankDiff = null, initialLang = 'ru' } = $props();

  let activeCollectionId = $state('2026-summer');
  let collectionsCache = $state({ '2026-summer': untrack(() => initialData) });
  let hydratedCollections = $state({});
  let isLoadingCollection = $state(false);
  let loadError = $state('');

  let animeList = $state(untrack(() => initialData));
  let isPersonalized = $state(false);
  let searchQuery = $state('');
  let selectedGenre = $state('all');
  let selectedStudio = $state('all');
  let selectedOrigin = $state('all');
  let selectedTier = $state('all');
  let selectedConf = $state('all');
  let onePerFranchise = $state(false);
  let newOnly = $state(true);
  let hideMvShorts = $state(false);
  let customWeights = $state(null); // { wRev, wCur, wSeq } | null
  let activePreset = $state('curator'); // 'curator' | 'critics' | 'reviews_first' | 'hall_of_fame'
  let viewMode = $state('table'); // 'table' | 'grid' | 'gems' | 'topology' | 'whatif' | 'analytics'
  let density = $state('comfortable');
  let hideWatched = $state(false);
  let watchlist = $state({ entries: {}, updatedAt: null });
  let shareToast = $state('');
  let urlReady = $state(false);
  let lang = $state(untrack(() => (initialLang === 'en' ? 'en' : 'ru')));
  let rankDiff = $state(untrack(() => initialRankDiff));

  function toggleLang() {
    lang = lang === 'en' ? 'ru' : 'en';
    saveLang(lang);
    if (typeof document !== 'undefined') {
      document.title = lang === 'en'
        ? 'AnimeTop | Honest CQI — Season Audit & Top-500'
        : 'AnimeTop | Аудит сезонов аниме и индекс Honest CQI';
    }
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('animetop-lang-change', { detail: lang }));
    }
  }
  let globalCatalog = $state([]);
  let globalCatalogLoaded = $state(false);
  let useGlobalSearch = $state(false);

  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');

  async function ensureGlobalCatalog() {
    if (globalCatalogLoaded) return globalCatalog;
    try {
      const [res, tRes] = await Promise.all([
        fetch(`${basePrefix}/data/catalog_lite.json`),
        fetch(`${basePrefix}/data/catalog_text.json`).catch(() => null),
      ]);
      if (res.ok) {
        const data = await res.json();
        const hydrated = Array.isArray(data) ? hydrateCatalogLite(data) : [];
        if (tRes && tRes.ok) {
          try { mergeCatalogText(hydrated, await tRes.json()); } catch { /* ignore */ }
        }
        globalCatalog = hydrated;
        globalCatalogLoaded = true;
      }
    } catch {
      // ignore fetch error
    }
    return globalCatalog;
  }

  function resetFilters() {
    searchQuery = '';
    selectedGenre = 'all';
    selectedStudio = 'all';
    selectedOrigin = 'all';
    selectedTier = 'all';
    selectedConf = 'all';
    newOnly = false;
    hideMvShorts = false;
  }

  function resetPersonalizedRanking() {
    if (collectionsCache[activeCollectionId]) {
      animeList = collectionsCache[activeCollectionId];
    }
    isPersonalized = false;
  }

  let activeManifestItem = $derived.by(() => {
    return manifest.find(c => c.id === activeCollectionId) || {
      id: '2026-summer',
      label: 'Лето 2026',
      group: 'season_2026',
      status_badge: 'Канонический аудит',
      description: 'Сезонный аудит Лета 2026: Re:ZERO 4, Steel Ball Run, Блич ТКВ: Бедствие, Неправильная память, Реинкарнация безработного 3 и Агент времени 3.'
    };
  });

  let dppCount = $derived(animeList.filter(a => a.is_dpp_diverse_pick).length || 10);

  const pendingPrefetches = new Map();

  function fetchCollectionData(id, forceFull = false) {
    if (!forceFull && hydratedCollections[id] && collectionsCache[id]) {
      return Promise.resolve(collectionsCache[id]);
    }
    if (pendingPrefetches.has(id)) return pendingPrefetches.get(id);

    const meta = manifest.find(c => c.id === id);
    const rawUrl = meta?.url || `/data/collections/${id}.json`;
    const liteRawUrl = rawUrl.replace('/data/collections/', '/data/collections_lite/');
    const liteUrl = liteRawUrl.startsWith('/') ? `${basePrefix}${liteRawUrl}` : liteRawUrl;
    const fullUrl = rawUrl.startsWith('/') ? `${basePrefix}${rawUrl}` : rawUrl;
    const p = fetch(liteUrl)
      .then((res) => (res.ok ? res : fetch(fullUrl)))
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        collectionsCache[id] = data;
        hydratedCollections[id] = true;
        if (activeCollectionId === id) {
          if (isPersonalized) {
            const byId = new Map(data.map((d) => [d.id, d]));
            animeList = animeList.map((it) => byId.get(it.id) || it);
          } else {
            animeList = data;
          }
          if (inspectedAnime) {
            const fullItem = data.find((d) => d.id === inspectedAnime.id);
            if (fullItem && !inspectedAnime.shap) {
              inspectedAnime = fullItem;
            }
          }
        }
        return data;
      })
      .finally(() => {
        pendingPrefetches.delete(id);
      });
    pendingPrefetches.set(id, p);
    return p;
  }

  function prefetchCollection(id) {
    if (!id || hydratedCollections[id] || pendingPrefetches.has(id)) return;
    fetchCollectionData(id).catch(() => {});
  }

  function ensureActiveFullData() {
    if (!hydratedCollections[activeCollectionId]) {
      fetchCollectionData(activeCollectionId, true).catch(() => {});
    }
  }

  function hydrateModalDetail(item) {
    const mid = String(item?.mal_id || item?.id || '');
    if (!mid || item?._detailHydrated) return;
    fetch(`${basePrefix}/api/v1/anime/${mid}.json`)
      .then((r) => (r.ok ? r.json() : null))
      .then((detail) => {
        if (!detail || !inspectedAnime) return;
        const curMid = String(inspectedAnime.mal_id || inspectedAnime.id || '');
        if (curMid !== mid) return;
        const merged = {
          ...inspectedAnime,
          ...detail,
          _detailHydrated: true,
          // Preserve collection-scoped rank and Kemeny rank so seasonal audits don't get overwritten by global values
          rank: inspectedAnime.rank ?? detail.rank,
          kemeny_rank: inspectedAnime.kemeny_rank ?? detail.kemeny_rank,
        };
        const ps = merged.preset_scores?.[activePreset];
        inspectedAnime = ps && activePreset !== 'curator' && activePreset !== 'curator_eb' && activePreset !== 'safe_lcb'
          ? {
              ...merged,
              ...ps,
              cultural: { ...(merged.cultural || {}), west_share: ps.west_share ?? merged.cultural?.west_share, east_share: ps.east_share ?? merged.cultural?.east_share },
              shap: rebuildShapWaterfall(merged, ps),
            }
          : merged;
      })
      .catch(() => {});
  }

  let shareToastTimer = null;

  function openAnimeDetail(item) {
    inspectedAnime = item;
    hydrateModalDetail(item);
    if (useGlobalSearch && item?.collection_id && item.collection_id !== activeCollectionId && manifest.some((c) => c.id === item.collection_id)) {
      fetchCollectionData(item.collection_id, true)
        .then((data) => {
          const hit = data.find((d) => String(d.id) === String(item.id) || String(d.mal_id) === String(item.mal_id));
          if (hit && inspectedAnime && String(inspectedAnime.id) === String(item.id)) {
            const ps = hit.preset_scores?.[activePreset];
            const merged = inspectedAnime.shap ? { ...hit, ...inspectedAnime } : hit;
            inspectedAnime = ps && activePreset !== 'curator'
              ? { ...merged, ...ps, cultural: { ...(merged.cultural || {}), west_share: ps.west_share ?? merged.cultural?.west_share, east_share: ps.east_share ?? merged.cultural?.east_share }, shap: rebuildShapWaterfall(merged, ps) }
              : merged;
          }
        })
        .catch(() => {});
      return;
    }
    ensureActiveFullData();
  }

  onMount(async () => {
    if (initialLang !== 'en') {
      lang = loadLang();
    } else {
      lang = 'en';
    }
    watchlist = loadWatchlist();
    if (typeof window !== 'undefined' && (window.location.hash || '').includes('taste=')) {
      isWatchlistOpen = true;
      ensureGlobalCatalog();
    }
    if (!rankDiff) {
      fetch(`${basePrefix}/data/rank_diff.json`)
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => { if (d && (d.risers?.length || d.fallers?.length)) rankDiff = d; })
        .catch(() => {});
    }
    try {
      const saved = localStorage.getItem('animetop_bookmarks');
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed)) bookmarks = parsed;
      }
    } catch (e) {
      console.warn("Could not load bookmarks from localStorage", e);
    }
    const initial = readUrlState();
    if (initial.preset) activePreset = initial.preset;
    if (initial.view) viewMode = initial.view;
    if (initial.q) searchQuery = initial.q;
    if (initial.genre) selectedGenre = initial.genre;
    if (initial.studio) selectedStudio = initial.studio;
    if (initial.origin) selectedOrigin = initial.origin;
    if (initial.hideWatched) hideWatched = true;
    if (initial.hideMv) hideMvShorts = true;
    if (initial.newOnly) newOnly = true;
    if (initial.wRev != null || initial.wCur != null || initial.wSeq != null) {
      customWeights = {
        wRev: initial.wRev ?? 1.0,
        wCur: initial.wCur ?? 1.0,
        wSeq: initial.wSeq ?? 1.0,
      };
      saveCustomWeights(customWeights);
    } else {
      const savedCw = loadCustomWeights();
      if (savedCw) customWeights = savedCw;
    }
    if (initial.col && initial.col !== activeCollectionId && manifest.some((c) => c.id === initial.col)) {
      await handleSelectCollection(initial.col);
    } else {
      ensureActiveFullData();
    }
    if (typeof initial.dedup === 'boolean') onePerFranchise = initial.dedup;
    if (initial.anime) {
      const target = animeList.find((it) => String(it.id) === String(initial.anime) || String(it.mal_id) === String(initial.anime));
      if (target) {
        inspectedAnime = target;
        hydrateModalDetail(target);
        ensureActiveFullData();
      } else {
        const gc = await ensureGlobalCatalog();
        const gHit = gc.find((it) => String(it.id) === String(initial.anime) || String(it.mal_id) === String(initial.anime));
        if (gHit) {
          inspectedAnime = gHit;
          hydrateModalDetail(gHit);
        }
      }
    }
    if (initial.compare?.length === 2) {
      await ensureGlobalCatalog();
      compareIds = initial.compare.map((cid) => {
        const hit = animeList.find((it) => String(it.id) === String(cid) || String(it.mal_id) === String(cid));
        return hit ? hit.id : cid;
      });
      isCompareOpen = true;
    }
    urlReady = true;
    return () => {
      if (shareToastTimer) clearTimeout(shareToastTimer);
    };
  });

  $effect(() => {
    if (!urlReady) return;
    writeUrlState({
      lang,
      col: activeCollectionId,
      preset: activePreset,
      view: viewMode,
      dedup: onePerFranchise,
      newOnly,
      hideWatched,
      hideMv: hideMvShorts,
      wRev: customWeights?.wRev ?? null,
      wCur: customWeights?.wCur ?? null,
      wSeq: customWeights?.wSeq ?? null,
      q: searchQuery.trim(),
      genre: selectedGenre,
      studio: selectedStudio,
      origin: selectedOrigin,
      anime: inspectedAnime?.id || '',
      compare: isCompareOpen && compareIds.length === 2 ? compareIds : [],
    });
  });

  function handleShareLink() {
    const url = writeUrlState({
      lang,
      col: activeCollectionId,
      preset: activePreset,
      view: viewMode,
      dedup: onePerFranchise,
      newOnly,
      hideWatched,
      hideMv: hideMvShorts,
      wRev: customWeights?.wRev ?? null,
      wCur: customWeights?.wCur ?? null,
      wSeq: customWeights?.wSeq ?? null,
      q: searchQuery.trim(),
      genre: selectedGenre,
      studio: selectedStudio,
      origin: selectedOrigin,
      anime: inspectedAnime?.id || '',
      compare: isCompareOpen && compareIds.length === 2 ? compareIds : [],
    });
    if (navigator.clipboard?.writeText && url) {
      navigator.clipboard.writeText(url).catch(() => {});
    }
    shareToast = lang === 'en' ? 'Link copied!' : 'Ссылка скопирована!';
    if (shareToastTimer) clearTimeout(shareToastTimer);
    shareToastTimer = setTimeout(() => { shareToast = ''; }, 2400);
  }

  function handleUpdateWatchlist(nextWl) {
    watchlist = nextWl;
    saveWatchlist(nextWl);
  }

  $effect(() => {
    if (viewMode === 'topology' || viewMode === 'whatif' || viewMode === 'gems') {
      ensureActiveFullData();
    }
    if (viewMode === 'clash' || viewMode === 'timetest' || viewMode === 'hyperadar') {
      ensureActiveFullData();
      ensureGlobalCatalog();
    }
  });

  async function handleSelectCollection(id) {
    if (activeCollectionId === id) return;
    activeCollectionId = id;
    onePerFranchise = id === 'all-time';
    newOnly = id.startsWith('2026-') && !id.endsWith('-year');
    loadError = '';
    inspectedAnime = null;
    compareIds = [];
    isPersonalized = false;

    if (hydratedCollections[id] && collectionsCache[id]) {
      animeList = collectionsCache[id];
      return;
    }

    isLoadingCollection = true;
    try {
      const data = await fetchCollectionData(id);
      if (activeCollectionId === id) {
        animeList = data;
      }
    } catch (e) {
      console.error("Failed to load collection", id, e);
      loadError = lang === 'en'
        ? `Failed to load collection (${id}). Check that the data file exists.`
        : `Не удалось загрузить коллекцию (${id}). Проверьте наличие файла данных.`;
    } finally {
      isLoadingCollection = false;
    }
  }

  let bookmarks = $state([]);
  let compareIds = $state([]);
  let inspectedAnime = $state(null);
  let isBookmarksOpen = $state(false);
  let isCompareOpen = $state(false);
  let isFormulaOpen = $state(false);
  let isDagOpen = $state(false);
  let isRadarOpen = $state(false);
  let isQuizOpen = $state(false);
  let isBingeOpen = $state(false);
  let isWatchlistOpen = $state(false);

  // Save bookmarks to localStorage (loaded once in onMount)
  function toggleBookmark(id) {
    if (bookmarks.includes(id)) {
      bookmarks = bookmarks.filter(b => b !== id);
    } else {
      bookmarks = [...bookmarks, id];
    }
    try {
      localStorage.setItem('animetop_bookmarks', JSON.stringify(bookmarks));
    } catch (e) {
      console.warn("Could not save bookmarks", e);
    }
  }

  function toggleCompare(id) {
    if (compareIds.includes(id)) {
      compareIds = compareIds.filter(c => c !== id);
    } else {
      if (compareIds.length >= 2) {
        compareIds = [compareIds[1], id];
      } else {
        compareIds = [...compareIds, id];
      }
    }
    if (compareIds.length === 2) {
      isCompareOpen = true;
    }
  }

  // Extract unique genres and studios for filters
  let allGenres = $derived.by(() => {
    const set = new Set();
    animeList.forEach(a => {
      if (Array.isArray(a.genres)) {
        a.genres.forEach(g => set.add(g));
      } else if (a.primary_genre) {
        set.add(a.primary_genre);
      }
    });
    return Array.from(set).sort();
  });

  let allStudios = $derived.by(() => {
    const set = new Set();
    animeList.forEach(a => {
      if (a.studio && a.studio !== 'Unknown') set.add(a.studio);
    });
    return Array.from(set).sort();
  });

  // Precompute lowercase search blobs once per collection instead of per keystroke
  let searchIndex = $derived.by(() => buildAnimeSearchIndex(animeList));

  // Apply selected scoring preset (incl. experimental EB-Shrink) + optional custom What-If slider weights
  let presetRankedList = $derived.by(() =>
    computePresetRankedList(animeList, activePreset, customWeights, isPersonalized)
  );

  // Reference rank maps for ▲/▼ rank-shift badges vs MAL and Hall of Fame
  let malRankMap = $derived.by(() => buildMalRankMap(animeList));

  let hofRankMap = $derived.by(() => buildHofRankMap(animeList));

  let activeAvgCqi = $derived.by(() => {
    if (!presetRankedList.length) return activeManifestItem.avg_cqi ? activeManifestItem.avg_cqi.toFixed(2) : '8.00';
    return (presetRankedList.reduce((acc, a) => acc + (a.cqi || 0), 0) / presetRankedList.length).toFixed(2);
  });

  let seasonalLongRunningList = $derived.by(() =>
    filterSeasonalLongRunning(presetRankedList, activeManifestItem.group === 'season_2026', newOnly)
  );

  // Filtered dataset (supports global search across all collections with full filter parity)
  let filteredList = $derived.by(() => {
    const wlEntries = watchlist?.entries || {};
    const basePreset = activePreset === 'curator_eb' || activePreset === 'safe_lcb' ? 'curator' : activePreset;
    const isGlobal = useGlobalSearch && globalCatalog.length > 0;
    const sourceList = isGlobal
      ? globalCatalog.map((it, idx) => {
          const ps = basePreset !== 'curator' ? it.preset_scores?.[basePreset] : null;
          return ps
            ? { ...it, cqi: ps.cqi ?? ps.cqi_rank, cqi_rank: ps.cqi_rank, delta: ps.delta, rank: it.global_rank || idx + 1 }
            : { ...it, rank: it.global_rank || idx + 1 };
        })
      : presetRankedList;
    return filterLeaderboardItems({
      sourceList,
      isGlobal,
      isSeasonalGroup: activeManifestItem.group === 'season_2026',
      searchIndex,
      wlEntries,
      searchQuery,
      selectedGenre,
      selectedStudio,
      selectedOrigin,
      selectedTier,
      selectedConf,
      onePerFranchise,
      newOnly,
      hideMvShorts,
      hideWatched,
    });
  });
</script>

<div class="min-h-screen flex flex-col bg-[#080c14] text-slate-100 font-sans selection:bg-indigo-500/30 selection:text-indigo-200">
 <Navbar
    {animeList}
    {manifest}
    {activeCollectionId}
    activeCollectionLabel={activeManifestItem.label}
    {lang}
    onToggleLang={toggleLang}
    onSelectCollection={handleSelectCollection}
    onPrefetchCollection={prefetchCollection}
    onOpenFormula={() => isFormulaOpen = true}
  />

 <main class="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
    {#if loadError}
 <div class="rounded-2xl border border-rose-500/40 bg-rose-950/50 px-4 py-3 text-xs text-rose-200 flex items-center justify-between">
 <span>{loadError}</span>
 <button type="button" onclick={() => loadError = ''} aria-label={lang === 'en' ? 'Dismiss error' : 'Скрыть уведомление об ошибке'} class="text-rose-300 hover:text-white font-bold px-2">×</button>
 </div>
    {/if}
  <AppHeroBanner
    {activeManifestItem}
    {activeCollectionId}
    {hydratedCollections}
    {animeList}
    {presetRankedList}
    leaderItem={filteredList[0] || presetRankedList[0] || null}
    {isLoadingCollection}
    {dppCount}
    {activeAvgCqi}
    {rankDiff}
    {lang}
    {basePrefix}
  />

  <!-- Smart Toolbar -->
  <SmartToolbar
      bind:searchQuery
      bind:selectedGenre
      bind:selectedStudio
      bind:selectedOrigin
      bind:selectedTier
      bind:selectedConf
      bind:onePerFranchise
      bind:newOnly
      bind:hideMvShorts
      isSeasonalCollection={activeManifestItem.group === 'season_2026'}
      bind:activePreset
      {lang}
      bind:viewMode
      bind:density
      genres={allGenres}
      studios={allStudios}
      totalCount={animeList.length}
      filteredCount={filteredList.length}
      bookmarkCount={bookmarks.length}
      compareCount={compareIds.length}
      onOpenBookmarks={() => isBookmarksOpen = true}
      onOpenCompare={() => {
        ensureActiveFullData();
        ensureGlobalCatalog();
        if (compareIds.length >= 2) {
          isCompareOpen = true;
        } else if (animeList.length >= 2) {
          compareIds = [animeList[0].id, animeList[1].id];
          isCompareOpen = true;
        }
      }}
      onOpenQuiz={() => { ensureActiveFullData(); isQuizOpen = true; }}
      onOpenDag={() => { ensureActiveFullData(); isDagOpen = true; }}
      onOpenRadar={() => { ensureActiveFullData(); isRadarOpen = true; }}
      onOpenBinge={() => { ensureActiveFullData(); isBingeOpen = true; }}
      onOpenWatchlist={() => { ensureGlobalCatalog(); isWatchlistOpen = true; }}
      onShareLink={handleShareLink}
      watchlistCount={Object.keys(watchlist?.entries || {}).length}
      {shareToast}
    />

  <AppStatusBanners
    {lang}
    {searchQuery}
    {useGlobalSearch}
    manifestCount={manifest.length}
    globalCatalogCount={globalCatalog.length}
    {customWeights}
    {isPersonalized}
    onToggleGlobalSearch={async () => {
      if (!useGlobalSearch) await ensureGlobalCatalog();
      useGlobalSearch = !useGlobalSearch;
    }}
    onResetCustomWeights={() => { customWeights = null; clearCustomWeights(); }}
    onResetPersonalized={resetPersonalizedRanking}
  />

  <!-- Active View -->
    {#if viewMode === 'table'}
  <LeaderboardTable
        animeList={filteredList}
        {bookmarks}
        {compareIds}
        {malRankMap}
        {hofRankMap}
        {activePreset}
        {lang}
        isGlobalSearch={useGlobalSearch}
        dedupActive={onePerFranchise}
        onSelectAnime={openAnimeDetail}
        onToggleBookmark={toggleBookmark}
        onToggleCompare={toggleCompare}
        onResetFilters={resetFilters}
      />
      {#if seasonalLongRunningList.length > 0}
        <section class="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 sm:p-5 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 class="text-sm font-extrabold text-slate-100">
                {lang === 'en' ? `Continuing long-running titles (${seasonalLongRunningList.length})` : `Продолжающиеся долгострои сезона (${seasonalLongRunningList.length})`}
              </h2>
              <p class="text-[11px] text-slate-400">
                {lang === 'en' ? 'Series airing for over 12 months — grouped separately so seasonal premieres stay clear.' : 'Сериалы в эфире больше 12 месяцев — вынесены отдельно, чтобы не перекрывать новинки сезона.'}
              </p>
            </div>
            <button
              type="button"
              onclick={() => { newOnly = false; }}
              class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1.5 text-[11px] font-semibold text-slate-300 cursor-pointer"
            >
              {lang === 'en' ? 'Show in main table' : 'Вернуть в общую таблицу'}
            </button>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {#each seasonalLongRunningList as lr (lr.id)}
              <button
                type="button"
                onclick={() => openAnimeDetail(lr)}
                class="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 hover:border-cyan-600/50 px-3 py-2 text-left transition cursor-pointer"
              >
                <div class="min-w-0">
                  <div class="text-xs font-bold text-slate-100 truncate">{lr.en}</div>
                  <div class="text-[10px] text-slate-400 truncate">{lr.studio || 'Unknown'} • {lr.age_months ? `${Math.round(lr.age_months)} ${lang === 'en' ? 'mo.' : 'мес.'}` : (lang === 'en' ? 'airing' : 'онгоинг')}</div>
                </div>
                <span class="shrink-0 font-mono text-xs font-extrabold text-cyan-300">{(lr.cqi_rank ?? lr.cqi ?? 0).toFixed(2)}</span>
              </button>
            {/each}
          </div>
        </section>
      {/if}
    {:else if viewMode === 'grid'}
      {#await import('./AnimeGrid.svelte') then { default: AnimeGrid }}
        <AnimeGrid
          animeList={filteredList}
          {density}
          {lang}
          {bookmarks}
          {compareIds}
          onSelectAnime={openAnimeDetail}
          onToggleBookmark={toggleBookmark}
          onToggleCompare={toggleCompare}
          onResetFilters={resetFilters}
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
          onSelectAnime={openAnimeDetail}
          onToggleCompare={toggleCompare}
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
          onSelectAnime={openAnimeDetail}
          onToggleCompare={toggleCompare}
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
          onSelectAnime={openAnimeDetail}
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
          onSelectAnime={openAnimeDetail}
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
          onSelectAnime={openAnimeDetail}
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
          onSelectAnime={openAnimeDetail}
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
          onSelectAnime={openAnimeDetail}
        />
      {:catch}
        <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
          {lang === 'en' ? 'Failed to load Analytics view. Reload the page.' : 'Не удалось загрузить вкладку аналитики. Обновите страницу.'}
        </div>
      {/await}
    {/if}
 </main>

  <AppModals
    {animeList}
    {filteredList}
    {presetRankedList}
    {globalCatalog}
    {bookmarks}
    {lang}
    {watchlist}
    bind:hideWatched
    bind:isCompareOpen
    bind:compareIds
    bind:isBookmarksOpen
    bind:isFormulaOpen
    bind:isDagOpen
    bind:isRadarOpen
    bind:isQuizOpen
    bind:isBingeOpen
    bind:isWatchlistOpen
    bind:inspectedAnime
    onToggleBookmark={toggleBookmark}
    onShareCompare={handleShareLink}
    onApplyRanking={(reordered) => {
      animeList = reordered;
      isPersonalized = true;
    }}
    onUpdateWatchlist={handleUpdateWatchlist}
    onSelectAnime={openAnimeDetail}
  />

 <!-- Footer -->
 <footer class="mt-12 border-t border-slate-800/80 bg-slate-950 py-6 text-center text-xs text-slate-500">
   <div class="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3">
     <p class="text-[11px] text-slate-400">
       {lang === 'en' ? 'AnimeTop • Honest CQI. Poster rights belong to their respective owners.' : 'AnimeTop • Honest CQI. Права на постеры и названия принадлежат правообладателям.'}
     </p>
     <nav aria-label={lang === 'en' ? 'Footer links' : 'Ссылки в подвале'} class="flex flex-wrap items-center justify-center gap-4 text-[11px] text-slate-400">
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/methodology/`} class="hover:text-slate-200 transition">{lang === 'en' ? 'Methodology' : 'Методология'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/lab/`} class="hover:text-slate-200 transition">{lang === 'en' ? 'Lab' : 'Лаборатория'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/developers/`} class="hover:text-slate-200 transition">{lang === 'en' ? 'API' : 'API'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/privacy/`} class="hover:text-slate-200 transition">{lang === 'en' ? 'Privacy' : 'Приватность'}</a>
       <a href="https://github.com/ArtemChik103/animetop" target="_blank" rel="noopener noreferrer" class="hover:text-slate-200 transition">GitHub</a>
     </nav>
   </div>
 </footer>
</div>
