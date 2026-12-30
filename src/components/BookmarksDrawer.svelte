<script>
  import { handleImageError } from '../utils/imageFallback.js';

  let {
    isOpen = false,
    animeList = [],
    bookmarks = [],
    lang = 'en',
    onClose = null,
    onSelectAnime = null,
    onToggleBookmark = null
  } = $props();

  const isEn = $derived(lang === 'en');

  let bookmarkedAnime = $derived(
    animeList.filter(a => bookmarks.some(b => String(b) === String(a.id)))
  );

  function handleKeydown(e) {
    if (isOpen && e.key === 'Escape') {
      onClose?.();
    }
  }

  function exportBookmarksJson() {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(bookmarkedAnime, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", "animetop_bookmarks.json");
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if isOpen}
 <div class="fixed inset-0 z-50 overflow-hidden bg-slate-950/70 backdrop-blur-sm">
  <button
    type="button"
    class="fixed inset-0 w-full h-full cursor-default bg-transparent border-0"
    onclick={onClose}
    aria-label={isEn ? 'Close bookmarks' : 'Закрыть закладки'}
  ></button>
    <div
      role="dialog"
      aria-modal="true"
      class="absolute inset-y-0 right-0 max-w-full flex pl-4 sm:pl-10"
    >
 <div class="w-screen max-w-md bg-slate-900 border-l border-slate-800 shadow-2xl p-6 flex flex-col justify-between">
 <div>
 <!-- Header -->
 <div class="flex items-center justify-between pb-4 border-b border-slate-800">
 <div class="flex items-center gap-2">
 <svg class="w-5 h-5 text-amber-400" fill="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" /></svg>
 <h3 class="text-lg font-bold text-white">{isEn ? `Bookmarks (${bookmarkedAnime.length})` : `Закладки (${bookmarkedAnime.length})`}</h3>
 </div>
 <button
              type="button"
              onclick={onClose}
              aria-label={isEn ? 'Close' : 'Закрыть'}
              class="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white transition cursor-pointer"
            >
 <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
 </button>
 </div>

 <!-- List -->
 <div class="mt-4 space-y-3 overflow-y-auto max-h-[calc(100vh-200px)] pr-1">
            {#if bookmarkedAnime.length === 0}
              <div class="py-12 text-center text-xs text-slate-400 leading-relaxed">
                {#if isEn}
                  No saved titles yet.<br />
                  Click the bookmark icon on any row or card to save it here.
                {:else}
                  У вас пока нет сохранённых тайтлов.<br />
                  Нажмите иконку закладки на карточке или в строке таблицы, чтобы сохранить тайтл.
                {/if}
              </div>
            {:else}
              {#each bookmarkedAnime as item}
 <div class="group flex items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-slate-950/60 p-3 hover:border-slate-700 transition">
 <button
                    type="button"
                    class="flex items-center gap-3 cursor-pointer min-w-0 text-left bg-transparent border-0 p-0 flex-1"
                    onclick={() => { onSelectAnime && onSelectAnime(item); onClose && onClose(); }}
                  >
 <img src={item.poster || item.image} alt={item.en} class="h-12 w-9 rounded-md object-cover border border-slate-700 shrink-0 bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, item.en, item.primary_genre, item.studio)} />
 <div class="min-w-0">
 <div class="text-xs font-bold text-slate-200 truncate group-hover:text-indigo-300 transition">{item.en}</div>
 <div class="text-[11px] text-slate-400 mt-0.5">#{item.rank ?? item.global_rank ?? '—'} • CQI: <span class="text-indigo-400 font-bold font-mono">{(item.cqi_rank ?? item.cqi)?.toFixed(2)}</span></div>
 </div>
 </button>
 <button
                    onclick={() => onToggleBookmark && onToggleBookmark(item.id)}
                    class="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 transition shrink-0 cursor-pointer"
                    title={isEn ? 'Remove' : 'Удалить'}
                    aria-label={isEn ? 'Remove bookmark' : 'Удалить закладку'}
                  >
 <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>
 </button>
 </div>
              {/each}
            {/if}
 </div>
 </div>

 <!-- Footer Actions -->
        {#if bookmarkedAnime.length > 0}
 <div class="pt-4 border-t border-slate-800">
 <button
              onclick={exportBookmarksJson}
              class="w-full rounded-xl bg-indigo-600/90 py-2.5 text-xs font-semibold text-white hover:bg-indigo-500 transition shadow-lg shadow-indigo-600/20 cursor-pointer"
            >
              {isEn ? 'Export bookmarks (JSON)' : 'Экспортировать закладки (JSON)'}
 </button>
 </div>
        {/if}
 </div>
 </div>
 </div>
{/if}
