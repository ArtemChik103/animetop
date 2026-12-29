<script>
  import { recommendReadingFromAnimeDna } from '../utils/readingRecommender.js';

  let { animePool = [], watchlistEntries = {}, readingItems = [], lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');

  let unadaptedOnly = $state(false);
  let category = $state('all');

  const rec = $derived(recommendReadingFromAnimeDna(animePool, watchlistEntries, readingItems, { unadaptedOnly, category, limit: 6 }));
</script>

{#if readingItems?.length}
  <section class="rounded-2xl border border-cyan-800/50 bg-slate-900/90 p-5 space-y-4 shadow-xl">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-cyan-300">
          {isEn ? 'Cross-Media Match • 100% Local' : 'Кросс-медиа подбор • 100% локально'}
        </div>
        <h2 class="text-sm sm:text-base font-black text-white mt-0.5">
          {#if rec.personalized}
            {isEn ? `What to Read from Your Anime DNA (${rec.matchedAnime} anime)` : `Что почитать по вашему Anime DNA (${rec.matchedAnime} аниме)`}
          {:else}
            {isEn ? 'Top Reading Picks (sync watchlist to personalize)' : 'Топ для чтения (загрузите список аниме для персонализации)'}
          {/if}
        </h2>
      </div>
      <div class="flex flex-wrap items-center gap-2 text-[11px]">
        <select bind:value={category} aria-label="Reading category" class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200">
          <option value="all">{isEn ? 'All formats' : 'Все форматы'}</option>
          <option value="manga">Manga</option>
          <option value="light_novel">Light Novel</option>
          <option value="manhwa">Manhwa</option>
          <option value="manhua">Manhua</option>
          <option value="web_novel">Web Novel</option>
        </select>
        <button
          type="button"
          aria-pressed={unadaptedOnly}
          onclick={() => (unadaptedOnly = !unadaptedOnly)}
          class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {unadaptedOnly ? 'border-amber-400 bg-amber-500/20 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-300'}"
        >
          {isEn ? 'No Anime Yet' : 'Без экранизации'}
        </button>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
      {#each rec.items as it (it.id)}
        <a href={`${basePrefix}${isEn ? '/en' : ''}/reading/${it.id}/`} class="rounded-xl border border-slate-800 hover:border-cyan-500/60 bg-slate-950/80 p-3 flex gap-3 transition">
          {#if it.poster}
            <img src={`${basePrefix}${it.poster}`} alt={it.en} loading="lazy" class="w-12 h-16 rounded-lg object-cover border border-slate-800 shrink-0" />
          {/if}
          <div class="min-w-0 flex-1 space-y-1">
            <div class="flex items-center justify-between gap-1 text-[10px] font-mono">
              <span class="text-amber-300 uppercase">{it.reading_category}</span>
              {#if it._matchPct != null}
                <span class="text-emerald-400 font-bold">{it._matchPct}%</span>
              {:else}
                <span class="text-emerald-400 font-bold">CQI {Number(it.cqi_rank ?? 0).toFixed(2)}</span>
              {/if}
            </div>
            <div class="text-xs font-bold text-white line-clamp-1">{isEn ? it.en : (it.ru || it.en)}</div>
            <div class="text-[10px] text-slate-400 font-mono line-clamp-1">
              {#if it._matchPct != null}CQI {Number(it.cqi_rank ?? 0).toFixed(2)}{/if}
              {#if it._reasons?.length}{it._matchPct != null ? ' • ' : ''}{it._reasons.slice(0, 2).join(', ')}{/if}
              {#if it._watchedAdaptation} • {isEn ? 'liked anime' : 'смотрели аниме'}{/if}
            </div>
          </div>
        </a>
      {/each}
    </div>
  </section>
{/if}
