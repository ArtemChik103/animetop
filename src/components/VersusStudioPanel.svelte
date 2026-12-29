<script>
  let {
    stAObj = null,
    stBObj = null,
    studioProfiles = [],
    studioA = $bindable('Kyoto Animation'),
    studioB = $bindable('Madhouse'),
    dims = [],
    lang = 'ru',
    basePrefix = '',
  } = $props();
</script>

{#if stAObj && stBObj}
  <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
    {#each [
      { slot: 'a', st: stAObj, color: 'border-amber-500/40' },
      { slot: 'b', st: stBObj, color: 'border-cyan-500/40' },
    ] as s (s.slot)}
      <div class="rounded-2xl border {s.color} bg-slate-900/90 p-5 space-y-4 shadow-xl">
        <select
          aria-label={`Select studio ${s.slot.toUpperCase()}`}
          value={s.st.name}
          onchange={(e) => {
            if (s.slot === 'a') studioA = e.currentTarget.value;
            else studioB = e.currentTarget.value;
          }}
          class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
        >
          {#each studioProfiles as sp (sp.name)}
            <option value={sp.name}>{sp.name} ({sp.count} titles • avg {sp.avgCqi.toFixed(2)})</option>
          {/each}
        </select>
        <div class="grid grid-cols-3 gap-2 font-mono text-center">
          <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5">
            <div class="text-[10px] text-slate-400 font-sans uppercase">Avg CQI</div>
            <div class="text-lg font-black text-emerald-400">{s.st.avgCqi.toFixed(2)}</div>
          </div>
          <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5">
            <div class="text-[10px] text-slate-400 font-sans uppercase">Δ vs MAL</div>
            <div class="text-lg font-black {s.st.avgDelta >= 0 ? 'text-emerald-300' : 'text-rose-400'}">{s.st.avgDelta >= 0 ? '+' : ''}{s.st.avgDelta.toFixed(2)}</div>
          </div>
          <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5">
            <div class="text-[10px] text-slate-400 font-sans uppercase">≥ 8.5</div>
            <div class="text-lg font-black text-amber-300">{s.st.masterPct}%</div>
          </div>
        </div>
        <div class="space-y-1.5 text-xs">
          <div class="text-[10px] font-bold uppercase text-slate-400">{lang === 'en' ? 'Top Archived Titles' : 'Лучшие тайтлы в архиве'}</div>
          {#each s.st.best as bt (bt.mal_id || bt.id)}
            <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${bt.mal_id || bt.id}/`} class="flex justify-between rounded-lg bg-slate-950/70 hover:bg-slate-800 px-2.5 py-1.5">
              <span class="truncate text-slate-200">{bt.en}</span>
              <span class="font-mono text-emerald-400 ml-2 shrink-0">{Number(bt.cqi_rank ?? 0).toFixed(2)}</span>
            </a>
          {/each}
        </div>
      </div>
    {/each}
  </div>
  <div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 space-y-3 shadow-xl">
    <h2 class="text-sm font-black uppercase tracking-wider text-slate-300 text-center">
      {lang === 'en' ? '5D Studio Fingerprint' : '5D-почерк студий'}
    </h2>
    {#each dims as [k, lblEn, lblRu]}
      {@const va = stAObj.aspects[k]}
      {@const vb = stBObj.aspects[k]}
      <div class="grid grid-cols-12 items-center gap-2 text-xs font-mono">
        <div class="col-span-2 text-right font-bold {va != null && (vb == null || va > vb) ? 'text-amber-300' : 'text-slate-400'}">{va != null ? va.toFixed(2) : '—'}</div>
        <div class="col-span-3 h-2.5 rounded-full bg-slate-800 overflow-hidden flex justify-end">
          {#if va != null}<div class="h-full bg-amber-500 rounded-full" style={`width:${Math.min(100, va * 10)}%`}></div>{/if}
        </div>
        <div class="col-span-2 text-center font-sans text-[11px] text-slate-300 font-semibold">{lang === 'en' ? lblEn : lblRu}</div>
        <div class="col-span-3 h-2.5 rounded-full bg-slate-800 overflow-hidden">
          {#if vb != null}<div class="h-full bg-cyan-500 rounded-full" style={`width:${Math.min(100, vb * 10)}%`}></div>{/if}
        </div>
        <div class="col-span-2 font-bold {vb != null && (va == null || vb > va) ? 'text-cyan-300' : 'text-slate-400'}">{vb != null ? vb.toFixed(2) : '—'}</div>
      </div>
    {/each}
  </div>
{/if}
