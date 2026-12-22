<script>
  import { onMount, untrack } from 'svelte';
  import { pluralizeTitles, rebuildShapWaterfall } from '../utils/formatters.js';
  import { readUrlState, writeUrlState } from '../utils/urlState.js';
  import { loadWatchlist, saveWatchlist } from '../utils/watchlist.js';
  import { isMvOrPromoShort } from '../utils/moodFilter.js';
  import {
    loadCustomWeights,
    saveCustomWeights,
    clearCustomWeights,
    hasCustomWeights,
    computeCustomPresetScore,
  } from '../utils/customPreset.js';
  import { tr, loadLang, saveLang } from '../utils/i18n.js';
  import Navbar from './Navbar.svelte';
  import SmartToolbar from './SmartToolbar.svelte';
  import LeaderboardTable from './LeaderboardTable.svelte';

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
      const res = await fetch(`${basePrefix}/data/catalog_index.json`);
      if (res.ok) {
        const data = await res.json();
        globalCatalog = Array.isArray(data) ? data : [];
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
    const url = rawUrl.startsWith('/') ? `${basePrefix}${rawUrl}` : rawUrl;
    const p = fetch(url)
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
            if (fullItem) inspectedAnime = fullItem;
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

  let shareToastTimer = null;

  function openAnimeDetail(item) {
    inspectedAnime = item;
    if (useGlobalSearch && item?.collection_id && item.collection_id !== activeCollectionId && manifest.some((c) => c.id === item.collection_id)) {
      fetchCollectionData(item.collection_id, true)
        .then((data) => {
          const hit = data.find((d) => String(d.id) === String(item.id) || String(d.mal_id) === String(item.mal_id));
          if (hit && inspectedAnime && String(inspectedAnime.id) === String(item.id)) {
            const ps = hit.preset_scores?.[activePreset];
            inspectedAnime = ps && activePreset !== 'curator'
              ? { ...hit, ...ps, cultural: { ...(hit.cultural || {}), west_share: ps.west_share ?? hit.cultural?.west_share, east_share: ps.east_share ?? hit.cultural?.east_share }, shap: rebuildShapWaterfall(hit, ps) }
              : hit;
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
        ensureActiveFullData();
      } else {
        const gc = await ensureGlobalCatalog();
        const gHit = gc.find((it) => String(it.id) === String(initial.anime) || String(it.mal_id) === String(initial.anime));
        if (gHit) inspectedAnime = gHit;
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
  let searchIndex = $derived.by(() => {
    const map = new Map();
    for (const item of animeList) {
      map.set(
        item.id,
        `${item.en || ''} ${item.ru || ''} ${item.jp || ''} ${item.studio || ''} ${(item.genres || []).join(' ')}`.toLowerCase()
      );
    }
    return map;
  });

  // Apply selected scoring preset + optional custom What-If slider weights
  let presetRankedList = $derived.by(() => {
    const applyCw = hasCustomWeights(customWeights);
    if (isPersonalized || (activePreset === 'curator' && !applyCw)) {
      return animeList;
    }
    const mapped = animeList.map(item => {
      const ps = activePreset !== 'curator' ? item.preset_scores?.[activePreset] : null;
      let next = ps ? {
        ...item,
        cqi: ps.cqi,
        cqi_rank: ps.cqi_rank,
        delta: ps.delta,
        ci_95: ps.ci_95 ?? item.ci_95,
        calibrated_base: ps.calibrated_base ?? item.calibrated_base,
        rev_adj: ps.rev_adj ?? item.rev_adj,
        ret_adj: ps.ret_adj ?? item.ret_adj,
        passion_adj: ps.passion_adj ?? item.passion_adj,
        peak_adj: ps.peak_adj ?? item.peak_adj,
        niche_adj: ps.niche_adj ?? item.niche_adj,
        curatorial_adj: ps.curatorial_adj ?? item.curatorial_adj,
        curatorial_compression: ps.curatorial_compression ?? item.curatorial_compression,
        cooling_drift: ps.cooling_drift ?? item.cooling_drift,
        sigma_age: ps.sigma_age ?? item.sigma_age,
        se_total: ps.se_total ?? item.se_total,
        sequel_info: item.sequel_info ? { ...item.sequel_info, discount: ps.b_seq ?? item.sequel_info.discount } : item.sequel_info,
        cultural: item.cultural ? { ...item.cultural, west_share: ps.west_share ?? item.cultural.west_share, east_share: ps.east_share ?? item.cultural.east_share } : item.cultural,
        shap: rebuildShapWaterfall(item, ps),
      } : { ...item };

      if (applyCw && customWeights) {
        const sc = computeCustomPresetScore(next, customWeights, activePreset);
        next.cqi = sc.cqi;
        next.cqi_rank = sc.cqi_rank;
        next.delta = sc.delta;
      }
      return next;
    });
    mapped.sort((a, b) => {
      const ra = a.cqi_rank ?? a.cqi ?? 0;
      const rb = b.cqi_rank ?? b.cqi ?? 0;
      if (rb !== ra) return rb - ra;
      const ca = a.cqi ?? 0;
      const cb = b.cqi ?? 0;
      if (cb !== ca) return cb - ca;
      return (b.mal_score ?? 0) - (a.mal_score ?? 0);
    });
    return mapped.map((it, idx) => ({ ...it, rank: idx + 1, is_curated_top20: idx < 20 }));
  });

  // Reference rank maps for ▲/▼ rank-shift badges vs MAL and Hall of Fame
  let malRankMap = $derived.by(() => {
    const sorted = [...animeList].sort((a, b) => (b.mal_score ?? 0) - (a.mal_score ?? 0) || (a.rank ?? 999) - (b.rank ?? 999));
    return new Map(sorted.map((it, idx) => [it.id, idx + 1]));
  });

  let hofRankMap = $derived.by(() => {
    const sorted = [...animeList].sort((a, b) => {
      const ra = a.preset_scores?.hall_of_fame?.cqi_rank ?? a.cqi_rank ?? 0;
      const rb = b.preset_scores?.hall_of_fame?.cqi_rank ?? b.cqi_rank ?? 0;
      return rb - ra;
    });
    return new Map(sorted.map((it, idx) => [it.id, idx + 1]));
  });

  let activeAvgCqi = $derived.by(() => {
    if (!presetRankedList.length) return activeManifestItem.avg_cqi ? activeManifestItem.avg_cqi.toFixed(2) : '8.00';
    return (presetRankedList.reduce((acc, a) => acc + (a.cqi || 0), 0) / presetRankedList.length).toFixed(2);
  });

  let seasonalLongRunningList = $derived.by(() => {
    if (activeManifestItem.group !== 'season_2026' || !newOnly) return [];
    return presetRankedList.filter((item) =>
      item.format_type === 'long_running' ||
      (item.airing_status === 'currently_airing' && Number(item.age_months ?? 0) >= 12)
    );
  });

  // Filtered dataset (supports global search across all 12 collections with full filter parity)
  let filteredList = $derived.by(() => {
    const q = searchQuery.toLowerCase().trim();
    const wlEntries = watchlist?.entries || {};
    const sourceList = (useGlobalSearch && globalCatalog.length)
      ? globalCatalog.map((it, idx) => {
          const ps = activePreset !== 'curator' ? it.preset_scores?.[activePreset] : null;
          return ps
            ? { ...it, cqi: ps.cqi, cqi_rank: ps.cqi_rank, delta: ps.delta, rank: it.global_rank || idx + 1 }
            : { ...it, rank: it.global_rank || idx + 1 };
        })
      : presetRankedList;
    const isGlobal = useGlobalSearch && globalCatalog.length > 0;
    const filtered = sourceList.filter(item => {
      // Hide already watched (from local MAL XML import)
      if (hideWatched) {
        const w = wlEntries[String(item.mal_id ?? item.id)];
        if (w && w.status !== 'Plan to Watch') return false;
      }

      // Hide MV / PV / promo shorts
      if (hideMvShorts && isMvOrPromoShort(item)) return false;

      // Seasonal "new releases only" filter (hides long-running titles >12 months)
      if (newOnly && !isGlobal && activeManifestItem.group === 'season_2026') {
        const isLongRunning = (item.format_type === 'long_running') || (item.airing_status === 'currently_airing' && Number(item.age_months ?? 0) >= 12);
        if (isLongRunning) return false;
      }

      // Search filter
      if (q) {
        const blob = isGlobal
          ? `${item.en || ''} ${item.ru || ''} ${item.jp || ''} ${item.studio || ''} ${(item.genres || []).join(' ')}`.toLowerCase()
          : (searchIndex.get(item.id) || '');
        if (!blob.includes(q)) return false;
      }

      // Genre filter
      if (selectedGenre !== 'all') {
        const genres = item.genres || [item.primary_genre];
        if (!genres.includes(selectedGenre)) return false;
      }

      // Studio filter
      if (selectedStudio !== 'all') {
        if (item.studio !== selectedStudio) return false;
      }

      // Origin filter (Anime vs Donghua)
      if (selectedOrigin === 'anime') {
        if (item.is_donghua || item.country === 'CN') return false;
      } else if (selectedOrigin === 'donghua') {
        if (!(item.is_donghua || item.country === 'CN')) return false;
      }

      // Data confidence filter
      if (selectedConf === 'high') {
        if (String(item.confidence_tier || '') !== 'high') return false;
      } else if (selectedConf === 'no_low') {
        if (String(item.confidence_tier || '') === 'low') return false;
      }

      // Tier filter (skipped only for fields absent from compact globalCatalog)
      if (selectedTier === 'top10') {
        if (item.rank > 10) return false;
      } else if (selectedTier === 'curated') {
        if (item.rank > 20) return false;
      } else if (!isGlobal && selectedTier === 'gems') {
        if (!item.is_hidden_gem) return false;
      } else if (!isGlobal && selectedTier === 'dpp') {
        if (!item.is_dpp_diverse_pick) return false;
      } else if (!isGlobal && selectedTier === 'wars') {
        if (!item.is_review_bombed && (item.cross_sigma || 0) < 1.6) return false;
      }

      return true;
    });

    if (!onePerFranchise) return filtered;
    const seenFranchises = new Set();
    return filtered.filter(item => {
      const fKey = item.sequel_info?.franchise_id || item.sequel_info?.root_title || String(item.id);
      if (seenFranchises.has(fKey)) return false;
      seenFranchises.add(fKey);
      return true;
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

  {#if searchQuery.trim().length >= 2 || useGlobalSearch}
    <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-3.5 py-2 text-xs">
      <span class="text-slate-300">
        {useGlobalSearch
          ? (lang === 'en'
            ? `Global catalog across all ${manifest.length || 24} collections (${globalCatalog.length} unique titles)`
            : `Глобальный каталог по всем ${manifest.length || 24} коллекциям (${globalCatalog.length} уникальных тайтлов)`)
          : (lang === 'en' ? 'Searching current collection only.' : 'Поиск выполняется только по текущей коллекции.')}
      </span>
      <button
        type="button"
        onclick={async () => {
          if (!useGlobalSearch) await ensureGlobalCatalog();
          useGlobalSearch = !useGlobalSearch;
        }}
        class="rounded-lg border px-2.5 py-1 text-[11px] font-semibold cursor-pointer transition {useGlobalSearch ? 'border-emerald-500/60 bg-emerald-950/60 text-emerald-300' : 'border-indigo-500/50 bg-indigo-950/50 text-indigo-300'}"
      >
        {useGlobalSearch
          ? (lang === 'en' ? 'Back to collection' : 'Вернуться к коллекции')
          : (lang === 'en' ? 'Search all years' : 'Искать по всем годам')}
      </button>
    </div>
  {/if}

  {#if hasCustomWeights(customWeights) && customWeights}
    <div class="rounded-2xl border border-amber-600/50 bg-amber-950/40 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
      <span class="text-amber-200 font-medium font-mono">
        {lang === 'en'
          ? `What-If custom weights: reviews ${customWeights.wRev.toFixed(2)}× • curation ${customWeights.wCur.toFixed(2)}× • sequel funnel ${Math.round(customWeights.wSeq * 100)}%`
          : `Кастомные веса What-If: рецензии ${customWeights.wRev.toFixed(2)}× • кураторство ${customWeights.wCur.toFixed(2)}× • воронка сиквелов ${Math.round(customWeights.wSeq * 100)}%`}
      </span>
      <button
        type="button"
        onclick={() => { customWeights = null; clearCustomWeights(); }}
        class="rounded-lg border border-amber-500/50 bg-amber-900/60 hover:bg-amber-800 px-3 py-1 text-[11px] font-semibold text-white transition cursor-pointer"
      >
        {lang === 'en' ? 'Reset to preset' : 'Сбросить к пресету'}
      </button>
    </div>
  {/if}

  {#if isPersonalized}
    <div class="rounded-2xl border border-indigo-600/50 bg-indigo-950/40 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
      <span class="text-indigo-200 font-medium">
        {lang === 'en'
          ? 'Personalized ranking active based on taste quiz (Thompson Sampling).'
          : 'Активна персональная сортировка по результатам квиза вкусов (Thompson Sampling).'}
      </span>
      <button
        type="button"
        onclick={resetPersonalizedRanking}
        class="rounded-lg border border-indigo-500/50 bg-indigo-900/60 hover:bg-indigo-800 px-3 py-1 text-[11px] font-semibold text-white transition cursor-pointer"
      >
        {lang === 'en' ? 'Restore Honest CQI order' : 'Вернуть порядок Honest CQI'}
      </button>
    </div>
  {/if}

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
                  <div class="text-[10px] text-slate-400 truncate">{lr.studio || 'Unknown'} • {lr.age_months ? `${Math.round(lr.age_months)} мес.` : 'онгоинг'}</div>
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
          Не удалось загрузить модуль карточек. Проверьте соединение и обновите страницу.
        </div>
      {/await}
    {:else if viewMode === 'gems'}
      {#await import('./GemRadarView.svelte') then { default: GemRadarView }}
        <GemRadarView
          animeList={filteredList}
          {compareIds}
          onSelectAnime={openAnimeDetail}
          onToggleCompare={toggleCompare}
        />
      {:catch}
        <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
          Не удалось загрузить «Радар находок». Обновите страницу.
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
          Не удалось загрузить витрину «Восток vs Запад». Обновите страницу.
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
          Не удалось загрузить витрину «Проверка временем». Обновите страницу.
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
          Не удалось загрузить «Радар хайпа». Обновите страницу.
        </div>
      {/await}
    {:else if viewMode === 'topology'}
      {#await import('./TopologicalMap.svelte') then { default: TopologicalMap }}
        <TopologicalMap
          animeList={presetRankedList}
          onSelectAnime={openAnimeDetail}
        />
      {:catch}
        <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
          Не удалось загрузить топологическую карту. Обновите страницу.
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
          Не удалось загрузить симулятор What-If. Обновите страницу.
        </div>
      {/await}
    {:else if viewMode === 'analytics'}
      {#await import('./StudioDecadeAnalytics.svelte') then { default: StudioDecadeAnalytics }}
        <StudioDecadeAnalytics
          animeList={presetRankedList}
          onSelectAnime={openAnimeDetail}
        />
      {:catch}
        <div class="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-center text-xs text-rose-200">
          Не удалось загрузить вкладку аналитики. Обновите страницу.
        </div>
      {/await}
    {/if}
 </main>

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
        onClose={() => isCompareOpen = false}
        onShareCompare={handleShareLink}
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
        onClose={() => isBookmarksOpen = false}
        onSelectAnime={(item) => inspectedAnime = item}
        onToggleBookmark={toggleBookmark}
      />
    {/await}
  {/if}

  <!-- Formula & Methodology Modal -->
  {#if isFormulaOpen}
    {#await import('./FormulaModal.svelte') then { default: FormulaModal }}
      <FormulaModal
        isOpen={true}
        {lang}
        onClose={() => isFormulaOpen = false}
      />
    {/await}
  {/if}

  <!-- Franchise DAG Viewer Modal -->
  {#if isDagOpen}
    {#await import('./FranchiseDagViewer.svelte') then { default: FranchiseDagViewer }}
      <FranchiseDagViewer
        animeList={filteredList}
        selectedAnime={inspectedAnime}
        onClose={() => isDagOpen = false}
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
        onClose={() => isRadarOpen = false}
      />
    {/await}
  {/if}

  <!-- Taste Discovery Bandit Quiz Modal -->
  {#if isQuizOpen}
    {#await import('./TasteBanditQuiz.svelte') then { default: TasteBanditQuiz }}
      <TasteBanditQuiz
        animeList={animeList}
        onClose={() => isQuizOpen = false}
        onApplyRanking={(reordered) => {
          animeList = reordered;
          isPersonalized = true;
        }}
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
        onClose={() => isBingeOpen = false}
        onSelectAnime={(item) => inspectedAnime = item}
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
        onUpdateWatchlist={handleUpdateWatchlist}
        onSelectAnime={openAnimeDetail}
        onClose={() => isWatchlistOpen = false}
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
        onSelectAnime={openAnimeDetail}
        onClose={() => inspectedAnime = null}
      />
    {/await}
  {/if}

 <!-- Footer -->
 <footer class="mt-16 border-t border-slate-800/80 bg-slate-950 py-8 text-center text-xs text-slate-500">
 <div class="max-w-7xl mx-auto px-4 space-y-2">
 <p class="font-medium text-slate-400">
        {lang === 'en' ? 'AnimeTop • Honest CQI • Stack: Astro + Svelte 5 + Tailwind CSS • Python & Pytest' : 'AnimeTop • Honest CQI • Стек: Astro + Svelte 5 + Tailwind CSS • Python & Pytest'}
 </p>
 <p class="text-[11px] text-slate-400">
        {lang === 'en' ? 'Built for objective seasonal anime auditing. All poster and title rights belong to their respective owners.' : 'Разработано для объективного аудита аниме-сезонов. Все права на постеры и названия принадлежат их правообладателям.'}
 </p>
 </div>
 </footer>
</div>
