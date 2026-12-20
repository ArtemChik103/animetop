<script>
  import { handleImageError } from '../utils/imageFallback.js';

  let {
    animeList = [],
    globalCatalog = [],
    onSelectAnime = null,
    onToggleCompare = null,
    compareIds = [],
  } = $props();

  let scope = $state('collection'); // 'collection' | 'global'
  let platformFocus = $state('all'); // 'all' | 'bangumi' | 'anidb' | 'filmarks'

  let pool = $derived(
    scope === 'global' && globalCatalog?.length > 0 ? globalCatalog : animeList
  );

  let clashes = $derived.by(() => {
    /** @type {Array<{ item: any, diff: number, zWest: number, zEast: number, note: string }>} */
    const rows = [];
    for (const it of pool) {
      const c = it.cultural || {};
      let zW = c.z_west;
      let zE = c.z_east;
      if (zW == null || zE == null) continue;
      if (platformFocus === 'bangumi' && c.bangumi == null) continue;
      if (platformFocus === 'anidb' && c.anidb == null) continue;
      if (platformFocus === 'filmarks' && c.filmarks == null) continue;

      let diff = Number(zE) - Number(zW);
      let note = `Z_Conn − Z_West`;
      if (platformFocus !== 'all' && c.z_scores && c.z_scores[platformFocus] != null && c.z_scores.mal != null) {
        diff = Number(c.z_scores[platformFocus]) - Number(c.z_scores.mal);
        const lbl = platformFocus === 'bangumi' ? 'Bangumi' : platformFocus === 'anidb' ? 'AniDB' : 'Filmarks';
        note = `Z_${lbl} − Z_MAL`;
      }
      rows.push({ item: it, diff, zWest: Number(zW), zEast: Number(zE), note });
    }
    return rows;
  });

  let eastLoved = $derived([...clashes].filter((r) => r.diff > 0.12).sort((a, b) => b.diff - a.diff).slice(0, 18));
  let westLoved = $derived([...clashes].filter((r) => r.diff < -0.12).sort((a, b) => a.diff - b.diff).slice(0, 18));
</script>

<div class="space-y-5">
  <div class="rounded-2xl border border-amber-800/50 bg-gradient-to-r from-amber-950/35 via-slate-900/90 to-indigo-950/35 p-5 shadow-xl">
    <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
      <div>
        <div class="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300 mb-2">
          Восток vs Запад • Главные споры платформ
        </div>
        <h2 class="text-xl font-black text-white tracking-tight">Где знатоки и массовая аудитория расходятся сильнее всего</h2>
        <p class="text-xs text-slate-300 mt-1 max-w-2xl">
          Сравниваем пробит-нормированные оценки <strong class="text-amber-300">Bangumi / AniDB / Filmarks</strong> против <strong class="text-indigo-300">MAL / AniList</strong>. Только реальные наблюдаемые оценки — без синтетической импутации.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 shrink-0">
        <div class="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
          <button
            type="button"
            onclick={() => (scope = 'collection')}
            class="px-2.5 py-1 rounded-md font-semibold cursor-pointer {scope === 'collection' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            Коллекция
          </button>
          <button
            type="button"
            onclick={() => (scope = 'global')}
            class="px-2.5 py-1 rounded-md font-semibold cursor-pointer {scope === 'global' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            Весь каталог ({globalCatalog?.length || pool.length})
          </button>
        </div>

        <select
          aria-label="Сравниваемая платформа"
          bind:value={platformFocus}
          class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-amber-400 focus:outline-none"
        >
          <option value="all">Все знатоки (Conn vs West)</option>
          <option value="bangumi">Bangumi (CN) vs MAL</option>
          <option value="anidb">AniDB vs MAL</option>
          <option value="filmarks">Filmarks (JP) vs MAL</option>
        </select>
      </div>
    </div>

    <div class="mt-3 text-[11px] font-mono text-slate-400">
      Проанализировано пар с обеими группами: <strong class="text-white">{clashes.length}</strong> •
      Знатоки выше: <strong class="text-amber-300">{eastLoved.length}</strong> •
      Запад выше: <strong class="text-indigo-300">{westLoved.length}</strong>
    </div>
  </div>

  {#if clashes.length === 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center text-sm text-slate-400">
      В выбранном срезе недостаточно пар с обеими группами платформ. Переключитесь на «Весь каталог» или выберите «Все знатоки».
    </div>
  {:else}
    <div class="grid grid-cols-1 xl:grid-cols-2 gap-5">
      <!-- Column 1: Loved by Connoisseurs -->
      <section class="space-y-3">
        <h3 class="text-sm font-extrabold uppercase tracking-wider text-amber-300 flex items-center gap-2">
          <span class="h-2.5 w-2.5 rounded-full bg-amber-400"></span>
          Выше у знатоков ({eastLoved.length})
        </h3>
        <div class="space-y-2.5">
          {#each eastLoved as row (row.item.id)}
            {@const it = row.item}
            {@const c = it.cultural || {}}
            <div class="flex gap-3 rounded-2xl border border-amber-800/40 bg-slate-900/80 hover:border-amber-500/60 p-3 transition">
              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(it)}
                class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-lg overflow-hidden"
                aria-label={`Открыть ${it.en}`}
              >
                <img
                  src={it.poster || it.image}
                  alt={it.en}
                  width="56"
                  height="80"
                  loading="lazy"
                  referrerpolicy="no-referrer"
                  onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)}
                  class="w-14 h-20 object-cover rounded-lg border border-slate-700 bg-slate-950"
                />
              </button>
              <div class="flex-1 min-w-0">
                <div class="flex items-start justify-between gap-2">
                  <button
                    type="button"
                    onclick={() => onSelectAnime && onSelectAnime(it)}
                    class="text-left font-bold text-sm text-white hover:text-amber-300 truncate bg-transparent border-0 p-0 cursor-pointer"
                  >
                    {it.en}
                  </button>
                  <span class="shrink-0 rounded bg-amber-500/20 border border-amber-500/40 px-2 py-0.5 text-[11px] font-mono font-bold text-amber-300">
                    +{row.diff.toFixed(2)}σ
                  </span>
                </div>
                {#if it.ru && it.ru !== it.en}
                  <div class="text-[11px] text-slate-400 truncate">{it.ru}</div>
                {/if}
                <div class="mt-2 flex flex-wrap gap-1.5 text-[10px] font-mono">
                  <span class="rounded bg-slate-950 px-1.5 py-0.5 text-slate-300 border border-slate-800">MAL {Number(it.mal_score ?? 0).toFixed(2)}</span>
                  {#if c.bangumi != null}
                    <span class="rounded bg-amber-950/60 px-1.5 py-0.5 text-amber-200 border border-amber-800/50">BGM {Number(c.bangumi).toFixed(2)}</span>
                  {/if}
                  {#if c.anidb != null}
                    <span class="rounded bg-orange-950/60 px-1.5 py-0.5 text-orange-200 border border-orange-800/50">AniDB {Number(c.anidb).toFixed(2)}</span>
                  {/if}
                  {#if c.filmarks != null}
                    <span class="rounded bg-cyan-950/60 px-1.5 py-0.5 text-cyan-200 border border-cyan-800/50">FM {Number(c.filmarks).toFixed(2)}</span>
                  {/if}
                  {#if onToggleCompare}
                    <button
                      type="button"
                      onclick={() => onToggleCompare(it.id)}
                      class="ml-auto rounded border px-1.5 py-0.5 cursor-pointer {compareIds.includes(it.id) ? 'border-indigo-400 bg-indigo-500/30 text-white' : 'border-slate-700 text-slate-400 hover:text-white'}"
                    >
                      1v1
                    </button>
                  {/if}
                </div>
              </div>
            </div>
          {/each}
        </div>
      </section>

      <!-- Column 2: Loved by Western Mass Audience -->
      <section class="space-y-3">
        <h3 class="text-sm font-extrabold uppercase tracking-wider text-indigo-300 flex items-center gap-2">
          <span class="h-2.5 w-2.5 rounded-full bg-indigo-400"></span>
          Выше у Запада / MAL ({westLoved.length})
        </h3>
        <div class="space-y-2.5">
          {#each westLoved as row (row.item.id)}
            {@const it = row.item}
            {@const c = it.cultural || {}}
            <div class="flex gap-3 rounded-2xl border border-indigo-800/40 bg-slate-900/80 hover:border-indigo-500/60 p-3 transition">
              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(it)}
                class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-lg overflow-hidden"
                aria-label={`Открыть ${it.en}`}
              >
                <img
                  src={it.poster || it.image}
                  alt={it.en}
                  width="56"
                  height="80"
                  loading="lazy"
                  referrerpolicy="no-referrer"
                  onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)}
                  class="w-14 h-20 object-cover rounded-lg border border-slate-700 bg-slate-950"
                />
              </button>
              <div class="flex-1 min-w-0">
                <div class="flex items-start justify-between gap-2">
                  <button
                    type="button"
                    onclick={() => onSelectAnime && onSelectAnime(it)}
                    class="text-left font-bold text-sm text-white hover:text-indigo-300 truncate bg-transparent border-0 p-0 cursor-pointer"
                  >
                    {it.en}
                  </button>
                  <span class="shrink-0 rounded bg-indigo-500/20 border border-indigo-500/40 px-2 py-0.5 text-[11px] font-mono font-bold text-indigo-300">
                    {row.diff.toFixed(2)}σ
                  </span>
                </div>
                {#if it.ru && it.ru !== it.en}
                  <div class="text-[11px] text-slate-400 truncate">{it.ru}</div>
                {/if}
                <div class="mt-2 flex flex-wrap gap-1.5 text-[10px] font-mono">
                  <span class="rounded bg-slate-950 px-1.5 py-0.5 text-slate-200 border border-slate-700">MAL {Number(it.mal_score ?? 0).toFixed(2)}</span>
                  {#if c.bangumi != null}
                    <span class="rounded bg-amber-950/60 px-1.5 py-0.5 text-amber-200 border border-amber-800/50">BGM {Number(c.bangumi).toFixed(2)}</span>
                  {/if}
                  {#if c.anidb != null}
                    <span class="rounded bg-orange-950/60 px-1.5 py-0.5 text-orange-200 border border-orange-800/50">AniDB {Number(c.anidb).toFixed(2)}</span>
                  {/if}
                  {#if c.filmarks != null}
                    <span class="rounded bg-cyan-950/60 px-1.5 py-0.5 text-cyan-200 border border-cyan-800/50">FM {Number(c.filmarks).toFixed(2)}</span>
                  {/if}
                  {#if onToggleCompare}
                    <button
                      type="button"
                      onclick={() => onToggleCompare(it.id)}
                      class="ml-auto rounded border px-1.5 py-0.5 cursor-pointer {compareIds.includes(it.id) ? 'border-indigo-400 bg-indigo-500/30 text-white' : 'border-slate-700 text-slate-400 hover:text-white'}"
                    >
                      1v1
                    </button>
                  {/if}
                </div>
              </div>
            </div>
          {/each}
        </div>
      </section>
    </div>
  {/if}
</div>
