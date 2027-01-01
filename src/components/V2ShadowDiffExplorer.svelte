<script>
  import v2diff from '../../public/data/v2_shadow_catalog_diff.json';

  let { lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '' : '/ru');
  let mode = $state('half_under_6'); // 'half_under_6' | 'ramp_4_7' | 'half_plus_plat'
  const active = $derived(/** @type {any} */ (v2diff.variants)[mode] || v2diff.variants.half_under_6);
  const LABELS = $derived(
    isEn
      ? [
          ['half_under_6', 'v2: half <6y ★'],
          ['ramp_4_7', 'v2: ramp 4–7y'],
          ['half_plus_plat', 'v2: half + plat 0.5×'],
        ]
      : [
          ['half_under_6', 'v2: half <6 лет ★'],
          ['ramp_4_7', 'v2: ramp 4–7 лет'],
          ['half_plus_plat', 'v2: half + платф. 0.5×'],
        ]
  );
</script>

<div class="space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div class="flex flex-wrap gap-1.5" role="group" aria-label={isEn ? 'Select v2.0 shadow formula' : 'Выбор shadow-формулы v2.0'}>
      {#each LABELS as [k, lbl] (k)}
        <button
          type="button"
          aria-pressed={mode === k}
          onclick={() => { mode = k; }}
          class={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold cursor-pointer transition ${mode === k ? 'border-emerald-400 bg-emerald-950/60 text-emerald-100' : 'border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-500'}`}
        >
          {lbl}
        </button>
      {/each}
    </div>
    <span class="text-[11px] font-mono text-amber-300">
      {isEn ? 'Shadow-only • v1.x formula frozen' : 'Только shadow • формула v1.x заморожена'}
    </span>
  </div>

  <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[11px]">
    <div class="rounded-lg border border-slate-800 bg-slate-900/80 p-2.5">
      <div class="font-sans text-[10px] text-slate-400">ρ vs v1.x</div>
      <div class="text-base font-black text-emerald-300">{active.spearman_vs_v1.toFixed(5)}</div>
    </div>
    <div class="rounded-lg border border-slate-800 bg-slate-900/80 p-2.5">
      <div class="font-sans text-[10px] text-slate-400">Top-100 churn</div>
      <div class="text-base font-black text-cyan-300">{active.top100_churn}</div>
    </div>
    <div class="rounded-lg border border-slate-800 bg-slate-900/80 p-2.5">
      <div class="font-sans text-[10px] text-slate-400">Δρ 3–5y</div>
      <div class="text-base font-black text-emerald-300">{active.delta_rho_east_3_5y >= 0 ? '+' : ''}{active.delta_rho_east_3_5y.toFixed(4)}</div>
    </div>
    <div class="rounded-lg border border-slate-800 bg-slate-900/80 p-2.5">
      <div class="font-sans text-[10px] text-slate-400">Δρ Overall</div>
      <div class="text-base font-black text-slate-200">{active.delta_rho_east_overall >= 0 ? '+' : ''}{active.delta_rho_east_overall.toFixed(4)}</div>
    </div>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-[10.5px] font-mono">
    <div class="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
      <div class="font-sans text-[10px] font-bold uppercase text-emerald-300">{isEn ? 'Top Risers vs v1.x' : 'Главный рост vs v1.x'}</div>
      {#each active.top_risers.slice(0, 6) as r (r.id)}
        <a href={`${basePrefix}${lp}/anime/${encodeURIComponent(r.id)}/`} class="flex items-center justify-between gap-2 hover:text-emerald-200">
          <span class="font-sans text-slate-200 truncate">{r.en} ({r.year})</span>
          <span class="text-emerald-300 shrink-0">{r.diff >= 0 ? '+' : ''}{r.diff.toFixed(3)} ({r.rank_shift >= 0 ? '+' : ''}{r.rank_shift})</span>
        </a>
      {/each}
    </div>
    <div class="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
      <div class="font-sans text-[10px] font-bold uppercase text-rose-300">{isEn ? 'Top Fallers vs v1.x' : 'Главное снижение vs v1.x'}</div>
      {#each active.top_fallers.slice(0, 6) as r (r.id)}
        <a href={`${basePrefix}${lp}/anime/${encodeURIComponent(r.id)}/`} class="flex items-center justify-between gap-2 hover:text-rose-200">
          <span class="font-sans text-slate-200 truncate">{r.en} ({r.year})</span>
          <span class="text-rose-300 shrink-0">{r.diff >= 0 ? '+' : ''}{r.diff.toFixed(3)} ({r.rank_shift >= 0 ? '+' : ''}{r.rank_shift})</span>
        </a>
      {/each}
    </div>
  </div>
</div>
