<script>
  import { onMount, untrack } from 'svelte';
  import { loadWatchlist, saveWatchlist, fetchShikimoriWatchlist, fetchAniListWatchlist } from '../utils/watchlist.js';
  import { loadReadingList, saveReadingList } from '../utils/readingList.js';
  import { hydrateCatalogLite, mergeCatalogText } from '../utils/catalogLite.js';
  import {
    computeAnimeDna,
    computeReadingDna,
    encodeDnaShareCode,
    decodeDnaShareCode,
    compareFriendDna,
  } from '../utils/profileBackup.js';
  import { downloadFriendCompareCardPng } from '../utils/exportCard.js';
  import AnimeDnaPanel from './AnimeDnaPanel.svelte';
  import MalShelfAuditCard from './MalShelfAuditCard.svelte';
  import GemRouletteWidget from './GemRouletteWidget.svelte';
  import ReadingDnaRecommender from './ReadingDnaRecommender.svelte';

  let { initialItems = [], totalCount = 0, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');

  let pool = $state(untrack(() => initialItems));
  let watchlist = $state({ entries: {}, updatedAt: null });
  let readingList = $state({ entries: {}, updatedAt: null });
  let readingItems = $state([]);
  let animeToReading = $state({});
  const rEntries = $derived(Object.entries(readingList?.entries || {}));
  let syncSource = $state('shikimori');
  let syncUsername = $state('');
  let syncBusy = $state(false);
  let syncMsg = $state('');
  let syncErr = $state('');
  let friendCodeInput = $state('');
  let friendToast = $state('');
  let friendErr = $state('');
  let friendCmp = $state(/** @type {any} */ (null));

  const watchedSet = $derived.by(() => {
    const out = new Set();
    for (const [mid, ev] of Object.entries(watchlist?.entries || {})) {
      if (ev && ev.status && ev.status !== 'Plan to Watch') out.add(String(mid));
    }
    return out;
  });
  const myDna = $derived.by(() => computeAnimeDna(pool, watchlist?.entries || {}));
  const myReadingDna = $derived.by(() => computeReadingDna(readingList?.entries || {}, animeToReading));

  function copyMyShareCode() {
    try {
      const code = encodeDnaShareCode(
        myDna,
        myReadingDna,
        Array.from(watchedSet),
        Object.keys(readingList?.entries || {})
      );
      navigator.clipboard?.writeText(code).catch(() => {});
      friendToast = isEn ? 'AT2 share code copied!' : 'Код DNA v2 (AT2:...) скопирован!';
      setTimeout(() => { friendToast = ''; }, 2600);
    } catch (e) {
      friendErr = e?.message || 'Encode error';
    }
  }

  function runFriendCompare() {
    friendErr = '';
    try {
      const decoded = decodeDnaShareCode(friendCodeInput);
      const rIds = new Set(Object.keys(readingList?.entries || {}));
      friendCmp = compareFriendDna(pool, watchedSet, rIds, myDna, decoded);
    } catch (e) {
      friendCmp = null;
      friendErr = e?.message || (isEn ? 'Invalid AT2 share code' : 'Неверный код AT2:...');
    }
  }

  onMount(async () => {
    watchlist = loadWatchlist();
    readingList = loadReadingList();
    fetch(`${basePrefix}/data/reading_catalog.json`)
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => { if (Array.isArray(d)) readingItems = d; })
      .catch(() => {});
    fetch(`${basePrefix}/data/anime_to_reading.json`)
      .then((r) => (r.ok ? r.json() : {}))
      .then((d) => { if (d && typeof d === 'object') animeToReading = d; })
      .catch(() => {});
    if (pool.length < (totalCount || 500)) {
      try {
        const res = await fetch(`${basePrefix}/data/catalog_lite.json`);
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data) && data.length > 0) {
            const hydrated = hydrateCatalogLite(data);
            pool = hydrated;
            fetch(`${basePrefix}/data/catalog_text.json`)
              .then((trRes) => (trRes.ok ? trRes.json() : null))
              .then((tm) => { if (tm) pool = [...mergeCatalogText(hydrated, tm)]; })
              .catch(() => {});
          }
        }
      } catch {
        // ignore network error
      }
    }
    try {
      const qs = new URLSearchParams(window.location.search || '');
      const qsSrc = qs.get('sync');
      const qsUser = qs.get('user');
      if ((qsSrc === 'shikimori' || qsSrc === 'anilist') && qsUser) {
        syncSource = qsSrc;
        syncUsername = qsUser;
        runSync();
      }
    } catch { /* ignore */ }
  });

  async function runSync() {
    const user = syncUsername.trim();
    if (!user) return;
    syncBusy = true;
    syncMsg = '';
    syncErr = '';
    try {
      const parsed = syncSource === 'anilist'
        ? await fetchAniListWatchlist(user)
        : await fetchShikimoriWatchlist(user);
      const next = {
        entries: { ...(watchlist?.entries || {}), ...(parsed?.entries || {}) },
        updatedAt: new Date().toISOString(),
      };
      watchlist = next;
      saveWatchlist(next);
      syncMsg = isEn ? `Imported ${parsed.count} titles from ${syncSource}!` : `Загружено ${parsed.count} тайтлов из ${syncSource}!`;
    } catch (e) {
      syncErr = e?.message || (isEn ? 'Sync failed' : 'Ошибка загрузки');
    } finally {
      syncBusy = false;
    }
  }
</script>

<div class="space-y-6">
  <!-- Fast local profile sync -->
  <section class="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-3">
    <div class="space-y-0.5">
      <div class="text-xs font-black text-white">
        {isEn ? 'Load Your List in 1 Click (100% Local)' : 'Загрузите свой список за 1 клик (100% локально)'}
      </div>
      <div class="text-[11px] text-slate-400">
        {isEn ? 'Stored only in browser localStorage — unlocks personal DNA stats and filters out watched titles.' : 'Данные хранятся только в localStorage браузера — открывает личный DNA и исключает просмотренное в рулетке.'}
      </div>
    </div>
    <form class="flex flex-wrap items-center gap-2" onsubmit={(e) => { e.preventDefault(); runSync(); }}>
      <select bind:value={syncSource} aria-label="Source" class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200">
        <option value="shikimori">Shikimori</option>
        <option value="anilist">AniList</option>
      </select>
      <input
        type="text"
        bind:value={syncUsername}
        placeholder={isEn ? 'Username' : 'Никнейм'}
        class="w-40 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200 placeholder-slate-500"
      />
      <button type="submit" disabled={syncBusy} class="rounded-xl bg-fuchsia-600 hover:bg-fuchsia-500 disabled:opacity-50 px-3.5 py-2 text-xs font-bold text-white cursor-pointer">
        {syncBusy ? '…' : (isEn ? 'Sync' : 'Загрузить')}
      </button>
    </form>
  </section>
  {#if syncMsg}<div class="text-xs font-mono text-emerald-300 px-1">{syncMsg}</div>{/if}
  {#if syncErr}<div class="text-xs font-mono text-rose-400 px-1">{syncErr}</div>{/if}

  <AnimeDnaPanel {pool} entries={watchlist?.entries || {}} {lang} onProfileRestored={() => { watchlist = loadWatchlist(); }} />

  <MalShelfAuditCard {pool} entries={watchlist?.entries || {}} {lang} onImported={(parsed) => { watchlist = { entries: parsed.entries, updatedAt: parsed.updatedAt }; saveWatchlist(watchlist); }} />

  <!-- Local Reading Edition Progress & Unified Backup -->
  <section class="rounded-2xl border border-amber-800/50 bg-slate-900/90 p-5 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-amber-300">Reading Edition Tracker</div>
        <h2 class="text-sm font-black text-white">
          {isEn ? `Local Reading List (${rEntries.length} titles)` : `Локальный трекер чтения (${rEntries.length} тайтлов)`}
        </h2>
      </div>
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/`} class="rounded-xl border border-amber-600/50 bg-amber-950/40 px-3 py-1.5 font-semibold text-amber-200 hover:bg-amber-900/50 transition">
          {isEn ? 'Browse Reading →' : 'К рейтингу манги и новелл →'}
        </a>
        <button
          type="button"
          onclick={() => {
            const blob = new Blob([JSON.stringify({ watchlist, readingList }, null, 2)], { type: 'application/json' });
            const a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'animetop_full_profile_backup.json';
            a.click();
          }}
          class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 font-semibold text-slate-200 hover:border-emerald-400 cursor-pointer"
        >
          {isEn ? 'Export Full JSON' : 'Бэкап Anime+Reading'}
        </button>
        <label class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 font-semibold text-slate-200 hover:border-cyan-400 cursor-pointer">
          {isEn ? 'Import JSON' : 'Импорт JSON'}
          <input type="file" accept="application/json" class="hidden" onchange={async (e) => {
            const f = e.currentTarget?.files?.[0];
            if (!f) return;
            try {
              const d = JSON.parse(await f.text());
              if (d?.watchlist?.entries) { watchlist = d.watchlist; saveWatchlist(d.watchlist); }
              if (d?.readingList?.entries) { readingList = d.readingList; saveReadingList(d.readingList); }
            } catch { /* ignore invalid json */ }
          }} />
        </label>
      </div>
    </div>
    {#if rEntries.length > 0}
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-xs">
        {#each rEntries.slice(0, 12) as [rid, rv] (rid)}
          <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/${rid}/`} class="rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 flex items-center justify-between gap-2 hover:border-amber-500/40">
            <span class="text-slate-200 truncate">{rv.title || rid}</span>
            <span class="font-mono text-[10px] text-amber-300 shrink-0">{rv.status}</span>
          </a>
        {/each}
      </div>
    {/if}
  </section>

  <ReadingDnaRecommender animePool={pool} watchlistEntries={watchlist?.entries || {}} {readingItems} {lang} {basePrefix} />

  <!-- Compare with Friend 2.0 (Anime + Reading DNA PNG) -->
  <section class="rounded-2xl border border-cyan-800/50 bg-slate-900/90 p-5 space-y-3" id="friend-dna-v2">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-cyan-300">Compare with Friend 2.0</div>
        <h2 class="text-sm font-black text-white">
          {isEn ? 'Shareable Anime + Reading DNA Duel (1200×630 PNG)' : 'Сравнение DNA 2.0: Аниме + Чтение (PNG 1200×630)'}
        </h2>
      </div>
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <button type="button" onclick={copyMyShareCode} class="rounded-xl border border-fuchsia-500/60 bg-fuchsia-950/50 hover:bg-fuchsia-900/60 px-3 py-1.5 font-bold text-fuchsia-200 cursor-pointer">
          {isEn ? 'Copy My AT2 Code' : 'Скопировать мой код AT2'}
        </button>
        {#if friendCmp}
          <button type="button" onclick={() => downloadFriendCompareCardPng(myDna, friendCmp, lang)} class="rounded-xl border border-cyan-500/60 bg-cyan-950/50 hover:bg-cyan-900/60 px-3 py-1.5 font-bold text-cyan-200 cursor-pointer">
            {isEn ? 'Save Duel PNG' : 'Скачать PNG'}
          </button>
        {/if}
      </div>
    </div>
    <form class="flex flex-wrap gap-2" onsubmit={(e) => { e.preventDefault(); runFriendCompare(); }}>
      <input
        type="text"
        bind:value={friendCodeInput}
        placeholder={isEn ? 'Paste friend AT2:... code' : 'Вставьте код друга AT2:...'}
        class="flex-1 min-w-[220px] rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-mono text-slate-200 placeholder-slate-500"
      />
      <button type="submit" class="rounded-xl bg-cyan-700 hover:bg-cyan-600 px-4 py-2 text-xs font-bold text-white cursor-pointer">
        {isEn ? 'Compare' : 'Сравнить'}
      </button>
    </form>
    {#if friendToast}<div class="text-xs font-mono text-emerald-300">{friendToast}</div>{/if}
    {#if friendErr}<div class="text-xs font-mono text-rose-400">{friendErr}</div>{/if}
    {#if friendCmp}
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs pt-1">
        <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3 font-mono space-y-1">
          <div class="text-cyan-300 font-bold">{friendCmp.overlapPct}% {isEn ? 'overlap' : 'совпадения'}</div>
          <div class="text-slate-300">{isEn ? 'Anime' : 'Аниме'}: {friendCmp.sharedCount} · {isEn ? 'Reading' : 'Чтение'}: {friendCmp.sharedReadingCount}</div>
          <div class="text-slate-400">E/W Δ: {friendCmp.eastDiff}% ({myDna.eastPct}% vs {friendCmp.friendEastPct}%)</div>
        </div>
        <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3 space-y-1">
          <div class="text-[10px] font-bold uppercase text-emerald-300">{isEn ? '3 Shared Gems' : '3 общих гема'}</div>
          {#if friendCmp.sharedGems.length === 0}
            <div class="text-slate-400">—</div>
          {:else}
            {#each friendCmp.sharedGems as g}
              <div class="text-slate-200 truncate">• {g.en} <span class="font-mono text-emerald-400">{Number(g.cqi_rank ?? g.cqi ?? 0).toFixed(2)}</span></div>
            {/each}
          {/if}
        </div>
        <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3 space-y-1">
          <div class="text-[10px] font-bold uppercase text-amber-300">{isEn ? 'East vs West Disputes' : 'Споры Восток vs Запад'}</div>
          {#if friendCmp.eastDisputes.length === 0}
            <div class="text-slate-400">—</div>
          {:else}
            {#each friendCmp.eastDisputes as d}
              <div class="text-slate-200 truncate">• {d.en} <span class="font-mono text-amber-300">{d.gap >= 0 ? '+' : ''}{d.gap.toFixed(2)}</span></div>
            {/each}
          {/if}
        </div>
      </div>
    {/if}
  </section>

  <GemRouletteWidget items={pool} {watchedSet} {lang} {basePrefix} />
</div>
