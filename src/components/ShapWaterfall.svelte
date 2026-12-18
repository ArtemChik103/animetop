<script>
  let { shapData = null, title = "" } = $props();

  let steps = $derived(shapData?.waterfall_steps || []);
  let baseValue = $derived(shapData?.base_value || 7.50);
  let finalCqi = $derived(shapData?.final_cqi || 7.50);

  function getStepColor(type) {
    if (type === 'base') return 'bg-slate-500 text-slate-100 border-slate-400';
    if (type === 'positive') return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/50';
    if (type === 'negative') return 'bg-rose-500/20 text-rose-300 border-rose-500/50';
    return 'bg-indigo-500 text-white border-indigo-400 font-bold';
  }

  function getBarWidth(impact) {
    const absVal = Math.abs(impact);
    return Math.min(100, Math.max(8, absVal * 35));
  }
</script>

<div class="rounded-xl border border-slate-800 bg-slate-900/80 p-5 shadow-xl backdrop-blur-sm">
 <div class="mb-4 flex items-center justify-between border-b border-slate-800/80 pb-3">
 <div>
 <h3 class="text-base font-bold text-white flex items-center gap-2">
 <span class="inline-block w-2.5 h-2.5 rounded-full bg-indigo-400"></span>
        SHAP / Waterfall-декомпозиция CQI
 </h3>
 <p class="text-xs text-slate-400 mt-0.5">
        Аддитивный вклад факторов в итоговый индекс качества
 </p>
 </div>
 <div class="text-right">
 <div class="text-xs text-slate-400">Итоговый CQI</div>
 <div class="text-lg font-black text-indigo-400">{finalCqi.toFixed(3)}</div>
 </div>
 </div>

  {#if steps.length === 0}
 <div class="py-6 text-center text-xs text-slate-500">
      Данные декомпозиции SHAP недоступны
 </div>
  {:else}
 <div class="space-y-2.5">
      {#each steps as step, idx}
 <div class="group relative rounded-lg border border-slate-800/60 bg-slate-950/40 p-2.5 transition hover:border-slate-700 hover:bg-slate-950/80">
 <div class="flex items-center justify-between text-xs">
 <div class="flex items-center gap-2 max-w-[65%]">
 <span class="font-mono text-[10px] text-slate-500 w-4 text-right">#{idx + 1}</span>
 <span class="font-medium text-slate-200 truncate">{step.feature}</span>
 </div>
 <div class="flex items-center gap-3">
 <span class="font-mono font-bold text-xs {step.type === 'positive' ? 'text-emerald-400' : step.type === 'negative' ? 'text-rose-400' : step.type === 'total' ? 'text-indigo-300' : 'text-slate-300'}">
                {step.type === 'base' || step.type === 'total' ? '' : (step.impact >= 0 ? '+' : '')}{step.impact.toFixed(3)}
 </span>
 <span class="inline-block w-14 text-right font-mono text-[11px] text-slate-400 bg-slate-800/50 px-1.5 py-0.5 rounded">
                = {step.running_total.toFixed(3)}
 </span>
 </div>
 </div>

 <!-- Micro visual bar -->
 <div class="mt-2 h-1.5 w-full rounded-full bg-slate-800/60 overflow-hidden flex">
            {#if step.type === 'base'}
 <div class="h-full bg-slate-500 rounded-full" style="width: 75%"></div>
            {:else if step.type === 'positive'}
 <div class="h-full bg-emerald-500 rounded-full ml-auto" style="width: {getBarWidth(step.impact)}%"></div>
            {:else if step.type === 'negative'}
 <div class="h-full bg-rose-500 rounded-full mr-auto" style="width: {getBarWidth(step.impact)}%"></div>
            {:else}
 <div class="h-full bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full" style="width: 100%"></div>
            {/if}
 </div>

 <div class="mt-1.5 text-[11px] text-slate-400 group-hover:text-slate-300">
            {step.description}
 </div>
 </div>
      {/each}
 </div>
  {/if}
</div>
