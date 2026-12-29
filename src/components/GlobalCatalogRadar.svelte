<script>
  import { tr } from '../utils/i18n.js';

  let {
    winterRadar = [],
    showRadar = $bindable(false),
    archiveProgress = { seen: 0, total: 0, pct: 0 },
    eraProgress = [],
    showEraBars = $bindable(false),
    sharedPickIds = $bindable(null),
    watchedOnlyUnseen = $bindable(false),
    lang = 'ru',
    basePrefix = '',
    pickToast = '',
    onExportBackup = () => {},
    onImportBackup = () => {},
    onChecklistPng = () => {},
    onShareTop10 = () => {},
  } = $props();
</script>

<!-- Progress & Share Bar -->
<div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-xs">
  <div class="flex items-center gap-3 min-w-0 flex-1">
    <span class="font-semibold text-slate-300 shrink-0">{tr(lang, 'checklistProgress')}:</span>
    <div class="flex-1 max-w-xs h-2 rounded-full bg-slate-800 overflow-hidden">
      <div class="h-full bg-gradient-to-r from-indigo-500 to-emerald-400" style={`width:${archiveProgress.pct}%`}></div>
    </div>
    <span class="font-mono text-emerald-300 shrink-0">{archiveProgress.seen}/{archiveProgress.total} ({archiveProgress.pct}%)</span>
  </div>
  <div class="flex flex-wrap items-center gap-2">
    {#if sharedPickIds}
      <button type="button" onclick={() => (sharedPickIds = null)} class="rounded-lg border border-amber-500/50 bg-amber-950/60 px-2.5 py-1 text-[11px] text-amber-200 cursor-pointer">
        {lang === 'en' ? 'Clear shared pick' : 'Сбросить подборку друга'} ({sharedPickIds.size})
      </button>
    {/if}
    <button type="button" onclick={() => (watchedOnlyUnseen = !watchedOnlyUnseen)} class="rounded-lg border px-2.5 py-1 text-[11px] cursor-pointer {watchedOnlyUnseen ? 'border-emerald-500 bg-emerald-600/25 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">
      {lang === 'en' ? 'Unwatched only' : 'Только непросмотренные'}
    </button>
    <button type="button" onclick={() => (showEraBars = !showEraBars)} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 cursor-pointer">
      {showEraBars ? (lang === 'en' ? 'Hide eras' : 'Скрыть эпохи') : (lang === 'en' ? 'By era' : 'По эпохам')}
    </button>
    <button type="button" onclick={() => onExportBackup()} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 cursor-pointer">
      {tr(lang, 'backupExport')}
    </button>
    <label class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 cursor-pointer">
      {tr(lang, 'backupImport')}
      <input type="file" accept=".json,application/json" onchange={(e) => onImportBackup(e)} class="sr-only" />
    </label>
    <button type="button" onclick={() => onChecklistPng()} class="rounded-lg border border-emerald-500/50 bg-emerald-950/60 hover:bg-emerald-900/60 px-2.5 py-1 text-[11px] font-semibold text-emerald-200 cursor-pointer">
      {lang === 'en' ? 'Checklist PNG' : 'Чеклист PNG'}
    </button>
    <button type="button" onclick={() => onShareTop10()} class="rounded-lg border border-indigo-500/50 bg-indigo-950/60 hover:bg-indigo-900/60 px-2.5 py-1 text-[11px] font-semibold text-indigo-200 cursor-pointer">
      {pickToast || tr(lang, 'shareSelection')}
    </button>
  </div>
</div>
{#if showEraBars && eraProgress.length > 0}
  <div class="rounded-2xl border border-slate-800 bg-slate-900/75 p-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-[11px]">
    <div class="col-span-full text-[10px] font-bold uppercase tracking-wider text-slate-400">{tr(lang, 'progressByEra')}</div>
    {#each eraProgress as ep (ep.id)}
      <div class="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 space-y-1.5">
        <div class="flex items-center justify-between font-mono">
          <span class="text-slate-200 font-semibold truncate">{lang === 'en' ? ep.en : ep.ru}</span>
          <span class="text-emerald-300 shrink-0">{ep.seen}/{ep.total}</span>
        </div>
        <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
          <div class="h-full bg-emerald-400" style={`width:${ep.pct}%`}></div>
        </div>
      </div>
    {/each}
  </div>
{/if}

<!-- Winter 2027 Pre-Season Hype & Staff Radar -->
{#if winterRadar.length > 0}
  <div class="rounded-2xl border border-cyan-500/40 bg-gradient-to-r from-cyan-950/40 via-slate-900/85 to-indigo-950/40 p-4 shadow-xl space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <div class="text-sm font-black text-white">{tr(lang, 'winterRadarTitle')}</div>
        <div class="text-[11px] text-slate-400">{tr(lang, 'winterRadarDesc')}</div>
      </div>
      <button
        type="button"
        onclick={() => (showRadar = !showRadar)}
        class="rounded-xl border border-cyan-400/50 bg-cyan-600/25 hover:bg-cyan-600/40 px-3.5 py-1.5 text-xs font-bold text-cyan-100 cursor-pointer transition"
      >
        {showRadar ? tr(lang, 'hideRadar') : `${tr(lang, 'showRadar')} (${winterRadar.length})`}
      </button>
    </div>
    {#if showRadar}
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5 pt-2 border-t border-slate-800/80">
        {#each winterRadar.slice(0, 16) as wr (wr.anilist_id)}
          <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3 space-y-1.5">
            <div class="flex items-center justify-between gap-1 text-[10px] font-mono">
              <span class={wr.risk_tag === 'sequel_safe' ? 'text-emerald-300' : wr.risk_tag === 'pedigree_high' ? 'text-cyan-300' : wr.risk_tag === 'hype_unproven' ? 'text-rose-300' : 'text-slate-400'}>
                {wr.risk_tag.replace('_', ' ')}
              </span>
              {#if wr.expectation_index != null}
                <span class="font-bold text-amber-300">Exp {Number(wr.expectation_index).toFixed(2)}</span>
              {/if}
            </div>
            <div class="text-xs font-bold text-white line-clamp-2">{wr.en}</div>
            <div class="text-[10px] text-slate-400 truncate">{wr.studio}{wr.studio_avg_cqi ? ` (${wr.studio_avg_cqi.toFixed(2)})` : ''}</div>
            {#if wr.prequel}
              <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${wr.prequel.mal_id}/`} class="block text-[10px] text-indigo-300 hover:underline truncate">
                ↳ {wr.prequel.en} (CQI {wr.prequel.cqi_rank.toFixed(2)})
              </a>
            {/if}
            {#if wr.matched_creators?.length}
              <div class="text-[10px] text-slate-400 truncate">Staff: {wr.matched_creators.map((c) => `${c.name} (${c.avg_cqi})`).join(', ')}</div>
            {/if}
          </div>
        {/each}
      </div>
    {/if}
  </div>
{/if}
