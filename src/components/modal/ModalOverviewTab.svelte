<script>
  import ShapWaterfall from '../ShapWaterfall.svelte';
  let { anime } = $props();
</script>

<div class="space-y-6">
  <ShapWaterfall shapData={anime.shap} title={anime.en} />

  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div class="rounded-xl border border-emerald-900/40 bg-emerald-950/20 p-4">
      <div class="text-xs font-bold uppercase tracking-wider text-emerald-400 mb-2">
        Сильные стороны (Критики)
      </div>
      <ul class="space-y-1.5 text-xs text-slate-300">
        {#each (anime.pros || ['Высокий режиссерский уровень', 'Сбалансированный темп']) as pro}
          <li class="flex items-start gap-2">
            <span class="text-emerald-400 mt-0.5">•</span>
            <span>{pro}</span>
          </li>
        {/each}
      </ul>
    </div>

    <div class="rounded-xl border border-rose-900/40 bg-rose-950/20 p-4">
      <div class="text-xs font-bold uppercase tracking-wider text-rose-400 mb-2">
        Замеченные недостатки
      </div>
      <ul class="space-y-1.5 text-xs text-slate-300">
        {#each (anime.cons || ['Нишевая специфика жанра']) as con}
          <li class="flex items-start gap-2">
            <span class="text-rose-400 mt-0.5">•</span>
            <span>{con}</span>
          </li>
        {/each}
      </ul>
    </div>
  </div>
</div>
