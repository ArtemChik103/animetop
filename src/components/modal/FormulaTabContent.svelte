<script>
  let { spec = null, moduleGrid = null } = $props();
</script>

{#if spec}
  <div class="rounded-xl border border-emerald-500/50 bg-gradient-to-br from-emerald-950/80 via-slate-900 to-teal-950/60 p-5 space-y-5">
    <div class="flex items-center justify-between gap-4 border-b border-emerald-700/40 pb-3">
      <div>
        <h3 class="text-base font-black text-emerald-300 flex flex-wrap items-center gap-2">
          <span class="rounded bg-emerald-500/20 text-emerald-300 px-2 py-0.5 text-xs font-bold border border-emerald-400/50">
            {spec.badge}
          </span>
          {spec.title}
        </h3>
        <p class="text-xs text-slate-300 mt-1">{spec.summary}</p>
      </div>
      {#if spec.metaLines?.length}
        <div class="hidden sm:block shrink-0 text-right font-mono text-[11px] text-emerald-300">
          {#each spec.metaLines as line}
            <div>{line}</div>
          {/each}
        </div>
      {/if}
    </div>

    <div class="rounded-lg bg-slate-950/90 border border-emerald-600/50 p-4 space-y-2.5">
      <div class="text-[11px] font-bold text-emerald-300 uppercase tracking-wider">
        {spec.formulaTitle}
      </div>
      <div class="font-mono text-[11px] text-emerald-200/90 bg-slate-900 p-3 rounded border border-slate-800 leading-relaxed overflow-x-auto space-y-1">
        {#each spec.formulas as formula}
          <div>{formula}</div>
        {/each}
      </div>
      {#if spec.notes?.length}
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[10px] font-mono text-slate-400">
          {#each spec.notes as note}
            <div>• {note}</div>
          {/each}
        </div>
      {/if}
    </div>

    {#if spec.cards?.length}
      <div class="rounded-lg bg-teal-950/40 border border-teal-700/50 p-4 space-y-2.5">
        <div class="text-xs font-bold text-teal-300">{spec.cardsTitle}</div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-[11px] text-slate-300">
          {#each spec.cards as card}
            <div class="bg-slate-900/80 p-2.5 rounded border border-slate-800">
              <strong class={card.color}>{card.title}:</strong> {card.body}
            </div>
          {/each}
        </div>
      </div>
    {/if}
  </div>
{:else if moduleGrid}
  <div class="rounded-xl border border-indigo-700/60 bg-gradient-to-br from-slate-900 via-slate-900 to-indigo-950/40 p-5 space-y-5">
    <div class="flex items-center justify-between border-b border-slate-800 pb-3">
      <div>
        <h3 class="text-base font-black text-indigo-300 flex flex-wrap items-center gap-2">
          <span class="rounded bg-indigo-500/20 text-indigo-300 px-2 py-0.5 text-xs font-bold border border-indigo-500/40">
            {moduleGrid.badge}
          </span>
          {moduleGrid.title}
        </h3>
        <p class="text-xs text-slate-300 mt-1">{moduleGrid.summary}</p>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      {#each moduleGrid.items as item}
        <div class="rounded-lg bg-slate-950/75 border border-slate-800 p-4 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <span class="font-bold text-white text-xs">{item.title}</span>
            <span class="font-mono text-[10px] text-indigo-300 bg-indigo-950/60 px-1.5 py-0.5 rounded border border-indigo-800/40">
              {item.tag}
            </span>
          </div>
          <p class="text-slate-400 text-[11px] leading-relaxed">{item.desc}</p>
          <div class="rounded bg-slate-900 p-2 font-mono text-[11px] text-cyan-200 border border-slate-800/80 overflow-x-auto">
            {item.formula}
          </div>
        </div>
      {/each}
    </div>
  </div>
{/if}
