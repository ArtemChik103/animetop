<script>
  import remakes from '../../public/data/remake_comparison_audit.json';

  let { lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '' : '/ru');
  let mode = $state('all'); // 'all' | 'remake_cqi' | 'orig_cqi' | 'split'
  let sortBy = $state('d_cqi'); // 'd_cqi' | 'd_mal' | 'gap'

  const filtered = $derived.by(() => {
    const base = (remakes.pairs || []).filter((p) => {
      if (mode === 'remake_cqi') return p.d_cqi > 0;
      if (mode === 'orig_cqi') return p.d_cqi < 0;
      if (mode === 'split') return Math.sign(p.d_cqi) !== Math.sign(p.d_mal);
      return true;
    });
    return [...base].sort((a, b) => {
      if (sortBy === 'd_mal') return b.d_mal - a.d_mal;
      if (sortBy === 'gap') return Math.abs(b.d_mal - b.d_cqi) - Math.abs(a.d_mal - a.d_cqi);
      return b.d_cqi - a.d_cqi;
    });
  });
</script>

<div class="space-y-2.5">
  <div class="flex flex-wrap items-center justify-between gap-2 text-[10.5px]">
    <div class="flex flex-wrap gap-1.5">
      {#each [
        ['all', isEn ? `All (${remakes.n_pairs})` : `Все (${remakes.n_pairs})`],
        ['remake_cqi', isEn ? 'Remake > Orig' : 'Ремейк выше'],
        ['orig_cqi', isEn ? 'Orig > Remake' : 'Оригинал выше'],
        ['split', isEn ? 'MAL ≠ CQI' : 'MAL ≠ CQI'],
      ] as [key, lbl] (key)}
        <button
          type="button"
          onclick={() => { mode = key; }}
          class={`rounded-lg border px-2 py-1 font-semibold cursor-pointer transition ${mode === key ? 'border-indigo-400 bg-indigo-950/70 text-indigo-100' : 'border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-500'}`}
        >
          {lbl}
        </button>
      {/each}
    </div>
    <select
      aria-label={isEn ? 'Sort remakes' : 'Сортировка ремейков'}
      bind:value={sortBy}
      class="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[10.5px] text-slate-200"
    >
      <option value="d_cqi">{isEn ? 'Sort: ΔCQI' : 'Сорт.: ΔCQI'}</option>
      <option value="d_mal">{isEn ? 'Sort: ΔMAL' : 'Сорт.: ΔMAL'}</option>
      <option value="gap">{isEn ? 'Sort: |ΔMAL − ΔCQI|' : 'Сорт.: |ΔMAL − ΔCQI|'}</option>
    </select>
  </div>

  <div class="space-y-1 max-h-60 overflow-y-auto pr-1 font-mono text-[10.5px]">
    {#each filtered as p (p.orig_id + '-' + p.remake_id)}
      <a
        href={`${basePrefix}${lp}/versus/?a=${encodeURIComponent(p.orig_id)}&b=${encodeURIComponent(p.remake_id)}`}
        class="flex items-center justify-between gap-2 rounded-lg border border-slate-800/80 bg-slate-900/60 hover:border-indigo-500/50 px-2.5 py-1.5 transition"
      >
        <span class="text-slate-200 truncate font-sans font-semibold">{p.franchise} <span class="font-mono text-slate-400 font-normal">({p.orig_year}→{p.remake_year})</span></span>
        <span class="shrink-0 flex items-center gap-2">
          <span class={p.d_cqi >= 0 ? 'text-emerald-300' : 'text-rose-300'}>CQI {p.d_cqi >= 0 ? '+' : ''}{p.d_cqi.toFixed(2)}</span>
          <span class="text-slate-400">MAL {p.d_mal >= 0 ? '+' : ''}{p.d_mal.toFixed(2)}</span>
          <span class="text-indigo-300">⚔</span>
        </span>
      </a>
    {/each}
  </div>
</div>
