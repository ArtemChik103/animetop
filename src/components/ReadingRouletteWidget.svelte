<script>
  import { onMount } from 'svelte';
  import { handleImageError } from '../utils/imageFallback.js';
  import { loadReadingLite } from '../utils/readingLiteLoader.js';

  let { items = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let loadedItems = $state(/** @type {any[]} */ ([]));
  const activeItems = $derived(Array.isArray(items) && items.length ? items : loadedItems);

  onMount(async () => {
    if (!Array.isArray(items) || !items.length) {
      loadedItems = await loadReadingLite(basePrefix);
    }
  });

  let format = $state('all'); // 'all' | 'manga' | 'light_novel' | 'manhwa' | 'manhua' | 'web_novel'
  let statusPref = $state('all'); // 'all' | 'FINISHED' | 'RELEASING'
  let unadaptedOnly = $state(true);
  let seed = $state(0);

  const pool = $derived.by(() => {
    return activeItems.filter((it) => {
      if (unadaptedOnly && it.anime_adaptation) return false;
      if (format !== 'all' && it.reading_category !== format) return false;
      if (statusPref !== 'all' && it.status !== statusPref) return false;
      return Number(it.cqi_rank ?? 0) > 0;
    });
  });

  const picks = $derived.by(() => {
    if (!pool.length) return [];
    const sorted = [...pool].sort((a, b) => Number(b.cqi_rank ?? 0) - Number(a.cqi_rank ?? 0));
    const topSlice = sorted.slice(0, Math.min(40, sorted.length));
    const chosen = [];
    const used = new Set();
    let s = (seed * 2654435761 + 1013904223) >>> 0;
    while (chosen.length < 3 && chosen.length < topSlice.length) {
      s = (s * 1664525 + 1013904223) >>> 0;
      const idx = s % topSlice.length;
      const cand = topSlice[idx];
      if (!used.has(cand.id)) {
        used.add(cand.id);
        chosen.push(cand);
      }
    }
    return chosen;
  });
</script>

<section id="reading-roulette" class="rounded-3xl border border-amber-500/35 bg-gradient-to-r from-amber-950/25 via-slate-900/90 to-fuchsia-950/25 p-5 sm:p-6 shadow-xl space-y-4">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div>
      <div class="text-[10px] font-bold uppercase tracking-wider text-amber-300">
        {isEn ? '3-Click Discovery' : 'Подбор за 3 клика'}
      </div>
      <h2 class="text-lg font-black text-white">
        {isEn ? `What to Read Next? (${pool.length} matching)` : `Что почитать? (${pool.length} подходящих)`}
      </h2>
    </div>
    <button
      type="button"
      onclick={() => (seed += 1)}
      class="rounded-xl border border-amber-400/50 bg-amber-600/25 hover:bg-amber-600/40 px-3.5 py-2 text-xs font-bold text-amber-100 cursor-pointer transition"
    >
      {isEn ? 'Spin Again ↻' : 'Крутить ещё ↻'}
    </button>
  </div>

  <div class="flex flex-wrap items-center gap-2 text-xs">
    <select aria-label="Reading format" bind:value={format} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200">
      <option value="all">{isEn ? 'All formats' : 'Все форматы'}</option>
      <option value="manga">Manga (JP)</option>
      <option value="light_novel">Light Novel (JP)</option>
      <option value="manhwa">Manhwa (KR)</option>
      <option value="manhua">Manhua (CN)</option>
      <option value="web_novel">Web Novel</option>
    </select>
    <select aria-label="Release status" bind:value={statusPref} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200">
      <option value="all">{isEn ? 'Any status' : 'Любой статус'}</option>
      <option value="FINISHED">{isEn ? 'Finished' : 'Завершено'}</option>
      <option value="RELEASING">{isEn ? 'Ongoing' : 'Выходит'}</option>
    </select>
    <label class="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200 cursor-pointer">
      <input type="checkbox" bind:checked={unadaptedOnly} class="accent-amber-400" />
      <span>{isEn ? 'Unadapted only (no anime)' : 'Без аниме-экранизации'}</span>
    </label>
  </div>

  {#if picks.length}
    <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
      {#each picks as p (p.id)}
        <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/${p.id}/`} class="flex gap-3 rounded-2xl border border-slate-800 bg-slate-950/85 hover:border-amber-400/50 p-3 transition">
          <img
            src={p.poster ? `${basePrefix}${p.poster}` : ''}
            alt={p.en}
            width="56"
            height="82"
            loading="lazy"
            onerror={(e) => handleImageError(e, p.en)}
            class="w-14 h-20 rounded-lg object-cover shrink-0 bg-slate-800"
          />
          <div class="min-w-0 space-y-1">
            <div class="flex items-center gap-1.5 text-[10px] font-mono">
              <span class="rounded bg-amber-950/60 border border-amber-700/40 px-1.5 py-0.5 text-amber-200">{p.reading_category}</span>
              <span class="font-bold text-emerald-300">CQI {Number(p.cqi_rank ?? 0).toFixed(2)}</span>
            </div>
            <div class="text-xs font-bold text-white line-clamp-2">{isEn ? p.en : (p.ru || p.en)}</div>
            {#if p.why_loved_en || p.why_loved}
              <p class="text-[10px] text-slate-400 line-clamp-2">{isEn ? (p.why_loved_en || p.why_loved) : (p.why_loved || p.why_loved_en)}</p>
            {/if}
          </div>
        </a>
      {/each}
    </div>
  {:else}
    <p class="text-xs text-slate-400">{isEn ? 'No titles match this combination.' : 'Нет тайтлов под выбранные фильтры.'}</p>
  {/if}
</section>
