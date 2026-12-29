<script>
  import ResearchExportBar from './ResearchExportBar.svelte';
  let { report = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');
  let activeDim = $state('by_east_platforms');
  let minN = $state(25);

  const dims = $derived([
    { id: 'by_east_platforms', label: isEn ? 'East platforms (1–3)' : 'Вост. платформ (1–3)' },
    { id: 'by_confidence', label: isEn ? 'Confidence tier' : 'Уверенность данных' },
    { id: 'by_era', label: isEn ? 'Release era' : 'Эпоха релиза' },
    { id: 'by_members', label: isEn ? 'Audience size' : 'Размер аудитории' },
    { id: 'by_east_votes', label: isEn ? 'East vote volume' : 'Объём вост. голосов' },
    { id: 'by_review_signal', label: isEn ? 'Review depth' : 'Глубина рецензий' },
  ]);

  let rows = $derived.by(() => {
    const arr = (report && Array.isArray(report[activeDim])) ? report[activeDim] : [];
    return arr.filter((r) => Number(r.n || 0) >= minN);
  });
</script>

{#if report}
  <section id="signal-dilution" class="rounded-2xl border border-cyan-800/50 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div class="space-y-1 max-w-3xl">
        <h2 class="text-base sm:text-lg font-black text-cyan-300">
          {isEn
            ? `Where Does the West+Rev Signal Dilute? (N = ${report.total_holdout_n})`
            : `Где размывается сигнал West+Rev? (N = ${report.total_holdout_n})`}
        </h2>
        <p class="text-xs text-slate-400">
          {isEn
            ? 'Zero-leakage paired bootstrap Δρ = ρ(West + rev_adj, East) − ρ(West, East) sliced by data density, era, and audience size.'
            : 'Честная проверка без утечки Востока: Δρ = ρ(West + rev_adj, East) − ρ(West, East) с 2000× bootstrap ДИ в разрезе плотности данных, эпох и аудитории.'}
        </p>
      </div>
      <ResearchExportBar dataset={rows} filename={`animetop_signal_dilution_${activeDim}`} label={isEn ? 'Slice' : 'Срез'} {lang} />
    </div>

    <div class="flex flex-wrap items-center gap-2 text-xs">
      {#each dims as d (d.id)}
        <button
          type="button"
          onclick={() => (activeDim = d.id)}
          class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer transition {activeDim === d.id ? 'border-cyan-400 bg-cyan-600/25 text-cyan-100' : 'border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-500'}"
        >
          {d.label}
        </button>
      {/each}
      <label class="ml-auto inline-flex items-center gap-2 font-mono text-[11px] text-slate-300">
        <span>min n: <strong class="text-white">{minN}</strong></span>
        <input type="range" min="15" max="150" step="5" bind:value={minN} class="accent-cyan-400 w-24" />
      </label>
    </div>

    <div class="space-y-3">
      {#each rows as r (r.label)}
        {@const dVal = Number(r.delta_rho ?? 0)}
        {@const lo = r.ci95_low != null ? Number(r.ci95_low) : dVal}
        {@const hi = r.ci95_high != null ? Number(r.ci95_high) : dVal}
        {@const minX = -0.10}
        {@const maxX = 0.14}
        {@const toPct = (v) => Math.max(0, Math.min(100, ((v - minX) / (maxX - minX)) * 100))}
        <div class="space-y-1">
          <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span class="font-semibold text-slate-100">{r.label} <span class="font-mono text-[10px] text-slate-400">(n={r.n})</span></span>
            <span class="font-mono {r.sig95 ? 'text-emerald-300 font-bold' : dVal >= 0 ? 'text-cyan-300' : 'text-rose-300'}">
              {dVal >= 0 ? '+' : ''}{dVal.toFixed(4)}
              {#if r.ci95_low != null && r.ci95_high != null}
                [{lo.toFixed(3)}, {hi.toFixed(3)}] • P(&gt;0)={Number(r.p_gt_zero).toFixed(3)}
              {/if}
              {#if r.sig95}<span class="ml-1 rounded bg-emerald-500/20 border border-emerald-500/40 px-1 text-[10px]">p&lt;0.05</span>{/if}
            </span>
          </div>
          <div class="relative h-5 rounded bg-slate-950 border border-slate-800">
            <div class="absolute top-0 bottom-0 w-px bg-slate-500" style={`left:${toPct(0)}%`}></div>
            {#if r.ci95_low != null && r.ci95_high != null}
              <div
                class="absolute top-2 h-1 rounded-full {r.sig95 ? 'bg-emerald-400' : dVal >= 0 ? 'bg-cyan-400' : 'bg-rose-400'}"
                style={`left:${toPct(lo)}%;width:${Math.max(0.8, toPct(hi) - toPct(lo))}%`}
              ></div>
            {/if}
            <div
              class="absolute top-1 w-3 h-3 rounded-full -ml-1.5 border border-slate-950 {r.sig95 ? 'bg-emerald-300' : dVal >= 0 ? 'bg-cyan-300' : 'bg-rose-300'}"
              style={`left:${toPct(dVal)}%`}
            ></div>
          </div>
        </div>
      {/each}
    </div>
  </section>
{/if}
