<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { formatReleaseType } from '../utils/formatters.js';
  import { downloadComparePng } from '../utils/exportCard.js';
  import { tr } from '../utils/i18n.js';

  let { animeList = [], globalCatalog = [], compareIds = [], lang = 'en', onChangeCompare = null, onClose = null, onShareCompare = null } = $props();
  const isEn = $derived(lang === 'en');
  let includeRevAdj = $state(true);
  const effScore = (item, key = 'cqi_rank') => {
    const base = Number(item?.[key] ?? item?.cqi ?? 0);
    if (includeRevAdj) return base;
    const ra = Number(item?.rev_adj ?? 0);
    return Number.isFinite(ra) ? Math.max(1, Math.min(10, base - ra)) : base;
  };

  let poolList = $derived(globalCatalog?.length > animeList.length ? globalCatalog : animeList);
  let animeA = $derived(poolList.find(a => String(a.id) === String(compareIds[0])) || animeList[0] || poolList[0]);
  let animeB = $derived(poolList.find(a => String(a.id) === String(compareIds[1])) || animeList[1] || poolList[1] || animeA);

  function getWinner(valA, valB, higherIsBetter = true) {
    if (valA === undefined || valA === null || valB === undefined || valB === null) return 0;
    if (valA === valB) return 0;
    if (higherIsBetter) return valA > valB ? 1 : 2;
    return valA < valB ? 1 : 2;
  }

  function getAspectScore(anime, key) {
    const val = anime?.aspects?.[key];
    if (val === undefined || val === null) return null;
    const score = typeof val === 'object' ? val?.score : val;
    if (score === undefined || score === null || Number.isNaN(Number(score))) return null;
    return Number(score);
  }

  const ASPECT_ROWS = $derived(isEn ? [
    { key: 'plot', label: 'Plot' },
    { key: 'animation', label: 'Animation' },
    { key: 'sound', label: 'Sound' },
    { key: 'characters', label: 'Characters' },
    { key: 'pacing', label: 'Pacing' },
  ] : [
    { key: 'plot', label: 'Сюжет' },
    { key: 'animation', label: 'Анимация' },
    { key: 'sound', label: 'Звук' },
    { key: 'characters', label: 'Персонажи' },
    { key: 'pacing', label: 'Темп' },
  ]);

  function handleSelectSlot(idx, event) {
    const rawVal = event.currentTarget.value;
    const match = poolList.find(a => String(a.id) === String(rawVal));
    if (match && onChangeCompare) {
      onChangeCompare(idx, match.id);
    }
  }

  function handleKeydown(e) {
    if (e.key === 'Escape') {
      onClose?.();
    }
  }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if animeA && animeB}
  <div class="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-950/80 backdrop-blur-md overflow-y-auto">
    <button
      type="button"
      class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
      onclick={() => onClose?.()}
      aria-label="Закрыть сравнение"
    ></button>
    <div
      role="dialog"
      aria-modal="true"
      class="relative w-full max-w-4xl max-h-[90vh] overflow-y-auto rounded-3xl border border-slate-700 bg-slate-900 shadow-2xl text-slate-100 flex flex-col p-5 sm:p-8"
    >
      <!-- Action buttons -->
      <div class="absolute top-4 right-14 z-10 flex items-center gap-1.5">
        <button
          type="button"
          onclick={() => downloadComparePng(animeA, animeB)}
          class="rounded-full border border-emerald-600/50 bg-emerald-950/80 px-3 py-1.5 text-[11px] font-semibold text-emerald-200 hover:bg-emerald-900 cursor-pointer transition"
          title="Скачать карточку сравнения 1v1 в PNG (1200×630)"
        >
          PNG
        </button>
        {#if onShareCompare}
          <button
            type="button"
            onclick={onShareCompare}
            class="rounded-full border border-indigo-600/50 bg-indigo-950/80 px-3 py-1.5 text-[11px] font-semibold text-indigo-200 hover:bg-indigo-900 cursor-pointer transition"
            title={isEn ? 'Copy 1v1 comparison link' : 'Скопировать ссылку на сравнение 1v1'}
          >
            {isEn ? 'Copy link' : 'Ссылка 1v1'}
          </button>
        {/if}
      </div>
      <button
        type="button"
        onclick={onClose}
        aria-label="Закрыть"
        class="absolute top-4 right-4 z-10 flex h-9 w-9 items-center justify-center rounded-full bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition cursor-pointer"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
      </button>

      <div class="text-center mb-6 pr-8 sm:pr-0">
        <h2 class="text-xl sm:text-2xl font-black text-white">{tr(lang, 'compareTitle')}</h2>
        <p class="text-xs text-slate-400 mt-1">{tr(lang, 'compareSubtitle')}</p>
        <div class="mt-2.5">
          <button
            type="button"
            aria-pressed={!includeRevAdj}
            onclick={() => (includeRevAdj = !includeRevAdj)}
            class="rounded-lg border px-2.5 py-1 text-[11px] font-mono font-semibold transition cursor-pointer {!includeRevAdj ? 'border-amber-500/70 bg-amber-500/20 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
          >
            {includeRevAdj ? 'rev_adj: ON' : 'rev_adj: OFF'}
          </button>
        </div>
      </div>

      <!-- Side-by-side Header with quick selectors -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 pb-6 border-b border-slate-800">
        <!-- Anime A -->
        <div class="space-y-3 rounded-2xl border border-indigo-500/20 bg-slate-950/50 p-3.5">
          {#if onChangeCompare && animeList.length > 1}
            <select
              aria-label="Выбрать первый тайтл для сравнения"
              value={String(animeA.id)}
              onchange={(e) => handleSelectSlot(0, e)}
              class="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
            >
              {#each poolList as item}
                <option value={String(item.id)}>#{item.global_rank || item.rank} {item.en}{item.year ? ` (${item.year})` : ''}</option>
              {/each}
            </select>
          {/if}
          <div class="flex items-start gap-3.5 text-left">
            <img src={animeA.poster || animeA.image} alt={animeA.en} class="h-28 w-20 shrink-0 rounded-xl object-cover border border-slate-700 shadow-md bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, animeA.en, animeA.primary_genre, animeA.studio)} />
            <div class="min-w-0 flex-1">
              <span class="rounded bg-indigo-500/20 text-indigo-300 text-xs font-mono font-bold px-2 py-0.5 border border-indigo-500/30">#{animeA.rank ?? animeA.global_rank ?? '—'}</span>
              <h3 class="text-sm sm:text-base font-bold text-white mt-1.5 line-clamp-2">{animeA.en}</h3>
              <div class="text-xs text-slate-400 mt-0.5 truncate">{animeA.studio} • {formatReleaseType(animeA.format_type || animeA.category, lang)}</div>
            </div>
          </div>
        </div>

        <!-- Anime B -->
        <div class="space-y-3 rounded-2xl border border-purple-500/20 bg-slate-950/50 p-3.5">
          {#if onChangeCompare && animeList.length > 1}
            <select
              aria-label="Выбрать второй тайтл для сравнения"
              value={String(animeB.id)}
              onchange={(e) => handleSelectSlot(1, e)}
              class="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 focus:border-purple-500 focus:outline-none"
            >
              {#each poolList as item}
                <option value={String(item.id)}>#{item.global_rank || item.rank} {item.en}{item.year ? ` (${item.year})` : ''}</option>
              {/each}
            </select>
          {/if}
          <div class="flex items-start gap-3.5 text-left">
            <img src={animeB.poster || animeB.image} alt={animeB.en} class="h-28 w-20 shrink-0 rounded-xl object-cover border border-slate-700 shadow-md bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, animeB.en, animeB.primary_genre, animeB.studio)} />
            <div class="min-w-0 flex-1">
              <span class="rounded bg-purple-500/20 text-purple-300 text-xs font-mono font-bold px-2 py-0.5 border border-purple-500/30">#{animeB.rank ?? animeB.global_rank ?? '—'}</span>
              <h3 class="text-sm sm:text-base font-bold text-white mt-1.5 line-clamp-2">{animeB.en}</h3>
              <div class="text-xs text-slate-400 mt-0.5 truncate">{animeB.studio} • {formatReleaseType(animeB.format_type || animeB.category, lang)}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Metrics Comparison Table -->
      <div class="mt-5 space-y-2.5">
        <!-- Honest CQI -->
        <div class="grid grid-cols-5 items-center rounded-xl bg-slate-950/60 p-3 border border-slate-800">
          <div class="col-span-2 text-left font-mono text-base font-black {getWinner(effScore(animeA, 'cqi'), effScore(animeB, 'cqi'), true) === 1 ? 'text-emerald-400' : 'text-slate-300'}">
            {effScore(animeA, 'cqi').toFixed(2)}
          </div>
          <div class="col-span-1 text-center text-xs font-bold uppercase tracking-wider text-slate-400">
            {includeRevAdj ? 'Honest CQI' : 'CQI (no rev)'}
          </div>
          <div class="col-span-2 text-right font-mono text-base font-black {getWinner(effScore(animeA, 'cqi'), effScore(animeB, 'cqi'), true) === 2 ? 'text-emerald-400' : 'text-slate-300'}">
            {effScore(animeB, 'cqi').toFixed(2)}
          </div>
        </div>

        <!-- MAL Score -->
        <div class="grid grid-cols-5 items-center rounded-xl bg-slate-950/60 p-3 border border-slate-800">
          <div class="col-span-2 text-left font-mono font-bold {getWinner(animeA.mal_score, animeB.mal_score, true) === 1 ? 'text-emerald-400' : 'text-slate-300'}">
            {animeA.mal_score?.toFixed(2)}
          </div>
          <div class="col-span-1 text-center text-xs font-semibold text-slate-400">
            MAL Рейтинг
          </div>
          <div class="col-span-2 text-right font-mono font-bold {getWinner(animeA.mal_score, animeB.mal_score, true) === 2 ? 'text-emerald-400' : 'text-slate-300'}">
            {animeB.mal_score?.toFixed(2)}
          </div>
        </div>

        <!-- Retention Rate -->
        <div class="grid grid-cols-5 items-center rounded-xl bg-slate-950/60 p-3 border border-slate-800">
          <div class="col-span-2 text-left font-mono font-bold {getWinner(animeA.retention?.retention_rate ?? null, animeB.retention?.retention_rate ?? null, true) === 1 ? 'text-emerald-400' : 'text-slate-300'}">
            {animeA.retention?.retention_rate != null ? `${animeA.retention.retention_rate}%` : '—'}
          </div>
          <div class="col-span-1 text-center text-xs font-semibold text-slate-400">
            {isEn ? 'Retention' : 'Удержание'}
          </div>
          <div class="col-span-2 text-right font-mono font-bold {getWinner(animeA.retention?.retention_rate ?? null, animeB.retention?.retention_rate ?? null, true) === 2 ? 'text-emerald-400' : 'text-slate-300'}">
            {animeB.retention?.retention_rate != null ? `${animeB.retention.retention_rate}%` : '—'}
          </div>
        </div>

        <!-- Cultural CRI -->
        <div class="grid grid-cols-5 items-center rounded-xl bg-slate-950/60 p-3 border border-slate-800">
          <div class="col-span-2 text-left font-mono font-bold {getWinner(animeA.cultural?.cri ?? null, animeB.cultural?.cri ?? null, true) === 1 ? 'text-emerald-400' : 'text-slate-300'}">
            {animeA.cultural?.cri != null ? Number(animeA.cultural.cri).toFixed(2) : '—'}
          </div>
          <div class="col-span-1 text-center text-xs font-semibold text-slate-400">
            {isEn ? 'CRI Resonance' : 'Резонанс CRI'}
          </div>
          <div class="col-span-2 text-right font-mono font-bold {getWinner(animeA.cultural?.cri || 1.0, animeB.cultural?.cri || 1.0, true) === 2 ? 'text-emerald-400' : 'text-slate-300'}">
            {(animeB.cultural?.cri || 1.0).toFixed(2)}
          </div>
        </div>

        <!-- Temporal Rank Score & Age -->
        <div class="grid grid-cols-5 items-center rounded-xl bg-slate-950/60 p-3 border border-slate-800">
          <div class="col-span-2 text-left font-mono font-bold {getWinner(effScore(animeA), effScore(animeB), true) === 1 ? 'text-emerald-400' : 'text-slate-300'}">
            {effScore(animeA).toFixed(2)}
            {#if animeA.age_months != null}
              <span class="text-[10px] text-slate-500 font-normal">({animeA.age_months.toFixed(0)} м.)</span>
            {/if}
          </div>
          <div class="col-span-1 text-center text-xs font-semibold text-slate-400">
            {isEn ? 'CQI Rank' : 'Ранг CQI'}
          </div>
          <div class="col-span-2 text-right font-mono font-bold {getWinner(effScore(animeA), effScore(animeB), true) === 2 ? 'text-emerald-400' : 'text-slate-300'}">
            {#if animeB.age_months != null}
              <span class="text-[10px] text-slate-500 font-normal">({animeB.age_months.toFixed(0)} м.)</span>
            {/if}
            {effScore(animeB).toFixed(2)}
          </div>
        </div>

        <!-- 5-Axis Aspects Head-to-Head -->
        <div class="pt-3 mt-2 border-t border-slate-800 space-y-2">
          <div class="text-[11px] font-bold uppercase tracking-wider text-slate-400 text-center">
            Сравнение 5 аспектов качества
          </div>
          {#each ASPECT_ROWS as asp}
            {@const va = getAspectScore(animeA, asp.key)}
            {@const vb = getAspectScore(animeB, asp.key)}
            {@const win = getWinner(va, vb, true)}
            <div class="grid grid-cols-5 items-center gap-2 rounded-lg bg-slate-950/40 px-3 py-2 border border-slate-800/70 text-xs">
              <div class="col-span-2 flex items-center gap-2">
                <span class="font-mono font-bold w-8 {win === 1 ? 'text-emerald-400' : va === null ? 'text-slate-500' : 'text-slate-300'}">{va !== null ? va.toFixed(1) : 'Н/Д'}</span>
                <div class="flex-1 h-1.5 rounded-full bg-slate-800 overflow-hidden flex justify-end">
                  <div class="h-full rounded-full {win === 1 ? 'bg-emerald-500' : 'bg-indigo-500/70'}" style="width: {va !== null ? va * 10 : 0}%"></div>
                </div>
              </div>
              <div class="col-span-1 text-center text-[11px] font-semibold text-slate-400">{asp.label}</div>
              <div class="col-span-2 flex items-center gap-2">
                <div class="flex-1 h-1.5 rounded-full bg-slate-800 overflow-hidden">
                  <div class="h-full rounded-full {win === 2 ? 'bg-emerald-500' : 'bg-purple-500/70'}" style="width: {vb !== null ? vb * 10 : 0}%"></div>
                </div>
                <span class="font-mono font-bold w-8 text-right {win === 2 ? 'text-emerald-400' : vb === null ? 'text-slate-500' : 'text-slate-300'}">{vb !== null ? vb.toFixed(1) : 'Н/Д'}</span>
              </div>
            </div>
          {/each}
        </div>
      </div>
    </div>
  </div>
{/if}
