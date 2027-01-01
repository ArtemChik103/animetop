<script>
  import { parseMalXmlExport, parseShikimoriRatesJson } from '../utils/watchlist.js';
  import { computeMalShelfAudit } from '../utils/malShelfAudit.js';
  import { downloadShelfAuditCardPng } from '../utils/exportCard.js';

  let { pool = [], entries = {}, lang = 'en', onImported = () => {} } = $props();
  const isEn = $derived(lang === 'en');
  let msg = $state('');
  let err = $state('');

  const audit = $derived.by(() => computeMalShelfAudit(pool, entries, 6));

  /** @param {Event} e */
  function onFile(e) {
    err = '';
    msg = '';
    const input = /** @type {HTMLInputElement} */ (e.currentTarget);
    const f = input?.files?.[0];
    if (!f) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const text = String(reader.result || '');
        const isJson = f.name.toLowerCase().endsWith('.json') || text.trim().startsWith('[');
        const parsed = isJson ? parseShikimoriRatesJson(text) : parseMalXmlExport(text);
        if (!parsed.count) {
          err = isEn ? 'No entries found in file.' : 'В файле не найдено записей.';
          return;
        }
        onImported(parsed);
        msg = isEn ? `Loaded ${parsed.count} titles (100% local).` : `Загружено ${parsed.count} тайтлов (100% локально).`;
      } catch (ex) {
        err = ex?.message || (isEn ? 'Failed to parse export file.' : 'Ошибка разбора файла.');
      }
    };
    reader.readAsText(f, 'utf-8');
    input.value = '';
  }

  function exportPng() {
    if (!audit) return;
    downloadShelfAuditCardPng(audit, isEn ? 'en' : 'ru');
    msg = isEn ? 'Shelf Audit PNG (1200×630) saved!' : 'PNG-карточка аудита полки (1200×630) скачана!';
  }
</script>

<section id="mal-shelf-audit" class="rounded-2xl border border-indigo-500/40 bg-slate-900/90 p-5 space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div>
      <div class="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
        {isEn ? 'Browser-Local Audit • Zero Upload' : 'Локальный аудит • Без загрузки на сервер'}
      </div>
      <h2 class="text-sm font-black text-white">
        {isEn ? 'Audit My MAL XML / Shikimori Shelf' : 'Аудит моей полки MAL XML / Shikimori'}
      </h2>
    </div>
    <div class="flex flex-wrap items-center gap-2 text-xs">
      <label class="rounded-xl border border-indigo-500/60 bg-indigo-950/60 hover:bg-indigo-900/60 px-3 py-1.5 font-bold text-indigo-100 cursor-pointer">
        {isEn ? 'Upload MAL XML / JSON' : 'Загрузить MAL XML / JSON'}
        <input type="file" accept=".xml,text/xml,.json,application/json" onchange={onFile} class="sr-only" />
      </label>
      {#if audit}
        <button type="button" onclick={exportPng} class="rounded-xl border border-emerald-500/60 bg-emerald-950/50 hover:bg-emerald-900/60 px-3 py-1.5 font-bold text-emerald-100 cursor-pointer">
          {isEn ? 'Audit PNG 1200×630' : 'PNG аудита 1200×630'}
        </button>
      {/if}
    </div>
  </div>

  {#if msg}<div class="text-xs font-mono text-emerald-300">{msg}</div>{/if}
  {#if err}<div class="text-xs font-mono text-rose-400">{err}</div>{/if}

  {#if audit}
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[11px]">
      <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
        <div class="font-sans text-[10px] text-slate-400">{isEn ? 'Watched' : 'Просмотрено'}</div>
        <div class="text-lg font-black text-white">{audit.watchedCount}</div>
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
        <div class="font-sans text-[10px] text-slate-400">E−W Lean</div>
        <div class={`text-lg font-black ${audit.avgEw > 0.1 ? 'text-emerald-300' : audit.avgEw < -0.1 ? 'text-rose-300' : 'text-amber-200'}`}>
          {audit.avgEw != null ? `${audit.avgEw >= 0 ? '+' : ''}${audit.avgEw.toFixed(2)}` : '—'}
        </div>
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
        <div class="font-sans text-[10px] text-slate-400">{isEn ? 'You − CQI' : 'Вы − CQI'}</div>
        <div class="text-lg font-black text-indigo-300">
          {audit.meanUserDelta != null ? `${audit.meanUserDelta >= 0 ? '+' : ''}${audit.meanUserDelta.toFixed(2)}` : '—'}
        </div>
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
        <div class="font-sans text-[10px] text-slate-400">{isEn ? 'Top Genres' : 'Топ жанров'}</div>
        <div class="text-[11px] font-sans font-bold text-cyan-200 truncate">{audit.topGenres.join(' · ') || '—'}</div>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-3 space-y-1">
        <div class="text-[10px] font-bold uppercase text-amber-300">{isEn ? 'Top rev_adj Impacts on Your Shelf' : 'Главные сдвиги rev_adj на вашей полке'}</div>
        {#each audit.revImpacts.slice(0, 4) as r (r.mal_id)}
          <div class="flex items-center justify-between gap-2 font-mono">
            <span class="font-sans text-slate-200 truncate">{r.en}</span>
            <span class={r.rev_adj >= 0 ? 'text-emerald-300 shrink-0' : 'text-rose-300 shrink-0'}>{r.rev_adj >= 0 ? '+' : ''}{r.rev_adj.toFixed(2)}</span>
          </div>
        {/each}
      </div>
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-3 space-y-1">
        <div class="text-[10px] font-bold uppercase text-emerald-300">{isEn ? 'Unwatched Gems For You' : 'Непросмотренные гемы под вкус'}</div>
        {#each audit.unwatchedGems.slice(0, 4) as g (g.mal_id ?? g.id)}
          <div class="flex items-center justify-between gap-2 font-mono">
            <span class="font-sans text-slate-200 truncate">{g.en}</span>
            <span class="text-emerald-300 shrink-0">{Number(g.cqi_rank ?? g.cqi ?? 0).toFixed(2)}</span>
          </div>
        {/each}
      </div>
    </div>
  {:else}
    <p class="text-xs text-slate-400">
      {isEn
        ? 'Upload your MyAnimeList XML export or Shikimori anime_rates.json to see your East−West lean, biggest rev_adj swings, and a shareable 1200×630 PNG card — nothing leaves your browser.'
        : 'Загрузите экспорт MyAnimeList XML или Shikimori anime_rates.json, чтобы увидеть ваш уклон Восток−Запад, сдвиги rev_adj и скачать PNG-карточку 1200×630 — ничего не покидает браузер.'}
    </p>
  {/if}
</section>
