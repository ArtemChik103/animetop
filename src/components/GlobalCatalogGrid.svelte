<script>
  import { handleImageError, resolvePosterUrl } from '../utils/imageFallback.js';
  import { formatReleaseType } from '../utils/formatters.js';

  let {
    items = [],
    visibleLimit = 60,
    totalFiltered = 0,
    watchedSet = new Set(),
    lang = 'ru',
    basePrefix = '',
    onToggleWatched = () => {},
    onLoadMore = () => {},
  } = $props();
</script>

<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
  {#each items.slice(0, visibleLimit) as it, idx (it.mal_id || it.id)}
    {@const mid = String(it.mal_id || it.id)}
    {@const isSeen = watchedSet.has(mid)}
    <div
      class="perf-card group relative flex gap-3 rounded-2xl border {isSeen ? 'border-emerald-700/60 bg-emerald-950/15' : 'border-slate-800/90 bg-slate-900/80'} hover:border-indigo-500/60 p-3 transition shadow-lg"
    >
      <a
        href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${mid}/`}
        class="shrink-0 block rounded-xl overflow-hidden"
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
          class="w-16 h-[92px] object-cover border border-slate-700 bg-slate-950 rounded-xl"
        />
      </a>
      <div class="flex-1 min-w-0 flex flex-col justify-between">
        <div>
          <div class="flex items-center justify-between gap-1 text-[10px] font-mono">
            <span class="text-slate-400">#{idx + 1} • {it.year || '—'}</span>
            <span class="font-bold text-indigo-300">CQI {Number(it._cqiRank ?? it.cqi_rank ?? it.cqi ?? 0).toFixed(2)}</span>
          </div>
          <h2 class="font-bold text-sm text-white group-hover:text-indigo-300 mt-0.5 min-w-0">
            <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${mid}/`} class="block truncate hover:text-indigo-300 transition">{it.en}</a>
          </h2>
          {#if it.ru && it.ru !== it.en && lang !== 'en'}
            <div class="text-[11px] text-slate-400 truncate">{it.ru}</div>
          {/if}
          <div class="text-[10px] text-slate-400 truncate mt-0.5">
            {it.studio || 'Unknown'} • {formatReleaseType(it.format_type, lang)}
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-1.5 mt-1.5 text-[10px] font-mono">
          <span class="text-slate-400">MAL {Number(it.mal_score ?? 0).toFixed(2)}</span>
          <span class={Number(it._delta ?? it.delta ?? 0) >= 0 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
            {Number(it._delta ?? it.delta ?? 0) >= 0 ? '+' : ''}{Number(it._delta ?? it.delta ?? 0).toFixed(2)}
          </span>
          {#if it.is_hidden_gem}
            <span class="rounded bg-emerald-500/20 text-emerald-300 px-1 py-0.2 border border-emerald-500/30">GEM</span>
          {/if}
          <button
            type="button"
            onclick={(e) => onToggleWatched(mid, e)}
            aria-label={isSeen ? (lang === 'en' ? 'Marked watched' : 'Отмечено просмотренным') : (lang === 'en' ? 'Mark watched' : 'Отметить просмотренным')}
            title={isSeen ? (lang === 'en' ? 'Marked watched' : 'Отмечено просмотренным') : (lang === 'en' ? 'Mark watched' : 'Отметить просмотренным')}
            class="ml-auto inline-flex items-center justify-center min-w-[24px] min-h-[24px] rounded border px-2 py-0.5 cursor-pointer transition {isSeen ? 'border-emerald-500 bg-emerald-600/30 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-white'}"
          >
            {isSeen ? '✓' : '+'}
          </button>
        </div>
      </div>
    </div>
  {/each}
</div>

{#if totalFiltered > visibleLimit}
  <div class="text-center pt-2">
    <button
      type="button"
      onclick={onLoadMore}
      class="rounded-xl border border-indigo-500/50 bg-indigo-950/60 hover:bg-indigo-900/70 px-5 py-2 text-xs font-bold text-indigo-200 cursor-pointer transition"
    >
      {lang === 'en' ? `Show more (${totalFiltered - visibleLimit} left)` : `Показать ещё (${totalFiltered - visibleLimit} осталось)`}
    </button>
  </div>
{/if}
