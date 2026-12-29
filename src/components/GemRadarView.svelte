<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { formatReleaseType } from '../utils/formatters.js';

  let {
    animeList = [],
    lang = 'ru',
    onSelectAnime = null,
    onToggleCompare = null,
    compareIds = [],
  } = $props();

  const isEn = $derived(lang === 'en');
  let maxMembersRoot = $state(300000);
  let sortBy = $state('lift'); // 'lift' | 'passion' | 'peak' | 'reviews' | 'cqi'
  let excludeSequels = $state(false);

  let gems = $derived.by(() => {
    const filtered = animeList.filter((it) => {
      const mRoot = Number(it.sequel_info?.members_root ?? it.members ?? 0);
      if (mRoot > maxMembersRoot) return false;
      if (excludeSequels && it.sequel_info?.is_sequel) return false;
      if (it.is_review_bombed) return false;
      return true;
    });

    filtered.sort((a, b) => {
      if (sortBy === 'passion') return (b.passion_adj ?? -9) - (a.passion_adj ?? -9);
      if (sortBy === 'peak') return (b.peak_adj ?? -9) - (a.peak_adj ?? -9);
      if (sortBy === 'reviews') return (b.rev_adj ?? -9) - (a.rev_adj ?? -9);
      if (sortBy === 'cqi') return (b.cqi_rank ?? b.cqi ?? 0) - (a.cqi_rank ?? a.cqi ?? 0);
      // Default: curatorial lift over MAL
      const la = Number(a.delta ?? ((a.cqi_rank ?? a.cqi ?? 0) - (a.mal_score ?? 0)));
      const lb = Number(b.delta ?? ((b.cqi_rank ?? b.cqi ?? 0) - (b.mal_score ?? 0)));
      return lb - la;
    });

    return filtered;
  });

  function formatMembers(n) {
    const v = Number(n || 0);
    if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
    if (v >= 1000) return `${Math.round(v / 1000)}K`;
    return String(v);
  }
</script>

<div class="space-y-5">
  <div class="rounded-2xl border border-emerald-800/50 bg-gradient-to-r from-emerald-950/40 via-slate-900/90 to-cyan-950/30 p-5 shadow-xl">
    <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
      <div>
        <div class="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-emerald-300 mb-2">
          {isEn ? 'Gem Radar • Niche Masterpieces' : 'Радар находок • Нишевые шедевры'}
        </div>
        <h2 class="text-xl font-black text-white tracking-tight">
          {isEn ? 'Great Titles Underestimated by the Mainstream' : 'Крутые, но недооценённые массой тайтлы'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-2xl">
          {#if isEn}
            Filters out mainstream hits by franchise-root audience (<span class="font-mono text-emerald-300">≤ {formatMembers(maxMembersRoot)}</span>) and highlights titles with the strongest connoisseur lift, cult loyalty, peak 10/10s, and reviews.
          {:else}
            Отсеивает мейнстрим-блокбастеры по аудитории корня франшизы (<span class="font-mono text-emerald-300">≤ {formatMembers(maxMembersRoot)}</span>) и выводит тайтлы с сильнейшим лифтом знатоков, культовой лояльностью, пиковыми 10/10 и рецензиями.
          {/if}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5 shrink-0">
        <select
          aria-label={isEn ? 'Audience cap' : 'Лимит аудитории'}
          bind:value={maxMembersRoot}
          class="rounded-lg border border-emerald-700/60 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-emerald-400 focus:outline-none"
        >
          <option value={100000}>{isEn ? 'Under 100K viewers (ultra-niche)' : 'До 100K зрителей (ультра-ниша)'}</option>
          <option value={200000}>{isEn ? 'Under 200K viewers' : 'До 200K зрителей'}</option>
          <option value={300000}>{isEn ? 'Under 300K viewers (default)' : 'До 300K зрителей (по умолчанию)'}</option>
          <option value={500000}>{isEn ? 'Under 500K viewers' : 'До 500K зрителей'}</option>
        </select>

        <select
          aria-label={isEn ? 'Sort radar' : 'Сортировка радара'}
          bind:value={sortBy}
          class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-emerald-400 focus:outline-none"
        >
          <option value="lift">{isEn ? 'By lift Δ (CQI − MAL)' : 'По лифту Δ (CQI − MAL)'}</option>
          <option value="reviews">{isEn ? 'By review strength' : 'По силе рецензий'}</option>
          <option value="passion">{isEn ? 'By cult loyalty' : 'По культовости'}</option>
          <option value="peak">{isEn ? 'By peak 10/10 share' : 'По пиковым 10/10'}</option>
          <option value="cqi">{isEn ? 'By final Honest CQI' : 'По итоговому CQI'}</option>
        </select>

        <button
          type="button"
          aria-pressed={excludeSequels}
          onclick={() => (excludeSequels = !excludeSequels)}
          class="rounded-lg border px-2.5 py-1.5 text-xs font-semibold cursor-pointer transition {excludeSequels ? 'border-emerald-500 bg-emerald-600/25 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
        >
          {isEn ? 'Originals / S1 only' : 'Только оригиналы / S1'}
        </button>
      </div>
    </div>

    <div class="mt-3 text-[11px] font-mono text-slate-400">
      {isEn ? 'Gems found:' : 'Найдено находок:'} <strong class="text-emerald-300">{gems.length}</strong> {isEn ? 'of' : 'из'} {animeList.length} {isEn ? 'in collection' : 'в коллекции'}
    </div>
  </div>

  {#if gems.length === 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center text-sm text-slate-400">
      {isEn
        ? 'No titles match the current audience threshold in this collection. Try raising it to 500K or disabling the sequel filter.'
        : 'В выбранной коллекции нет тайтлов под текущие ограничения аудитории. Попробуйте увеличить порог до 500K или выключить фильтр сиквелов.'}
    </div>
  {:else}
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {#each gems.slice(0, 48) as item (item.id)}
        {@const deltaVal = Number(item.delta ?? ((item.cqi_rank ?? item.cqi ?? 0) - (item.mal_score ?? 0)))}
        {@const mRoot = Number(item.sequel_info?.members_root ?? item.members ?? 0)}
        {@const isCompared = compareIds.includes(item.id)}
        <div class="group rounded-2xl border border-slate-800/90 hover:border-emerald-600/60 bg-slate-900/80 p-3.5 shadow-lg transition flex gap-3.5">
          <button
            type="button"
            onclick={() => onSelectAnime && onSelectAnime(item)}
            aria-label={isEn ? `Open ${item.en}` : `Открыть ${item.en}`}
            class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-xl overflow-hidden"
          >
            <img
              src={item.poster || item.image}
              alt={item.en}
              width="72"
              height="104"
              loading="lazy"
              decoding="async"
              referrerpolicy="no-referrer"
              onerror={(e) => handleImageError(e, item.en, item.primary_genre, item.studio)}
              class="w-[72px] h-[104px] object-cover rounded-xl border border-slate-700/80 bg-slate-950"
            />
          </button>

          <div class="flex-1 min-w-0 flex flex-col justify-between">
            <div>
              <div class="flex items-center justify-between gap-2 mb-1">
                <span class="font-mono text-[10px] font-bold text-slate-400">
                  #{item.rank} • {formatMembers(mRoot)} {isEn ? 'viewers' : 'зрит.'}
                </span>
                <span class="rounded px-1.5 py-0.5 text-[10px] font-mono font-bold {deltaVal >= 0 ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}">
                  {deltaVal >= 0 ? '+' : ''}{deltaVal.toFixed(2)}
                </span>
              </div>

              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(item)}
                class="block max-w-full text-left font-bold text-sm text-white group-hover:text-emerald-300 truncate bg-transparent border-0 p-0 cursor-pointer"
                title={item.en}
              >
                {item.en}
              </button>
              {#if !isEn && item.ru && item.ru !== item.en}
                <div class="text-[11px] text-slate-400 truncate">{item.ru}</div>
              {/if}
              <div class="text-[10px] text-slate-500 truncate mt-0.5">
                {item.studio || 'Unknown'} • {formatReleaseType(item.format_type || item.category, lang)}
              </div>
            </div>

            <div class="mt-2.5 pt-2 border-t border-slate-800/80 flex items-center justify-between gap-2">
              <div class="flex flex-wrap gap-1.5 text-[10px] font-mono">
                <span class="text-indigo-300 font-bold">CQI {(item.cqi_rank ?? item.cqi ?? 0).toFixed(2)}</span>
                <span class="text-slate-500">MAL {(item.mal_score ?? 0).toFixed(2)}</span>
                {#if item.rev_adj != null && Math.abs(item.rev_adj) >= 0.01}
                  <span class={item.rev_adj > 0 ? 'text-cyan-300' : 'text-rose-300'}>{isEn ? 'rev' : 'рев'} {item.rev_adj > 0 ? '+' : ''}{Number(item.rev_adj).toFixed(2)}</span>
                {/if}
              </div>

              {#if onToggleCompare}
                <button
                  type="button"
                  onclick={() => onToggleCompare(item.id)}
                  class="rounded border px-1.5 py-0.5 text-[10px] font-semibold cursor-pointer transition {isCompared ? 'border-indigo-400 bg-indigo-500/30 text-white' : 'border-slate-700 text-slate-400 hover:text-white'}"
                >
                  {isCompared ? (isEn ? 'In 1v1' : 'В 1v1') : '1v1'}
                </button>
              {/if}
            </div>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>
