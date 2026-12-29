<script>
  import { onMount, untrack } from 'svelte';
  import { filterMoodPool } from '../utils/moodFilter.js';
  import { loadCustomWeights, clearCustomWeights, hasCustomWeights } from '../utils/customPreset.js';
  import { filterAndSortGlobalCatalog } from '../utils/globalCatalogFilter.js';
  import { downloadChecklistCardPng } from '../utils/exportCard.js';
  import { loadLang, tr } from '../utils/i18n.js';
  import { hydrateCatalogLite, mergeCatalogText } from '../utils/catalogLite.js';
  import AnimeDnaPanel from './AnimeDnaPanel.svelte';
  import GemRouletteWidget from './GemRouletteWidget.svelte';
  import GlobalCatalogGrid from './GlobalCatalogGrid.svelte';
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
    const url = `${window.location.origin}${window.location.pathname}#pick=${ids}`;
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(url).catch(() => {});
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

  const ERA_BUCKETS = [
    { id: 'all-time', ru: 'Топ-250', en: 'Top-250' },
    { id: 'era-classic', ru: 'Классика', en: 'Classic' },
    { id: 'era-2000s', ru: '2000-е', en: '2000s' },
    { id: 'era-2010s', ru: '2010-е', en: '2010s' },
    { id: '2026-year', ru: '2026', en: '2026' },
    { id: 'movies-top', ru: 'Фильмы', en: 'Movies' },
    { id: 'niche-gems', ru: 'Ниша', en: 'Niche' },
    { id: 'donghua-top', ru: 'Дунхуа', en: 'Donghua' },
  ];

  let showEraBars = $state(false);
  let eraProgress = $derived.by(() => {
    return ERA_BUCKETS.map((b) => {
      let total = 0;
      let seen = 0;
      for (const it of allItems) {
        const cols = Array.isArray(it.collections) ? it.collections : [];
        if (cols.includes(b.id)) {
          total++;
          if (watchedSet.has(String(it.mal_id || it.id))) seen++;
        }
      }
      return { ...b, total, seen, pct: total > 0 ? Math.round((seen / total) * 100) : 0 };
    }).filter((b) => b.total > 0);
  });

  function exportCatalogBackup() {
    try {
      const payload = {
        app: 'animetop',
        schema: 1,
        exportedAt: new Date().toISOString(),
        watchlist: JSON.parse(localStorage.getItem('animetop_watchlist') || '{"entries":{}}'),
        bookmarks: JSON.parse(localStorage.getItem('animetop_bookmarks') || '[]'),
        lang: localStorage.getItem('animetop_lang') || lang,
        versusBestStreak: Number(localStorage.getItem('animetop_versus_best_streak') || '0'),
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `animetop_backup_${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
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
      try {
        const data = JSON.parse(String(reader.result || '{}'));
        if (data?.app !== 'animetop' && !data?.watchlist) {
          pickToast = lang === 'en' ? 'Invalid backup file' : 'Неверный файл бэкапа';
          setTimeout(() => { pickToast = ''; }, 2400);
          return;
        }
        const entries = data.watchlist?.entries || {};
        localStorage.setItem('animetop_watchlist', JSON.stringify({ entries, updatedAt: data.watchlist?.updatedAt || new Date().toISOString() }));
        if (Array.isArray(data.bookmarks)) localStorage.setItem('animetop_bookmarks', JSON.stringify(data.bookmarks));
        if (data.lang === 'en' || data.lang === 'ru') localStorage.setItem('animetop_lang', data.lang);
        if (Number.isFinite(Number(data.versusBestStreak)) && Number(data.versusBestStreak) > 0) {
          localStorage.setItem('animetop_versus_best_streak', String(Math.floor(Number(data.versusBestStreak))));
        }
        const next = new Set();
        for (const [k, v] of Object.entries(entries)) {
          if (v && v.status !== 'Plan to Watch') next.add(String(k));
        }
        watchedSet = next;
        pickToast = lang === 'en' ? `Restored ${next.size} watched!` : `Восстановлено: ${next.size}`;
        setTimeout(() => { pickToast = ''; }, 2400);
      } catch {
        pickToast = lang === 'en' ? 'Parse error' : 'Ошибка чтения JSON';
        setTimeout(() => { pickToast = ''; }, 2400);
      }
    };
    reader.readAsText(file, 'utf-8');
  }

  const TROPE_LABELS = {
    time_loop: 'Таймлуп',
    political_drama: 'Политика и интриги',
    coming_of_age: 'Взросление',
    iyashikei_comfort: 'Уют / ияшикей',
    philosophical: 'Философия',
    found_family: 'Обретённая семья',
    historical_epic: 'Исторический эпос',
    anti_hero: 'Антигерой',
    mystery_detective: 'Детектив',
    grounded_sports: 'Реалистичный спорт',
    workplace_adult: 'Взрослые герои / работа',
    surreal_comedy: 'Сюрреализм / мета-юмор',
    war_military: 'Военная драма',
    cultivation_donghua: 'Культивация',
    isekai_cheat: 'Исекай',
    harem_fanservice: 'Гарем / этти',
    magic_school: 'Магическая академия',
    edgy_grimdark: 'Гримдарк',
    dense_protagonist: 'Наивный ГГ',
  };
  const TROPE_LABELS_EN = {
    time_loop: 'Time Loop',
    political_drama: 'Politics & Intrigue',
    coming_of_age: 'Coming of Age',
    iyashikei_comfort: 'Iyashikei / Comfort',
    philosophical: 'Philosophical',
    found_family: 'Found Family',
    historical_epic: 'Historical Epic',
    anti_hero: 'Anti-Hero',
    mystery_detective: 'Mystery / Detective',
    grounded_sports: 'Grounded Sports',
    workplace_adult: 'Adult Cast / Workplace',
    surreal_comedy: 'Surreal / Meta Comedy',
    war_military: 'War / Military',
    cultivation_donghua: 'Cultivation',
    isekai_cheat: 'Isekai',
    harem_fanservice: 'Harem / Fanservice',
    magic_school: 'Magic School',
    edgy_grimdark: 'Grimdark',
    dense_protagonist: 'Dense Protagonist',
  };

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
        <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/dna/`} class="text-[11px] text-indigo-300 hover:underline font-medium">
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

  <!-- Filters panel -->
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

      <select
        aria-label={lang === 'en' ? 'Origin' : 'Страна'}
        bind:value={selectedOrigin}
        class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200"
      >
        <option value="all">JP + CN</option>
        <option value="anime">{lang === 'en' ? 'Anime only (JP)' : 'Только аниме (JP)'}</option>
        <option value="donghua">{lang === 'en' ? 'Donghua only (CN)' : 'Только дунхуа (CN)'}</option>
      </select>

      <select
        aria-label={lang === 'en' ? 'Data confidence' : 'Уверенность данных'}
        bind:value={confFilter}
        class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200"
      >
        <option value="all">{lang === 'en' ? 'Confidence: All' : 'Уверенность: все'}</option>
        <option value="no_low">{lang === 'en' ? 'Hide low confidence' : 'Скрыть low conf.'}</option>
        <option value="high">{lang === 'en' ? 'High confidence only' : 'Только high conf.'}</option>
      </select>

      {#if selectedStudio !== 'all'}
        <button
          type="button"
          onclick={() => (selectedStudio = 'all')}
          class="rounded-lg border border-amber-500/50 bg-amber-950/50 px-2.5 py-1 text-xs font-semibold text-amber-200 cursor-pointer"
        >
          {selectedStudio} ×
        </button>
      {/if}

      <button
        type="button"
        aria-pressed={gemsOnly}
        onclick={() => (gemsOnly = !gemsOnly)}
        class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {gemsOnly ? 'border-emerald-500 bg-emerald-600/25 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
      >
        {lang === 'en' ? 'GEM only' : 'Только GEM'}
      </button>

      <button
        type="button"
        aria-pressed={standaloneOnly}
        onclick={() => (standaloneOnly = !standaloneOnly)}
        class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {standaloneOnly ? 'border-purple-500 bg-purple-600/25 text-purple-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
      >
        {lang === 'en' ? 'Standalone' : 'Без приквелов'}
      </button>

      <button
        type="button"
        aria-pressed={hideMvShorts}
        onclick={() => (hideMvShorts = !hideMvShorts)}
        class="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer {hideMvShorts ? 'border-cyan-500 bg-cyan-600/25 text-cyan-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
      >
        {tr(lang, 'hideMvShorts')}
      </button>

      {#if hasCustomWeights(customWeights)}
        <button
          type="button"
          onclick={resetCustomPreset}
          class="rounded-lg border border-amber-500/60 bg-amber-950/50 hover:bg-amber-900/60 px-2.5 py-1 text-xs font-semibold text-amber-200 cursor-pointer"
          title={lang === 'en' ? 'Clear saved custom What-If preset weights' : 'Сбросить сохранённые веса «Мой пресет»'}
        >
          {lang === 'en' ? `My Preset (R×${customWeights.wRev.toFixed(1)} C×${customWeights.wCur.toFixed(1)} S×${customWeights.wSeq.toFixed(1)}) ×` : `Мой пресет (R×${customWeights.wRev.toFixed(1)} C×${customWeights.wCur.toFixed(1)} S×${customWeights.wSeq.toFixed(1)}) ×`}
        </button>
      {/if}

      <button
        type="button"
        onclick={resetAll}
        class="rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-xs text-slate-300 cursor-pointer ml-auto"
      >
        {lang === 'en' ? 'Reset' : 'Сбросить'}
      </button>
    </div>

    <!-- Multi-tag vibes & tropes -->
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
              onclick={() => toggleTag(tKey)}
              class="rounded-full border px-2.5 py-0.5 text-[11px] font-medium cursor-pointer transition {active ? 'border-indigo-400 bg-indigo-600/40 text-white' : 'border-slate-700/80 bg-slate-950/80 text-slate-300 hover:border-slate-500'}"
            >
              {(lang === 'en' ? TROPE_LABELS_EN[tKey] : TROPE_LABELS[tKey]) || tKey} <span class="text-slate-400 font-mono text-[10px]">{count}</span>
            </button>
          {/each}
        </div>
      </div>
    {/if}

    <div class="text-[11px] font-mono text-slate-400">
      {lang === 'en' ? 'Found:' : 'Найдено:'} <strong class="text-indigo-300">{allItems.length >= (totalCount || 0) ? filtered.length : (totalCount || filtered.length)}</strong> {lang === 'en' ? `of ${totalCount || allItems.length} unique titles` : `из ${totalCount || allItems.length} уникальных тайтлов`}
    </div>
  </div>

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
