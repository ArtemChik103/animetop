<script>
  import { pluralizeTitles } from '../utils/formatters.js';

  let {
    manifest = [],
    activeCollectionId = '2026-summer',
    lang = 'ru',
    onSelectCollection = () => {},
    onPrefetchCollection = () => {}
  } = $props();

  let isOpen = $state(false);

  let allTimeColls = $derived.by(() => manifest.filter(c => c.group === 'all_time'));
  let seasons2026 = $derived.by(() => manifest.filter(c => c.group === 'season_2026'));
  let yearsArchive = $derived.by(() => manifest.filter(c => c.group === 'years_archive'));
  let classicEras = $derived.by(() => manifest.filter(c => c.group === 'classic_eras'));
  let themedShelves = $derived.by(() => manifest.filter(c => c.group === 'themed'));

  let activeItem = $derived.by(() => {
    return manifest.find(c => c.id === activeCollectionId) || {
      id: '2026-summer',
      label: 'Лето 2026',
      status_badge: 'Канонический аудит',
      items_count: 50
    };
  });

  function select(id) {
    isOpen = false;
    onSelectCollection(id);
  }

  function handleKeydown(e) {
    if (e.key === 'Escape') {
      isOpen = false;
    }
  }
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="relative inline-block text-left">
  <!-- Trigger Button -->
  <button
    type="button"
    onclick={() => isOpen = !isOpen}
    aria-expanded={isOpen}
    class="flex items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/90 hover:bg-slate-800/90 px-3 py-1.5 text-xs text-slate-200 transition shadow-md group cursor-pointer"
    title={lang === 'en' ? 'Change season or year' : 'Сменить сезон или год'}
  >
    <div class="text-left">
      <div class="flex items-center gap-1.5">
        <span class="font-extrabold text-white group-hover:text-indigo-300 transition">{lang === 'en' ? (activeItem.label_en || activeItem.label) : activeItem.label}</span>
        {#if activeItem.id === '2026-fall'}
          <span class="inline-block h-2 w-2 rounded-full bg-emerald-400" title={lang === 'en' ? 'Airing' : 'Онгоинг'}></span>
        {/if}
      </div>
      <div class="text-[10px] text-slate-400 font-mono whitespace-nowrap">
        {activeItem.items_count} {lang === 'en' ? 'titles' : pluralizeTitles(activeItem.items_count)} • {lang === 'en' ? (activeItem.status_badge_en || activeItem.status_badge) : activeItem.status_badge}
      </div>
    </div>
    <svg class="w-4 h-4 text-slate-400 group-hover:text-white transition ml-1 {isOpen ? 'rotate-180' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
    </svg>
  </button>

  <!-- Dropdown Menu -->
  {#if isOpen}
    <button
      type="button"
      class="fixed inset-0 z-40 w-full h-full cursor-default bg-black/50 backdrop-blur-xs border-0"
      onclick={() => isOpen = false}
      aria-label={lang === 'en' ? 'Close menu' : 'Закрыть меню'}
    ></button>

    <div
      class="absolute left-0 lg:left-auto lg:right-0 mt-2 w-[min(24rem,calc(100vw-1.5rem))] rounded-2xl border border-slate-700/90 bg-[#0c1220] shadow-2xl p-3 z-50 text-slate-200 space-y-3 max-h-[80vh] overflow-y-auto"
      role="menu"
    >
      <!-- Section 1: All-Time Hall of Fame -->
      <div>
        <div class="text-[10px] uppercase font-bold tracking-wider text-amber-400 mb-1.5 px-1">
          {lang === 'en' ? 'Hall of Fame' : 'Зал славы аниме'}
        </div>
        {#each allTimeColls as col (col.id)}
          {@const isActive = col.id === activeCollectionId}
          <button
            type="button"
            onclick={() => select(col.id)}
            onmouseenter={() => onPrefetchCollection(col.id)}
            onfocus={() => onPrefetchCollection(col.id)}
            class="w-full flex items-center justify-between gap-2 p-2.5 rounded-xl border transition text-left cursor-pointer {isActive ? 'bg-amber-500/20 border-amber-500/50 text-amber-200 shadow-md' : 'bg-slate-900/60 border-amber-500/20 hover:bg-slate-800/80 text-slate-200'}"
          >
            <div class="min-w-0">
              <div class="font-bold text-xs text-white flex items-center gap-1.5">
                {lang === 'en' ? (col.label_en || col.label) : col.label}
                <span class="text-[10px] bg-amber-400/20 text-amber-300 font-mono font-bold px-1.5 py-0.5 rounded border border-amber-400/30">
                  {col.items_count} {lang === 'en' ? 'titles' : pluralizeTitles(col.items_count)}
                </span>
              </div>
              <div class="text-[10px] text-slate-400 mt-0.5 truncate" title={col.top_title}>
                #1: {col.top_title} • {lang === 'en' ? 'Avg CQI' : 'Средний CQI'}: {col.avg_cqi}
              </div>
            </div>
            {#if isActive}
              <span class="text-amber-400 font-bold text-xs shrink-0">{lang === 'en' ? 'Active' : 'Выбрано'}</span>
            {/if}
          </button>
        {/each}
      </div>

      <!-- Section 2: 2026 Seasons -->
      <div class="pt-2 border-t border-slate-800">
        <div class="text-[10px] uppercase font-bold tracking-wider text-indigo-400 mb-1.5 px-1">
          {lang === 'en' ? '2026 Seasons' : 'Сезоны 2026 года'}
        </div>
        <div class="grid grid-cols-2 gap-1.5">
          {#each seasons2026 as col (col.id)}
            {@const isActive = col.id === activeCollectionId}
            <button
              type="button"
              onclick={() => select(col.id)}
              onmouseenter={() => onPrefetchCollection(col.id)}
              onfocus={() => onPrefetchCollection(col.id)}
              class="flex flex-col p-2 rounded-xl border transition text-left min-w-0 cursor-pointer {isActive ? 'bg-indigo-600/30 border-indigo-500 text-white shadow-sm' : 'bg-slate-900/60 border-slate-800 hover:bg-slate-800/80 text-slate-300'}"
            >
              <div class="flex items-center justify-between gap-1">
                <span class="font-bold text-xs text-slate-100 truncate">{lang === 'en' ? (col.label_en || col.label) : col.label}</span>
                {#if col.id === '2026-fall'}
                  <span class="text-[10px] bg-emerald-950 text-emerald-400 font-bold px-1 rounded border border-emerald-800/50 shrink-0">{lang === 'en' ? 'Airing' : 'Онгоинг'}</span>
                {:else}
                  <span class="text-[10px] text-slate-500 font-mono shrink-0">{col.items_count}</span>
                {/if}
              </div>
              <div class="text-[10px] text-slate-400 truncate mt-1" title={col.top_title}>#1: {col.top_title}</div>
            </button>
          {/each}
        </div>
      </div>

      <!-- Section 3: Annual Archives (2020-2026) -->
      <div class="pt-2 border-t border-slate-800">
        <div class="text-[10px] uppercase font-bold tracking-wider text-purple-400 mb-1.5 px-1">
          {lang === 'en' ? 'Annual Top (2020–2026)' : 'Годовые топы (2020–2026)'}
        </div>
        <div class="grid grid-cols-3 sm:grid-cols-4 gap-1.5">
          {#each yearsArchive as col (col.id)}
            {@const isActive = col.id === activeCollectionId}
            <button
              type="button"
              onclick={() => select(col.id)}
              onmouseenter={() => onPrefetchCollection(col.id)}
              onfocus={() => onPrefetchCollection(col.id)}
              class="p-1.5 rounded-lg border text-center transition cursor-pointer {isActive ? 'bg-purple-600/30 border-purple-500 text-purple-200 font-bold shadow-sm' : 'bg-slate-900/50 border-slate-800 hover:bg-slate-800 text-slate-300'}"
              title={lang === 'en' ? `Top-${col.items_count} ${col.year} (#1: ${col.top_title})` : `Топ-${col.items_count} ${col.year} года (#1: ${col.top_title})`}
            >
              <div class="text-xs font-bold text-slate-100">{col.year}</div>
              <div class="text-[10px] text-slate-400 font-mono">{lang === 'en' ? `Top-${col.items_count}` : `Топ-${col.items_count}`}</div>
            </button>
          {/each}
        </div>
      </div>
      <!-- Section 4: Classic Eras -->
      {#if classicEras.length > 0}
        <div class="pt-2 border-t border-slate-800">
          <div class="text-[10px] uppercase font-bold tracking-wider text-cyan-400 mb-1.5 px-1">
            {lang === 'en' ? 'Classic Eras' : 'Классические эпохи'}
          </div>
          <div class="grid grid-cols-3 gap-1.5">
            {#each classicEras as col (col.id)}
              {@const isActive = col.id === activeCollectionId}
              <button
                type="button"
                onclick={() => select(col.id)}
                onmouseenter={() => onPrefetchCollection(col.id)}
                onfocus={() => onPrefetchCollection(col.id)}
                class="p-1.5 rounded-lg border text-center transition cursor-pointer {isActive ? 'bg-cyan-600/30 border-cyan-500 text-cyan-200 font-bold shadow-sm' : 'bg-slate-900/50 border-slate-800 hover:bg-slate-800 text-slate-300'}"
                title="{lang === 'en' ? (col.label_en || col.label) : col.label} (#1: {col.top_title})"
              >
                <div class="text-[11px] font-bold text-slate-100 leading-tight">{col.year}</div>
                <div class="text-[10px] text-slate-400 font-mono">{lang === 'en' ? `Top-${col.items_count}` : `Топ-${col.items_count}`}</div>
              </button>
            {/each}
          </div>
        </div>
      {/if}
      <!-- Section 5: Themed Shelves -->
      {#if themedShelves.length > 0}
        <div class="pt-2 border-t border-slate-800">
          <div class="text-[10px] uppercase font-bold tracking-wider text-emerald-400 mb-1.5 px-1">
            {lang === 'en' ? 'Themed Shelves' : 'Тематические полки'}
          </div>
          <div class="grid grid-cols-3 gap-1.5">
            {#each themedShelves as col (col.id)}
              {@const isActive = col.id === activeCollectionId}
              <button
                type="button"
                onclick={() => select(col.id)}
                onmouseenter={() => onPrefetchCollection(col.id)}
                onfocus={() => onPrefetchCollection(col.id)}
                class="p-1.5 rounded-lg border text-center transition cursor-pointer {isActive ? 'bg-emerald-600/30 border-emerald-500 text-emerald-200 font-bold shadow-sm' : 'bg-slate-900/50 border-slate-800 hover:bg-slate-800 text-slate-300'}"
                title="{lang === 'en' ? (col.label_en || col.label) : col.label} (#1: {col.top_title})"
              >
                <div class="text-[10px] font-bold text-slate-100 leading-tight truncate">{(lang === 'en' ? (col.label_en || col.label) : col.label).replace(/^(?:Топ-\d+|Top-\d+)\s+/i, '')}</div>
                <div class="text-[10px] text-slate-400 font-mono">{lang === 'en' ? `Top-${col.items_count}` : `Топ-${col.items_count}`}</div>
              </button>
            {/each}
          </div>
        </div>
      {/if}
    </div>
  {/if}
</div>
