<script>
  let { absaSweep = null, shrinkage = null, kSweep = [], lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  let wIdx = $state(5); // 0..10 -> wG = 0.0..1.0 (default 0.50)
  let ebMode = $state('eb'); // 'flat' | 'eb'
  let ebK = $state(3.0); // eb_log_members exponent (0.0 = flat, 3.0 = v1.28 prod)

  const sweepRows = $derived(Array.isArray(absaSweep?.sweep) ? absaSweep.sweep : []);
  const activeSweep = $derived(sweepRows[Math.max(0, Math.min(sweepRows.length - 1, wIdx))] || null);
  const base50 = $derived(absaSweep?.baseline_w50 || null);

  /** @param {number} m */
  function logMemW(m, k) {
    if (k <= 0) return 100;
    const b = Math.max(0, Math.min(1, (Math.log10(Math.max(1000, m)) - 4.0) / 1.6));
    return Math.pow(b, k) * 100;
  }
  const activeK = $derived(ebMode === 'flat' ? 0 : ebK);
  const activeKRow = $derived(
    Array.isArray(kSweep) && kSweep.length
      ? kSweep.reduce((best, r) => (Math.abs(Number(r.k) - activeK) < Math.abs(Number(best.k) - activeK) ? r : best), kSweep[0])
      : null
  );
  const w50k = $derived(logMemW(50000, activeK));
  const w150k = $derived(logMemW(150000, activeK));
  const w250k = $derived(logMemW(250000, activeK));
  const w400k = $derived(logMemW(400000, activeK));
  const bestEb = $derived((shrinkage?.methods || []).find((m) => m.id === 'eb_log_members') || null);
</script>

{#if activeSweep || bestEb}
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-3 pt-2">
    {#if activeSweep}
      <div class="rounded-xl border border-indigo-700/40 bg-slate-950/85 p-3.5 space-y-2.5 text-[11px]">
        <div class="flex items-center justify-between gap-2">
          <span class="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
            {isEn ? 'Interactive ABSA Weight Explorer' : 'Живой регулятор весов ABSA'}
          </span>
          <span class="font-mono text-amber-300">wG={Number(activeSweep.w_gemini).toFixed(1)} / wQ={Number(activeSweep.w_qwen).toFixed(1)}</span>
        </div>
        <label class="block space-y-1">
          <span class="sr-only">Gemini weight slider</span>
          <input type="range" min="0" max={Math.max(0, sweepRows.length - 1)} step="1" bind:value={wIdx} class="w-full accent-indigo-400 cursor-pointer" />
          <div class="flex justify-between text-[9px] font-mono text-slate-400">
            <span>0.0 Qwen</span><span>0.5 Balanced (Prod)</span><span>1.0 Gemini</span>
          </div>
        </label>
        <div class="grid grid-cols-3 gap-2 font-mono text-center">
          <div class="rounded-lg bg-slate-900 border border-slate-800 p-2">
            <div class="text-[9px] text-slate-400">ρ(rev_adj)</div>
            <div class="text-emerald-300 font-bold">{activeSweep.rho_rev_adj}</div>
          </div>
          <div class="rounded-lg bg-slate-900 border border-slate-800 p-2">
            <div class="text-[9px] text-slate-400">ρ(z_east)</div>
            <div class="text-sky-300 font-bold">{activeSweep.rho_z_east}</div>
          </div>
          <div class="rounded-lg bg-slate-900 border border-slate-800 p-2">
            <div class="text-[9px] text-slate-400">MAL leak</div>
            <div class="{base50 && activeSweep.rho_mal_leakage > base50.rho_mal_leakage + 0.025 ? 'text-rose-400' : 'text-amber-300'} font-bold">{activeSweep.rho_mal_leakage}</div>
          </div>
        </div>
      </div>
    {/if}

    <div class="rounded-xl border border-emerald-700/40 bg-slate-950/85 p-3.5 space-y-2.5 text-[11px]">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
          {isEn ? 'Flat rev_adj vs EB Shrinkage (eb_log_members)' : 'Плоский rev_adj ↔ EB-сжатие (eb_log_members)'}
        </span>
        <div class="flex gap-1 text-[10px] font-mono">
          <button type="button" onclick={() => { ebMode = 'flat'; }} class="rounded px-2 py-0.5 border cursor-pointer {ebMode === 'flat' ? 'border-amber-500 bg-amber-500/20 text-amber-200 font-bold' : 'border-slate-700 bg-slate-900 text-slate-400'}">Flat</button>
          <button type="button" onclick={() => { ebMode = 'eb'; ebK = 3.0; }} class="rounded px-2 py-0.5 border cursor-pointer {ebMode === 'eb' ? 'border-emerald-500 bg-emerald-500/20 text-emerald-200 font-bold' : 'border-slate-700 bg-slate-900 text-slate-400'}">EB (v1.28)</button>
        </div>
      </div>
      {#if ebMode === 'eb'}
        <label class="block space-y-1">
          <span class="sr-only">Empirical Bayes shrinkage exponent k slider</span>
          <input type="range" min="0.5" max="4.0" step="0.5" bind:value={ebK} class="w-full accent-emerald-400 cursor-pointer" />
          <div class="flex justify-between text-[9px] font-mono text-slate-400">
            <span>k=0.5 (light)</span><span>k={ebK.toFixed(1)}{ebK === 3.0 ? ' (prod)' : ''}</span><span>k=4.0 (heavy)</span>
          </div>
        </label>
      {/if}
      <div class="space-y-1.5 font-mono text-[10px]">
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">50K members</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-rose-400" style="width:{w50k.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{w50k.toFixed(0)}%</span>
        </div>
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">150K members</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-amber-400" style="width:{w150k.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{w150k.toFixed(0)}%</span>
        </div>
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">250K members</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-cyan-400" style="width:{w250k.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{w250k.toFixed(0)}%</span>
        </div>
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">≥400K members</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-emerald-400" style="width:{w400k.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{w400k.toFixed(0)}%</span>
        </div>
      </div>
      {#if activeKRow}
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-1.5 font-mono text-[9.5px] text-center pt-1">
          <div class="rounded bg-slate-900 border border-slate-800 p-1.5">
            <div class="text-slate-400">East Δρ</div>
            <div class="{Number(activeKRow.east_delta_all) >= 0 ? 'text-emerald-300' : 'text-rose-400'} font-bold">{Number(activeKRow.east_delta_all) >= 0 ? '+' : ''}{Number(activeKRow.east_delta_all).toFixed(4)}</div>
          </div>
          <div class="rounded bg-slate-900 border border-slate-800 p-1.5">
            <div class="text-slate-400">3/3 East</div>
            <div class="text-cyan-300 font-bold">{Number(activeKRow.east_delta_e3) >= 0 ? '+' : ''}{Number(activeKRow.east_delta_e3).toFixed(4)}</div>
          </div>
          <div class="rounded bg-slate-900 border border-slate-800 p-1.5">
            <div class="text-slate-400">Surv mal+rev</div>
            <div class="text-indigo-300 font-bold">{Number(activeKRow.surv_mal_plus_rev).toFixed(4)}</div>
          </div>
          <div class="rounded bg-slate-900 border border-slate-800 p-1.5">
            <div class="text-slate-400">w&lt;1%</div>
            <div class="text-amber-300 font-bold">{Number(activeKRow.zero_clamped_pct).toFixed(1)}%</div>
          </div>
        </div>
      {:else if bestEb}
        <div class="text-[10px] font-mono text-slate-400 pt-0.5">
          {ebMode === 'eb'
            ? `EB vs Flat: Δρ=${bestEb.vs_flat_rev.delta_rho >= 0 ? '+' : ''}${bestEb.vs_flat_rev.delta_rho.toFixed(4)} (P=${bestEb.vs_flat_rev.p_gt_zero.toFixed(3)})`
            : `Flat vs West: Δρ=${shrinkage?.flat_baseline?.delta_rho >= 0 ? '+' : ''}${Number(shrinkage?.flat_baseline?.delta_rho ?? 0).toFixed(4)}`}
        </div>
      {/if}
    </div>
  </div>
{/if}
