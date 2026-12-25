<script>
  let { absaSweep = null, shrinkage = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  let wIdx = $state(5); // 0..10 -> wG = 0.0..1.0 (default 0.50)
  let ebK = $state(16); // shrinkage k slider (4..64)

  const sweepRows = $derived(Array.isArray(absaSweep?.sweep) ? absaSweep.sweep : []);
  const activeSweep = $derived(sweepRows[Math.max(0, Math.min(sweepRows.length - 1, wIdx))] || null);
  const base50 = $derived(absaSweep?.baseline_w50 || null);

  // Illustrative retention weight at k for thin (n_eff=4), mid (n_eff=16), and high-evidence (n_eff=64) titles
  const ebThin = $derived((4 / (4 + ebK)) * 100);
  const ebMid = $derived((16 / (16 + ebK)) * 100);
  const ebHigh = $derived((64 / (64 + ebK)) * 100);
  const bestEb = $derived((shrinkage?.methods || []).find((m) => m.id === 'eb_2d_log_neff') || null);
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
      <div class="flex items-center justify-between gap-2">
        <span class="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
          {isEn ? 'EB Shrinkage Strength Simulator (k)' : 'Симулятор силы EB-сжатия (k)'}
        </span>
        <span class="font-mono text-cyan-300">k={ebK}{ebK === 16 ? ' (OOF prod)' : ''}</span>
      </div>
      <label class="block space-y-1">
        <span class="sr-only">Empirical Bayes shrinkage k slider</span>
        <input type="range" min="4" max="64" step="4" bind:value={ebK} class="w-full accent-emerald-400 cursor-pointer" />
        <div class="flex justify-between text-[9px] font-mono text-slate-400">
          <span>k=4 (light)</span><span>k=16 (CV optimal)</span><span>k=64 (heavy)</span>
        </div>
      </label>
      <div class="space-y-1.5 font-mono text-[10px]">
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">Thin (n_eff=4)</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-rose-400" style="width:{ebThin.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{ebThin.toFixed(0)}%</span>
        </div>
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">Mid (n_eff=16)</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-amber-400" style="width:{ebMid.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{ebMid.toFixed(0)}%</span>
        </div>
        <div class="grid grid-cols-12 items-center gap-2">
          <span class="col-span-4 text-slate-400">Rich (n_eff=64)</span>
          <div class="col-span-6 h-2 rounded bg-slate-800 overflow-hidden"><div class="h-full bg-emerald-400" style="width:{ebHigh.toFixed(0)}%"></div></div>
          <span class="col-span-2 text-right text-slate-200">{ebHigh.toFixed(0)}%</span>
        </div>
      </div>
    </div>
  </div>
{/if}
