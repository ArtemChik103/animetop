<script>
  import { onMount, untrack } from 'svelte';
  import { filterMoodPool } from '../utils/moodFilter.js';
  import { loadCustomWeights, clearCustomWeights, hasCustomWeights } from '../utils/customPreset.js';
  import { filterAndSortGlobalCatalog } from '../utils/globalCatalogFilter.js';
  import { downloadChecklistCardPng } from '../utils/exportCard.js';
  import { loadLang, tr } from '../utils/i18n.js';
  import { hydrateCatalogLite, mergeCatalogText } from '../utils/catalogLite.js';
  import {
    ERA_BUCKETS,
    TROPE_LABELS,
    TROPE_LABELS_EN,
    buildCatalogBackupPayload,
    restoreCatalogBackup,
  } from '../utils/catalogHelpers.js';
  import { copyTextSafe, downloadJsonFile, computeEraProgress } from '../utils/clientActionHelpers.js';
  import AnimeDnaPanel from './AnimeDnaPanel.svelte';
  import GemRouletteWidget from './GemRouletteWidget.svelte';
  import GlobalCatalogGrid from './GlobalCatalogGrid.svelte';
  import GlobalCatalogFilterBar from './GlobalCatalogFilterBar.svelte';
  import GlobalCatalogRadar from './GlobalCatalogRadar.svelte';
  import GlobalCatalogWizard from './GlobalCatalogWizard.svelte';

  let { items = [], totalCount = 0, winterRadar = [], initialLang = 'ru', initialTropes = [] } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let allItems = $state(untrack(() => items));
  let lang = $state(untrack(() => (initialLang === 'en' ? 'en' : 'ru')));
  let showRadar = $state(false);
  let pickToast = $state('');
  let watchedSet = $state(new Set());
  let wlEntries = $state(/** @type {Record<string, any>} */ ({}));
  let fullCatalogPromise = null;
  let watchedOnlyUnseen = $state(false);
  let hideMvShorts = $state(false);
  let customWeights = $state(/** @type {{ wRev: number, wCur: number, wSeq: number } | null} */ (null));

  function ensureFullCatalog() {
    if (fullCatalogPromise || allItems.length >= (totalCount || 500)) return;
    fullCatalogPromise = Promise.all([
      fetch(`${basePrefix}/data/catalog_lite.json`).then((r) => (r.ok ? r.json() : null)),
      fetch(`${basePrefix}/data/catalog_text.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null),
    ])
      .then(([data, tm]) => {
        if (Array.isArray(data) && data.length > allItems.length) {
          const hydrated = hydrateCatalogLite(data);
          if (tm) mergeCatalogText(hydrated, tm);
          allItems = hydrated;
        }
      })
      .catch(() => { fullCatalogPromise = null; });
  }

  onMount(() => {
    const qLang = new URLSearchParams(window.location.search).get('lang');
    if (initialLang === 'en' || qLang === 'en') {
      lang = 'en';
    } else if (qLang === 'ru') {
      lang = 'ru';
    } else {
      lang = 'ru';
    }
    const onLang = (e) => { if (e?.detail === 'en' || e?.detail === 'ru') lang = e.detail; };
    window.addEventListener('animetop-lang-change', onLang);
    customWeights = loadCustomWeights();

    // Load localStorage checklist once
    try {
      const wl = JSON.parse(localStorage.getItem('animetop_watchlist') || '{}');
      const entries = wl?.entries || {};
      wlEntries = entries;
      const next = new Set();
      for (const [k, v] of Object.entries(entries)) {
        if (v && v.status !== 'Plan to Watch') next.add(String(k));
      }
      watchedSet = next;
    } catch {
      // ignore storage parse error
    }

    // Read URL query params (?genre=, ?studio=, ?decade=2010-2014, ?conf=high|no_low, ?q=)
    try {
      const qs = new URLSearchParams(window.location.search || '');
      const qg = qs.get('genre');
      if (qg) selectedGenre = qg;
      const qst = qs.get('studio');
      if (qst) selectedStudio = qst;
      const qval = qs.get('q');
      if (qval) query = qval;
      const qc = qs.get('conf');
      if (qc === 'high' || qc === 'no_low') confFilter = qc;
      const qbl = qs.get('backlog');
      if (qbl && /^\d+$/.test(qbl)) {
        try {
          const wl = JSON.parse(localStorage.getItem('animetop_watchlist') || '{"entries":{}}');
          if (!wl.entries) wl.entries = {};
          if (!wl.entries[qbl]) {
            wl.entries[qbl] = { status: 'Plan to Watch', score: 0 };
            wl.updatedAt = new Date().toISOString();
            localStorage.setItem('animetop_watchlist', JSON.stringify(wl));
          }
          pickToast = lang === 'en' ? `Added #${qbl} to Backlog!` : `#${qbl} добавлен в бэклог!`;
          setTimeout(() => { pickToast = ''; }, 3200);
        } catch {
          // ignore storage error
        }
      }
      const qd = qs.get('decade');
      if (qd) {
        const dm = qd.match(/^(\d{4})[-–](\d{4})$/);
        if (dm) {
          yearMin = Number(dm[1]);
          yearMax = Number(dm[2]);
        }
      }
    } catch {
      // ignore query parse errors
    }

    // Read #pick=... shareable selection if present
    try {
      const m = (window.location.hash || '').match(/pick=([0-9,]+)/);
      if (m) {
        const ids = m[1].split(',').filter(Boolean);
        if (ids.length > 0) sharedPickIds = new Set(ids);
      }
    } catch {
      // ignore
    }

    // Progressive hydration: load full catalog_lite + catalog_text ONCE on URL filter or first user intent
    const hasUrlFilter =
      selectedGenre !== 'all' ||
      selectedStudio !== 'all' ||
      Boolean(query) ||
      confFilter !== 'all' ||
      yearMin !== 1970 ||
      yearMax !== 2026 ||
      Boolean(sharedPickIds) ||
      hasCustomWeights(customWeights);
    const onIntent = () => ensureFullCatalog();
    if (hasUrlFilter) {
      ensureFullCatalog();
    } else if (allItems.length < (totalCount || 500)) {
      window.addEventListener('pointerdown', onIntent, { once: true, passive: true });
      window.addEventListener('keydown', onIntent, { once: true, passive: true });
      window.addEventListener('focusin', onIntent, { once: true, passive: true });
      window.addEventListener('scroll', onIntent, { once: true, passive: true });
    }
    return () => {
      window.removeEventListener('animetop-lang-change', onLang);
      window.removeEventListener('pointerdown', onIntent);
      window.removeEventListener('keydown', onIntent);
      window.removeEventListener('focusin', onIntent);
      window.removeEventListener('scroll', onIntent);
    };
  });

  let sharedPickIds = $state(/** @type {Set<string> | null} */ (null));

  /** @param {string} mid */
  function toggleWatched(mid, e) {
    e?.preventDefault?.();
    e?.stopPropagation?.();
    const next = new Set(watchedSet);
    if (next.has(mid)) next.delete(mid);
    else next.add(mid);
    watchedSet = next;
    try {
      const wl = JSON.parse(localStorage.getItem('animetop_watchlist') || '{"entries":{}}');
      if (!wl.entries) wl.entries = {};
      if (next.has(mid)) wl.entries[mid] = { status: 'Completed', score: wl.entries[mid]?.score || 0 };
      else delete wl.entries[mid];
      wl.updatedAt = new Date().toISOString();
      localStorage.setItem('animetop_watchlist', JSON.stringify(wl));
    } catch {
      // ignore storage errors
    }
  }

  function shareCurrentTop10() {
    const ids = filtered.slice(0, 10).map((it) => String(it.mal_id || it.id)).join(',');
    if (!ids) return;
    copyTextSafe(`${window.location.origin}${window.location.pathname}#pick=${ids}`);
    pickToast = lang === 'en' ? 'Top-10 link copied!' : 'Ссылка на подборку топ-10 скопирована!';
    setTimeout(() => { pickToast = ''; }, 2400);
  }

  let archiveProgress = $derived.by(() => {
    const total = totalCount || allItems.length || 1;
    let seen = 0;
    for (const it of allItems) {
      if (watchedSet.has(String(it.mal_id || it.id))) seen++;
    }
    return { seen, total, pct: Math.round((seen / total) * 100) };
  });

  let showEraBars = $state(false);
  let eraProgress = $derived.by(() => computeEraProgress(allItems, ERA_BUCKETS, watchedSet));

  function exportCatalogBackup() {
    try {
      downloadJsonFile(buildCatalogBackupPayload(lang), `animetop_backup_${new Date().toISOString().slice(0, 10)}.json`);
      pickToast = lang === 'en' ? 'Backup JSON saved!' : 'Бэкап JSON сохранён!';
      setTimeout(() => { pickToast = ''; }, 2400);
    } catch {
      pickToast = lang === 'en' ? 'Export failed' : 'Ошибка экспорта';
      setTimeout(() => { pickToast = ''; }, 2400);
    }
  }

  function importCatalogBackup(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const res = restoreCatalogBackup(String(reader.result || '{}'));
      if (!res.ok) {
        pickToast = res.reason === 'invalid'
          ? (lang === 'en' ? 'Invalid backup file' : 'Неверный файл бэкапа')
          : (lang === 'en' ? 'Parse error' : 'Ошибка чтения JSON');
        setTimeout(() => { pickToast = ''; }, 2400);
        return;
      }
      watchedSet = res.watchedSet;
      pickToast = lang === 'en' ? `Restored ${res.watchedSet.size} watched!` : `Восстановлено: ${res.watchedSet.size}`;
      setTimeout(() => { pickToast = ''; }, 2400);
    };
    reader.readAsText(file, 'utf-8');
  }

  let query = $state('');
  let preset = $state('curator');
  let selectedGenre = $state('all');
  let selectedStudio = $state('all');
  let selectedOrigin = $state('all');
  let confFilter = $state('all'); // 'all' | 'high' | 'no_low'
  let yearMin = $state(1970);
  let yearMax = $state(2026);
  let gemsOnly = $state(false);
  let standaloneOnly = $state(false);
  let includeRevAdj = $state(true);
  let v2ShadowMode = $state(false);
  let selectedTags = $state(/** @type {string[]} */ ([]));
  let sortBy = $state('cqi'); // 'cqi' | 'mal' | 'delta' | 'year' | 'rev'
  let visibleLimit = $state(60);
  let showWizard = $state(false);
  let wizFormat = $state('any'); // 'any' | 'movie' | 'short' | 'series'
  let wizEra = $state('any'); // 'any' | 'classic' | '2010s' | '2020s'
  let wizVibe = $state('any');
  let wizMinCqi = $state(false);
  let wizHideWatched = $state(true);
  let wizStandalone = $state(false);
  let luckyPick = $state(/** @type {any} */ (null));

  let wizardPool = $derived.by(() => {
    if (!showWizard) return [];
    const base = filterMoodPool(allItems, {
      format: wizFormat,
      era: wizEra,
      vibe: wizVibe,
      minCqi: wizMinCqi,
      hideWatched: wizHideWatched,
      hideMvShorts,
      watchedSet,
    });
    return wizStandalone ? base.filter((it) => !it.is_sequel) : base;
  });

  let wizardPicks = $derived.by(() => {
    if (!showWizard) return [];
    return [...wizardPool]
      .sort((a, b) => Number(b.cqi_rank ?? b.cqi ?? 0) - Number(a.cqi_rank ?? a.cqi ?? 0))
      .slice(0, 5);
  });

  function feelLucky() {
    if (!showWizard) showWizard = true;
    const pool = wizardPool.length > 0 ? wizardPool : allItems.filter((it) => !watchedSet.has(String(it.mal_id || it.id)));
    if (pool.length === 0) return;
    luckyPick = pool[Math.floor(Math.random() * pool.length)];
  }

  let genres = $derived.by(() => {
    const s = new Set();
    for (const it of allItems) {
      for (const g of it.genres || []) s.add(g);
    }
    return Array.from(s).sort();
  });

  let availableTropes = $derived.by(() => {
    if (allItems.length < (totalCount || 500) && Array.isArray(initialTropes) && initialTropes.length > 0) {
      return initialTropes;
    }
    /** @type {Map<string, number>} */
    const cnt = new Map();
    for (const it of allItems) {
      for (const t of it.tropes || []) {
        cnt.set(t, (cnt.get(t) || 0) + 1);
      }
    }
    return Array.from(cnt.entries())
      .filter(([, n]) => n >= 3)
      .sort((a, b) => b[1] - a[1]);
  });

  /** @param {string} tag */
  function toggleTag(tag) {
    if (selectedTags.includes(tag)) {
      selectedTags = selectedTags.filter((t) => t !== tag);
    } else {
      selectedTags = [...selectedTags, tag];
    }
    visibleLimit = 60;
  }

  function resetAll() {
    query = '';
    selectedGenre = 'all';
    selectedStudio = 'all';
    selectedOrigin = 'all';
    confFilter = 'all';
    yearMin = 1970;
    yearMax = 2026;
    gemsOnly = false;
    standaloneOnly = false;
    includeRevAdj = true;
    v2ShadowMode = false;
    hideMvShorts = false;
    selectedTags = [];
    sortBy = 'cqi';
    visibleLimit = 60;
    watchedOnlyUnseen = false;
    sharedPickIds = null;
  }

  function resetCustomPreset() {
    clearCustomWeights();
    customWeights = null;
  }

  let filtered = $derived.by(() =>
    filterAndSortGlobalCatalog(allItems, {
      query,
      preset,
      selectedGenre,
      selectedStudio,
      selectedOrigin,
      confFilter,
      yearMin,
      yearMax,
      gemsOnly,
      standaloneOnly,
      hideMvShorts,
      selectedTags,
      sortBy,
      watchedOnlyUnseen,
      watchedSet,
      sharedPickIds,
      customWeights,
      includeRevAdj,
      v2ShadowMode,
    })
  );
</script>

<div class="space-y-5">
  <GlobalCatalogRadar
    {winterRadar}
    bind:showRadar
    {archiveProgress}
    {eraProgress}
    bind:showEraBars
    bind:sharedPickIds
    bind:watchedOnlyUnseen
    {lang}
    {basePrefix}
    {pickToast}
    onExportBackup={exportCatalogBackup}
    onImportBackup={importCatalogBackup}
    onChecklistPng={() => { downloadChecklistCardPng(allItems, watchedSet, lang); pickToast = lang === 'en' ? 'Checklist PNG saved!' : 'Чеклист PNG сохранён!'; setTimeout(() => { pickToast = ''; }, 2400); }}
    onShareTop10={shareCurrentTop10}
  />

  <!-- Secondary Discovery Tools (collapsed so the catalog stays front and center) -->
  <details class="rounded-2xl border border-slate-800 bg-slate-900/70 px-4 py-3">
    <summary class="cursor-pointer text-xs font-semibold text-slate-300 hover:text-white select-none">
      {lang === 'en' ? 'Taste profile (Anime DNA) & Hidden Gem Roulette' : 'Мой вкус (Anime DNA) и рулетка находок'}
    </summary>
    <div class="mt-4 space-y-4">
      <div class="flex justify-end">
        <a href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/dna/`} class="text-[11px] text-indigo-300 hover:underline font-medium">
          {lang === 'en' ? 'Open standalone page →' : 'Открыть отдельно →'}
        </a>
      </div>
      <AnimeDnaPanel
        pool={allItems}
        entries={wlEntries}
        {lang}
        onProfileRestored={(parsed) => {
          const entries = parsed?.watchlist?.entries || {};
          wlEntries = entries;
          const next = new Set();
          for (const [k, v] of Object.entries(entries)) {
            if (v && v.status !== 'Plan to Watch') next.add(String(k));
          }
          watchedSet = next;
          customWeights = loadCustomWeights();
        }}
      />
      <GemRouletteWidget items={allItems} {watchedSet} {lang} {basePrefix} />
    </div>
  </details>

  <GlobalCatalogWizard
    {lang}
    {basePrefix}
    bind:showWizard
    bind:wizFormat
    bind:wizEra
    bind:wizVibe
    bind:wizMinCqi
    bind:wizHideWatched
    bind:wizStandalone
    {availableTropes}
    tropeLabels={TROPE_LABELS}
    tropeLabelsEn={TROPE_LABELS_EN}
    {wizardPool}
    {wizardPicks}
    {luckyPick}
    onFeelLucky={feelLucky}
  />

  <!-- Filters panel (extracted v1.82.0) -->
  <GlobalCatalogFilterBar
    {lang}
    bind:query
    bind:preset
    bind:selectedGenre
    bind:selectedStudio
    bind:selectedOrigin
    bind:confFilter
    bind:yearMin
    bind:yearMax
    bind:gemsOnly
    bind:standaloneOnly
    bind:hideMvShorts
    bind:includeRevAdj
    bind:v2ShadowMode
    bind:sortBy
    {genres}
    {availableTropes}
    {selectedTags}
    tropeLabels={TROPE_LABELS}
    tropeLabelsEn={TROPE_LABELS_EN}
    {customWeights}
    totalFound={allItems.length >= (totalCount || 0) ? filtered.length : (totalCount || filtered.length)}
    totalAll={totalCount || allItems.length}
    onToggleTag={toggleTag}
    onResetCustomPreset={resetCustomPreset}
    onResetAll={resetAll}
  />

  <!-- Results Grid -->
  <GlobalCatalogGrid
    items={filtered}
    {visibleLimit}
    totalFiltered={filtered.length}
    {watchedSet}
    {lang}
    {basePrefix}
    onToggleWatched={toggleWatched}
    onLoadMore={() => (visibleLimit += 60)}
  />
</div>
