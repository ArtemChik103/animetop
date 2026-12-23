<script>
  import { onMount, untrack } from 'svelte';
  import { handleImageError, resolvePosterUrl } from '../utils/imageFallback.js';
  import { formatReleaseType } from '../utils/formatters.js';
  import { filterMoodPool, isMvOrPromoShort } from '../utils/moodFilter.js';
  import { loadCustomWeights, clearCustomWeights, hasCustomWeights, computeCustomPresetScore } from '../utils/customPreset.js';
  import { downloadChecklistCardPng } from '../utils/exportCard.js';
  import { loadLang, tr } from '../utils/i18n.js';

  let { items = [], totalCount = 0, winterRadar = [], initialLang = 'ru', initialTropes = [] } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let allItems = $state(untrack(() => items));
  let lang = $state(untrack(() => (initialLang === 'en' ? 'en' : 'ru')));
  let showRadar = $state(false);
  let pickToast = $state('');
  let watchedSet = $state(new Set());
  let watchedOnlyUnseen = $state(false);
  let hideMvShorts = $state(false);
  let customWeights = $state(/** @type {{ wRev: number, wCur: number, wSeq: number } | null} */ (null));

  onMount(() => {
    if (initialLang !== 'en') {
      lang = loadLang();
    } else {
      lang = 'en';
    }
    const onLang = (e) => { if (e?.detail === 'en' || e?.detail === 'ru') lang = e.detail; };
    window.addEventListener('animetop-lang-change', onLang);
    customWeights = loadCustomWeights();

    // Load localStorage checklist
    try {
      const wl = JSON.parse(localStorage.getItem('animetop_watchlist') || '{}');
      const entries = wl?.entries || {};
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

    // Async hydrate lean catalog_lite.json (fallback catalog_index.json) so SSR HTML stays tiny
    if (allItems.length < (totalCount || 500)) {
      fetch(`${basePrefix}/data/catalog_lite.json`)
        .then((r) => (r.ok ? r : fetch(`${basePrefix}/data/catalog_index.json`)))
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (Array.isArray(data) && data.length > allItems.length) {
            allItems = data;
          }
        })
        .catch(() => {});
    }
    return () => window.removeEventListener('animetop-lang-change', onLang);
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
    const total = allItems.length || totalCount || 1;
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

  let filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    const applyCw = hasCustomWeights(customWeights);
    const out = [];
    for (const it of allItems) {
      const mid = String(it.mal_id || it.id);
      if (sharedPickIds && !sharedPickIds.has(mid)) continue;
      if (watchedOnlyUnseen && watchedSet.has(mid)) continue;
      if (hideMvShorts && isMvOrPromoShort(it)) continue;
      const yr = Number(it.year || 0);
      if (yr > 0 && (yr < yearMin || yr > yearMax)) continue;
      if (selectedGenre !== 'all' && !(it.genres || []).includes(selectedGenre)) continue;
      if (selectedStudio !== 'all' && String(it.studio || '') !== selectedStudio) continue;
      if (confFilter === 'high' && String(it.confidence_tier || '') !== 'high') continue;
      if (confFilter === 'no_low' && String(it.confidence_tier || '') === 'low') continue;
      if (selectedOrigin === 'anime' && (it.is_donghua || it.country === 'CN')) continue;
      if (selectedOrigin === 'donghua' && !(it.is_donghua || it.country === 'CN')) continue;
      if (gemsOnly && !it.is_hidden_gem) continue;
      if (standaloneOnly && it.is_sequel) continue;
      if (selectedTags.length > 0) {
        const itSet = new Set([...(it.tropes || []), ...(it.tags_top || [])]);
        if (!selectedTags.every((t) => itSet.has(t))) continue;
      }
      if (q) {
        const blob = `${it.en || ''} ${it.ru || ''} ${it.jp || ''} ${it.studio || ''} ${(it.genres || []).join(' ')} ${(it.tags_top || []).join(' ')}`.toLowerCase();
        if (!blob.includes(q)) continue;
      }
      const ps = preset !== 'curator' ? it.preset_scores?.[preset] : null;
      let _cqiRank = Number(ps?.cqi_rank ?? it.cqi_rank ?? it.cqi ?? 0);
      let _delta = Number(ps?.delta ?? it.delta ?? 0);
      if (applyCw && customWeights) {
        const sc = computeCustomPresetScore(ps ? { ...it, ...ps } : it, customWeights, preset);
        _cqiRank = sc.cqi_rank;
        _delta = sc.delta;
      }
      out.push({
        ...it,
        _cqiRank,
        _delta,
      });
    }

    out.sort((a, b) => {
      if (sortBy === 'mal') return Number(b.mal_score ?? 0) - Number(a.mal_score ?? 0);
      if (sortBy === 'delta') return b._delta - a._delta;
      if (sortBy === 'year') return Number(b.year ?? 0) - Number(a.year ?? 0);
      if (sortBy === 'rev') return Number(b.rev_adj ?? -9) - Number(a.rev_adj ?? -9);
      if (sortBy === 'genre_z') return Number(b.genre_z ?? -9) - Number(a.genre_z ?? -9);
      return b._cqiRank - a._cqiRank;
    });
    return out;
  });
</script>

<div class="space-y-5">
  <!-- Progress & Share Bar (#12) -->
  <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-xs">
    <div class="flex items-center gap-3 min-w-0 flex-1">
      <span class="font-semibold text-slate-300 shrink-0">{tr(lang, 'checklistProgress')}:</span>
      <div class="flex-1 max-w-xs h-2 rounded-full bg-slate-800 overflow-hidden">
        <div class="h-full bg-gradient-to-r from-indigo-500 to-emerald-400" style={`width:${archiveProgress.pct}%`}></div>
      </div>
      <span class="font-mono text-emerald-300 shrink-0">{archiveProgress.seen}/{archiveProgress.total} ({archiveProgress.pct}%)</span>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      {#if sharedPickIds}
        <button type="button" onclick={() => (sharedPickIds = null)} class="rounded-lg border border-amber-500/50 bg-amber-950/60 px-2.5 py-1 text-[11px] text-amber-200 cursor-pointer">
          {lang === 'en' ? 'Clear shared pick' : 'Сбросить подборку друга'} ({sharedPickIds.size})
        </button>
      {/if}
      <button type="button" onclick={() => (watchedOnlyUnseen = !watchedOnlyUnseen)} class="rounded-lg border px-2.5 py-1 text-[11px] cursor-pointer {watchedOnlyUnseen ? 'border-emerald-500 bg-emerald-600/25 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">
        {lang === 'en' ? 'Unwatched only' : 'Только непросмотренные'}
      </button>
      <button type="button" onclick={() => (showEraBars = !showEraBars)} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 cursor-pointer">
        {showEraBars ? (lang === 'en' ? 'Hide eras' : 'Скрыть эпохи') : (lang === 'en' ? 'By era' : 'По эпохам')}
      </button>
      <button type="button" onclick={exportCatalogBackup} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 cursor-pointer">
        {tr(lang, 'backupExport')}
      </button>
      <label class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 cursor-pointer">
        {tr(lang, 'backupImport')}
        <input type="file" accept=".json,application/json" onchange={importCatalogBackup} class="sr-only" />
      </label>
      <button type="button" onclick={() => { downloadChecklistCardPng(allItems, watchedSet, lang); pickToast = lang === 'en' ? 'Checklist PNG saved!' : 'Чеклист PNG сохранён!'; setTimeout(() => { pickToast = ''; }, 2400); }} class="rounded-lg border border-emerald-500/50 bg-emerald-950/60 hover:bg-emerald-900/60 px-2.5 py-1 text-[11px] font-semibold text-emerald-200 cursor-pointer">
        {lang === 'en' ? 'Checklist PNG' : 'Чеклист PNG'}
      </button>
      <button type="button" onclick={shareCurrentTop10} class="rounded-lg border border-indigo-500/50 bg-indigo-950/60 hover:bg-indigo-900/60 px-2.5 py-1 text-[11px] font-semibold text-indigo-200 cursor-pointer">
        {pickToast || tr(lang, 'shareSelection')}
      </button>
    </div>
  </div>
  {#if showEraBars && eraProgress.length > 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/75 p-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-[11px]">
      <div class="col-span-full text-[10px] font-bold uppercase tracking-wider text-slate-400">{tr(lang, 'progressByEra')}</div>
      {#each eraProgress as ep (ep.id)}
        <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 space-y-1.5">
          <div class="flex items-center justify-between font-mono">
            <span class="text-slate-200 font-semibold truncate">{lang === 'en' ? ep.en : ep.ru}</span>
            <span class="text-emerald-300 shrink-0">{ep.seen}/{ep.total}</span>
          </div>
          <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
            <div class="h-full bg-emerald-400" style={`width:${ep.pct}%`}></div>
          </div>
        </div>
      {/each}
    </div>
  {/if}

  <!-- Winter 2027 Pre-Season Hype & Staff Radar (#6) -->
  {#if winterRadar.length > 0}
    <div class="rounded-2xl border border-cyan-500/40 bg-gradient-to-r from-cyan-950/40 via-slate-900/85 to-indigo-950/40 p-4 shadow-xl space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div class="text-sm font-black text-white">{tr(lang, 'winterRadarTitle')}</div>
          <div class="text-[11px] text-slate-400">{tr(lang, 'winterRadarDesc')}</div>
        </div>
        <button
          type="button"
          onclick={() => (showRadar = !showRadar)}
          class="rounded-xl border border-cyan-400/50 bg-cyan-600/25 hover:bg-cyan-600/40 px-3.5 py-1.5 text-xs font-bold text-cyan-100 cursor-pointer transition"
        >
          {showRadar ? tr(lang, 'hideRadar') : `${tr(lang, 'showRadar')} (${winterRadar.length})`}
        </button>
      </div>
      {#if showRadar}
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5 pt-2 border-t border-slate-800/80">
          {#each winterRadar.slice(0, 16) as wr (wr.anilist_id)}
            <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3 space-y-1.5">
              <div class="flex items-center justify-between gap-1 text-[10px] font-mono">
                <span class={wr.risk_tag === 'sequel_safe' ? 'text-emerald-300' : wr.risk_tag === 'pedigree_high' ? 'text-cyan-300' : wr.risk_tag === 'hype_unproven' ? 'text-rose-300' : 'text-slate-400'}>
                  {wr.risk_tag.replace('_', ' ')}
                </span>
                {#if wr.expectation_index != null}
                  <span class="font-bold text-amber-300">Exp {Number(wr.expectation_index).toFixed(2)}</span>
                {/if}
              </div>
              <div class="text-xs font-bold text-white line-clamp-2">{wr.en}</div>
              <div class="text-[10px] text-slate-400 truncate">{wr.studio}{wr.studio_avg_cqi ? ` (${wr.studio_avg_cqi.toFixed(2)})` : ''}</div>
              {#if wr.prequel}
                <a href={`${basePrefix}/anime/${wr.prequel.mal_id}/`} class="block text-[10px] text-indigo-300 hover:underline truncate">
                  ↳ {wr.prequel.en} (CQI {wr.prequel.cqi_rank.toFixed(2)})
                </a>
              {/if}
              {#if wr.matched_creators?.length}
                <div class="text-[9px] text-slate-400 truncate">Staff: {wr.matched_creators.map((c) => `${c.name} (${c.avg_cqi})`).join(', ')}</div>
              {/if}
            </div>
          {/each}
        </div>
      {/if}
    </div>
  {/if}

  <!-- Tonight's Pick Wizard (item #15) -->
  <div class="rounded-2xl border border-indigo-500/40 bg-gradient-to-r from-indigo-950/50 via-purple-950/30 to-slate-900/80 p-4 shadow-xl space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <div class="text-sm font-black text-white">{lang === 'en' ? "Tonight's Pick (Top-5)" : 'Подбери на вечер (Топ-5 по вкусу)'}</div>
        <div class="text-[11px] text-slate-400">{lang === 'en' ? 'Choose format, era, and vibe for 5 top Honest CQI picks.' : 'Выберите формат, эпоху и настроение — мгновенно получите 5 лучших рекомендаций по Honest CQI.'}</div>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onclick={feelLucky}
          class="rounded-xl border border-amber-400/50 bg-amber-950/50 hover:bg-amber-900/60 px-3 py-1.5 text-xs font-bold text-amber-200 cursor-pointer transition"
        >
          {lang === 'en' ? "I'm Feeling Lucky" : 'Мне повезёт'}
        </button>
        <button
          type="button"
          onclick={() => (showWizard = !showWizard)}
          class="rounded-xl border border-indigo-400/50 bg-indigo-600/30 hover:bg-indigo-600/50 px-3.5 py-1.5 text-xs font-bold text-indigo-100 cursor-pointer transition"
        >
          {showWizard ? (lang === 'en' ? 'Hide picks' : 'Скрыть подбор') : (lang === 'en' ? 'Pick Top-5' : 'Подобрать топ-5')}
        </button>
      </div>
    </div>
    {#if showWizard}
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-2 border-t border-slate-800/80">
        <select bind:value={wizFormat} aria-label={lang === 'en' ? 'Format' : 'Формат'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
          <option value="any">{lang === 'en' ? 'Any format' : 'Любой формат'}</option>
          <option value="movie">{lang === 'en' ? 'Movie / Special' : 'Полнометражка / спешл'}</option>
          <option value="short">{lang === 'en' ? 'Short series (≤13 eps)' : 'Короткий сериал (≤13 серий)'}</option>
          <option value="series">{lang === 'en' ? 'Series / ONA' : 'Сериал / ONA'}</option>
        </select>
        <select bind:value={wizEra} aria-label={lang === 'en' ? 'Era' : 'Эпоха'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
          <option value="any">{lang === 'en' ? 'Any era (1970–2026)' : 'Любая эпоха (1970–2026)'}</option>
          <option value="classic">{lang === 'en' ? 'Classic (< 2010)' : 'Классика (< 2010)'}</option>
          <option value="2010s">2010–2019</option>
          <option value="2020s">2020–2026</option>
        </select>
        <select bind:value={wizVibe} aria-label={lang === 'en' ? 'Mood / trope' : 'Настроение / троп'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
          <option value="any">{lang === 'en' ? 'Any vibe' : 'Любой вайб'}</option>
          {#each availableTropes as [tKey]}
            <option value={tKey}>{(lang === 'en' ? TROPE_LABELS_EN[tKey] : TROPE_LABELS[tKey]) || tKey}</option>
          {/each}
        </select>
      </div>
      <div class="flex flex-wrap items-center gap-4 text-xs text-slate-300">
        <label class="inline-flex items-center gap-1.5 cursor-pointer">
          <input type="checkbox" bind:checked={wizMinCqi} class="rounded border-slate-600 bg-slate-900 text-emerald-500" />
          <span>{lang === 'en' ? 'Only CQI ≥ 8.2' : 'Только CQI ≥ 8.2'}</span>
        </label>
        <label class="inline-flex items-center gap-1.5 cursor-pointer">
          <input type="checkbox" bind:checked={wizHideWatched} class="rounded border-slate-600 bg-slate-900 text-emerald-500" />
          <span>{lang === 'en' ? 'Hide watched' : 'Скрыть просмотренное'}</span>
        </label>
        <label class="inline-flex items-center gap-1.5 cursor-pointer">
          <input type="checkbox" bind:checked={wizStandalone} class="rounded border-slate-600 bg-slate-900 text-emerald-500" />
          <span>{lang === 'en' ? 'Standalone (no prequel needed)' : 'Без приквелов (standalone)'}</span>
        </label>
        <span class="font-mono text-[11px] text-slate-400">{lang === 'en' ? `Pool: ${wizardPool.length}` : `В пуле: ${wizardPool.length}`}</span>
      </div>
      {#if luckyPick}
        <a href={`${basePrefix}/anime/${luckyPick.mal_id || luckyPick.id}/`} class="block rounded-xl border border-amber-400/60 bg-amber-950/30 hover:bg-amber-950/50 p-3.5 transition">
          <div class="flex items-center justify-between gap-2 text-[11px] font-mono">
            <span class="text-amber-300 font-bold">{lang === 'en' ? 'LUCKY PICK' : 'СЛУЧАЙНАЯ НАХОДКА'}</span>
            <span class="text-emerald-400 font-bold">CQI {Number(luckyPick.cqi_rank ?? luckyPick.cqi ?? 0).toFixed(2)} • MAL {Number(luckyPick.mal_score ?? 0).toFixed(2)}</span>
          </div>
          <div class="text-sm font-black text-white mt-1">{luckyPick.en}</div>
          {#if lang === 'en' ? (luckyPick.why_loved_en || luckyPick.why_loved) : luckyPick.why_loved}
            <div class="text-xs text-slate-300 mt-1 line-clamp-2">{lang === 'en' ? (luckyPick.why_loved_en || luckyPick.why_loved) : luckyPick.why_loved}</div>
          {/if}
        </a>
      {/if}
      {#if wizardPicks.length === 0}
        <p class="text-xs text-slate-400">{lang === 'en' ? 'No titles match this combination — try relaxing era or vibe.' : 'По этой комбинации тайтлов нет — попробуйте ослабить эпоху или вайб.'}</p>
      {:else}
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 pt-1">
          {#each wizardPicks as pick, i (pick.mal_id || pick.id)}
            <a href={`${basePrefix}/anime/${pick.mal_id || pick.id}/`} class="rounded-xl border border-slate-700/80 hover:border-emerald-400/60 bg-slate-950/80 p-3 flex flex-col justify-between gap-2 transition">
              <div>
                <div class="flex items-center justify-between text-[10px] font-mono">
                  <span class="text-amber-300 font-bold">#{i + 1}</span>
                  <span class="text-emerald-400 font-bold">CQI {Number(pick.cqi_rank ?? pick.cqi ?? 0).toFixed(2)}</span>
                </div>
                <div class="text-xs font-bold text-white mt-1 line-clamp-2">{pick.en}</div>
                {#if lang === 'en' ? (pick.why_loved_en || pick.why_loved) : pick.why_loved}
                  <div class="text-[10px] text-slate-400 mt-1 line-clamp-2">{lang === 'en' ? (pick.why_loved_en || pick.why_loved) : pick.why_loved}</div>
                {/if}
              </div>
              <div class="text-[10px] font-mono text-slate-400">{pick.year || '—'} • MAL {Number(pick.mal_score ?? 0).toFixed(2)}</div>
            </a>
          {/each}
        </div>
      {/if}
    {/if}
  </div>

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
        aria-label="Пресет"
        bind:value={preset}
        class="md:col-span-2 rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
      >
        <option value="curator">{tr(lang, 'presetCurator')}</option>
        <option value="critics">{tr(lang, 'presetCritics')}</option>
        <option value="reviews_first">{tr(lang, 'presetReviews')}</option>
        <option value="hall_of_fame">{tr(lang, 'presetHof')}</option>
      </select>
      <select
        aria-label="Жанр"
        bind:value={selectedGenre}
        class="md:col-span-2 rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
      >
        <option value="all">{tr(lang, 'allGenres')}</option>
        {#each genres as g}
          <option value={g}>{g}</option>
        {/each}
      </select>
      <select
        aria-label="Сортировка"
        bind:value={sortBy}
        class="md:col-span-3 rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
      >
        <option value="cqi">{lang === 'en' ? 'Sort: Honest CQI_rank' : 'Сортировать: Honest CQI_rank'}</option>
        <option value="genre_z">{lang === 'en' ? 'Sort: Within Genre (z_genre)' : 'Сортировать: Внутри жанра (z_genre)'}</option>
        <option value="delta">{lang === 'en' ? 'Sort: Δ Lift vs MAL' : 'Сортировать: Лифт Δ к MAL'}</option>
        <option value="rev">{lang === 'en' ? 'Sort: Review Voice' : 'Сортировать: Сила рецензий'}</option>
        <option value="mal">{lang === 'en' ? 'Sort: MAL Score' : 'Сортировать: Оценка MAL'}</option>
        <option value="year">{lang === 'en' ? 'Sort: Newest First' : 'Сортировать: Сначала новые'}</option>
      </select>
    </div>

    <div class="flex flex-wrap items-center gap-3 text-xs">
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
      {lang === 'en' ? 'Found:' : 'Найдено:'} <strong class="text-indigo-300">{filtered.length}</strong> {lang === 'en' ? `of ${allItems.length} unique titles` : `из ${allItems.length} уникальных тайтлов`}
    </div>
  </div>

  <!-- Results Grid -->
  <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
    {#each filtered.slice(0, visibleLimit) as it, idx (it.mal_id || it.id)}
      {@const mid = String(it.mal_id || it.id)}
      {@const isSeen = watchedSet.has(mid)}
      <a
        href={`${basePrefix}/anime/${mid}/`}
        class="perf-card group flex gap-3 rounded-2xl border {isSeen ? 'border-emerald-700/60 bg-emerald-950/15' : 'border-slate-800/90 bg-slate-900/80'} hover:border-indigo-500/60 p-3 transition shadow-lg"
      >
        <img
          src={resolvePosterUrl(it.poster, basePrefix)}
          alt={it.en}
          width="64"
          height="92"
          loading="lazy"
          decoding="async"
          referrerpolicy="no-referrer"
          onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)}
          class="w-16 h-[92px] shrink-0 object-cover rounded-xl border border-slate-700 bg-slate-950"
        />
        <div class="flex-1 min-w-0 flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between gap-1 text-[10px] font-mono">
              <span class="text-slate-400">#{idx + 1} • {it.year || '—'}</span>
              <span class="font-bold text-indigo-300">CQI {it._cqiRank.toFixed(2)}</span>
            </div>
            <h2 class="font-bold text-sm text-white group-hover:text-indigo-300 truncate mt-0.5">{it.en}</h2>
            {#if it.ru && it.ru !== it.en}
              <div class="text-[11px] text-slate-400 truncate">{it.ru}</div>
            {/if}
            <div class="text-[10px] text-slate-400 truncate mt-0.5">
              {it.studio || 'Unknown'} • {formatReleaseType(it.format_type)}
            </div>
          </div>
          <div class="flex flex-wrap items-center gap-1.5 mt-1.5 text-[10px] font-mono">
            <span class="text-slate-400">MAL {Number(it.mal_score ?? 0).toFixed(2)}</span>
            <span class={it._delta >= 0 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
              {it._delta >= 0 ? '+' : ''}{it._delta.toFixed(2)}
            </span>
            {#if it.is_hidden_gem}
              <span class="rounded bg-emerald-500/20 text-emerald-300 px-1 py-0.2 border border-emerald-500/30">GEM</span>
            {/if}
            <button
              type="button"
              onclick={(e) => toggleWatched(mid, e)}
              title={isSeen ? (lang === 'en' ? 'Marked watched' : 'Отмечено просмотренным') : (lang === 'en' ? 'Mark watched' : 'Отметить просмотренным')}
              class="ml-auto inline-flex items-center justify-center min-w-[24px] min-h-[24px] rounded border px-2 py-0.5 cursor-pointer transition {isSeen ? 'border-emerald-500 bg-emerald-600/30 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
            >
              {isSeen ? '✓' : '+'}
            </button>
          </div>
        </div>
      </a>
    {/each}
  </div>

  {#if filtered.length > visibleLimit}
    <div class="text-center pt-2">
      <button
        type="button"
        onclick={() => (visibleLimit += 60)}
        class="rounded-xl border border-indigo-500/50 bg-indigo-950/60 hover:bg-indigo-900/70 px-5 py-2 text-xs font-bold text-indigo-200 cursor-pointer transition"
      >
        {lang === 'en' ? `Show more (${filtered.length - visibleLimit} left)` : `Показать ещё (${filtered.length - visibleLimit} осталось)`}
      </button>
    </div>
  {/if}
</div>
