<script>
  import { hasCustomWeights } from '../utils/customPreset.js';

  let {
    lang = 'ru',
    searchQuery = '',
    useGlobalSearch = false,
    manifestCount = 0,
    globalCatalogCount = 0,
    customWeights = null,
    isPersonalized = false,
    onToggleGlobalSearch = () => {},
    onResetCustomWeights = () => {},
    onResetPersonalized = () => {},
  } = $props();
</script>

{#if searchQuery.trim().length >= 2 || useGlobalSearch}
  <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-3.5 py-2 text-xs">
    <span class="text-slate-300">
      {useGlobalSearch
        ? (lang === 'en'
          ? `Global catalog across all ${manifestCount || 38} collections (${globalCatalogCount} unique titles)`
          : `Глобальный каталог по всем ${manifestCount || 38} коллекциям (${globalCatalogCount} уникальных тайтлов)`)
        : (lang === 'en' ? 'Searching current collection only.' : 'Поиск выполняется только по текущей коллекции.')}
    </span>
    <button
      type="button"
      onclick={() => onToggleGlobalSearch()}
      class="rounded-lg border px-2.5 py-1 text-[11px] font-semibold cursor-pointer transition {useGlobalSearch ? 'border-emerald-500/60 bg-emerald-950/60 text-emerald-300' : 'border-indigo-500/50 bg-indigo-950/50 text-indigo-300'}"
    >
      {useGlobalSearch
        ? (lang === 'en' ? 'Back to collection' : 'Вернуться к коллекции')
        : (lang === 'en' ? 'Search all years' : 'Искать по всем годам')}
    </button>
  </div>
{/if}

{#if hasCustomWeights(customWeights) && customWeights}
  <div class="rounded-2xl border border-amber-600/50 bg-amber-950/40 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
    <span class="text-amber-200 font-medium font-mono">
      {lang === 'en'
        ? `What-If custom weights: reviews ${customWeights.wRev.toFixed(2)}× • curation ${customWeights.wCur.toFixed(2)}× • sequel funnel ${Math.round(customWeights.wSeq * 100)}%`
        : `Кастомные веса What-If: рецензии ${customWeights.wRev.toFixed(2)}× • кураторство ${customWeights.wCur.toFixed(2)}× • воронка сиквелов ${Math.round(customWeights.wSeq * 100)}%`}
    </span>
    <button
      type="button"
      onclick={() => onResetCustomWeights()}
      class="rounded-lg border border-amber-500/50 bg-amber-900/60 hover:bg-amber-800 px-3 py-1 text-[11px] font-semibold text-white transition cursor-pointer"
    >
      {lang === 'en' ? 'Reset to preset' : 'Сбросить к пресету'}
    </button>
  </div>
{/if}

{#if isPersonalized}
  <div class="rounded-2xl border border-indigo-600/50 bg-indigo-950/40 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
    <span class="text-indigo-200 font-medium">
      {lang === 'en'
        ? 'Personalized ranking active based on taste quiz (Thompson Sampling).'
        : 'Активна персональная сортировка по результатам квиза вкусов (Thompson Sampling).'}
    </span>
    <button
      type="button"
      onclick={() => onResetPersonalized()}
      class="rounded-lg border border-indigo-500/50 bg-indigo-900/60 hover:bg-indigo-800 px-3 py-1 text-[11px] font-semibold text-white transition cursor-pointer"
    >
      {lang === 'en' ? 'Restore Honest CQI order' : 'Вернуть порядок Honest CQI'}
    </button>
  </div>
{/if}
