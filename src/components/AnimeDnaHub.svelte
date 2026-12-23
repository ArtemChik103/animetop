<script>
  import { onMount, untrack } from 'svelte';
  import { loadWatchlist, saveWatchlist, fetchShikimoriWatchlist, fetchAniListWatchlist } from '../utils/watchlist.js';
  import AnimeDnaPanel from './AnimeDnaPanel.svelte';
  import GemRouletteWidget from './GemRouletteWidget.svelte';

  let { initialItems = [], totalCount = 0, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');

  let pool = $state(untrack(() => initialItems));
  let watchlist = $state({ entries: {}, updatedAt: null });
  let syncSource = $state('shikimori');
  let syncUsername = $state('');
  let syncBusy = $state(false);
  let syncMsg = $state('');
  let syncErr = $state('');

  const watchedSet = $derived.by(() => {
    const out = new Set();
    for (const [mid, ev] of Object.entries(watchlist?.entries || {})) {
      if (ev && ev.status && ev.status !== 'Plan to Watch') out.add(String(mid));
    }
    return out;
  });

  onMount(async () => {
    watchlist = loadWatchlist();
    if (pool.length < (totalCount || 500)) {
      try {
        const res = await fetch(`${basePrefix}/data/catalog_lite.json`);
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data) && data.length > 0) pool = data;
        }
      } catch {
        // ignore network error
      }
    }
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

  <GemRouletteWidget items={pool} {watchedSet} {lang} {basePrefix} />
</div>
