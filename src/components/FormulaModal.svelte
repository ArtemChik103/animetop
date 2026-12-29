<script>
  import { FORMULA_SPECS, FORMULA_SPECS_EN, FORMULA_TABS, MODULE_GRID_TABS, MODULE_GRID_TABS_EN } from '../data/formulaSpecs.js';
  import FormulaTabContent from './modal/FormulaTabContent.svelte';
  import { tr } from '../utils/i18n.js';

  let { isOpen = false, lang = 'ru', onClose = () => {} } = $props();
  let activeTab = $state('core');

  const activeSpec = $derived((lang === 'en' ? FORMULA_SPECS_EN : FORMULA_SPECS)[activeTab] || null);
  const activeGrid = $derived((lang === 'en' ? MODULE_GRID_TABS_EN : MODULE_GRID_TABS)[activeTab] || null);

  function handleKeydown(e) {
    if (isOpen && e.key === 'Escape') {
      onClose();
    }
  }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if isOpen}
  <div
    class="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4 md:p-6 bg-black/80 backdrop-blur-md transition-opacity"
    role="dialog"
    aria-modal="true"
  >
    <button
      class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
      onclick={onClose}
      aria-label={lang === 'en' ? 'Close' : 'Закрыть'}
    ></button>

    <div class="relative w-full max-w-4xl max-h-[90vh] flex flex-col rounded-2xl border border-slate-700/80 bg-[#0f172a] shadow-2xl text-slate-200 overflow-hidden">
      <div class="flex items-center justify-between border-b border-slate-800 bg-slate-900/90 px-6 py-4">
        <div class="flex items-center gap-3">
          <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
            </svg>
          </div>
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              {tr(lang, 'formulaTitle')}
              <span class="rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-extrabold text-emerald-300 border border-emerald-500/40">
                Zero-Drift Empirical Core
              </span>
            </h2>
            <p class="text-xs text-slate-400">
              {lang === 'en'
                ? 'ECDF/MAD-Z calibration, franchise funnel, temporal shrinkage, real retention & Out-of-Time validation'
                : 'ECDF/MAD-Z калибровка, воронка франшиз, темпоральное сжатие, реальные статусы и Out-of-Time валидация'}
            </p>
          </div>
        </div>

        <button
          onclick={onClose}
          class="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white transition"
          title={lang === 'en' ? 'Close' : 'Закрыть'}
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <div class="flex flex-wrap border-b border-slate-800 bg-slate-950/60 px-4 sm:px-6 py-2.5 gap-1.5 text-xs font-semibold">
        {#each FORMULA_TABS as tab}
          <button
            type="button"
            onclick={() => activeTab = tab.id}
            class="py-1.5 px-2.5 rounded-lg border transition flex items-center gap-1.5 whitespace-nowrap cursor-pointer {activeTab === tab.id ? tab.activeClass : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/80'}"
          >
            <span>{lang === 'en' ? (tab.labelEn || tab.label) : tab.label}</span>
          </button>
        {/each}
      </div>

      <div class="p-6 overflow-y-auto space-y-5 text-xs text-slate-300 max-h-[calc(90vh-140px)]">
        <FormulaTabContent spec={activeSpec} moduleGrid={activeGrid} />
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 bg-slate-900/90 px-6 py-3.5">
        <div class="text-[11px] text-slate-400 font-mono">
          {lang === 'en'
            ? 'Honest CQI • Empirical Bayes + Exogenous Weights • OOT 2019–2022 → 2026'
            : 'Honest CQI • Empirical Bayes + экзогенные веса • OOT 2019–2022 → 2026'}
        </div>
        <button
          onclick={onClose}
          class="rounded-xl bg-slate-800 hover:bg-slate-700 px-4 py-1.5 text-xs font-bold text-white transition shadow-sm"
        >
          {lang === 'en' ? 'Close' : 'Закрыть'}
        </button>
      </div>
    </div>
  </div>
{/if}
