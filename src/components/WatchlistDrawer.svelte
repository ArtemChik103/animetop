<script>
  import { parseMalXmlExport, parseQuickIds, computePresetAlignment } from '../utils/watchlist.js';
  import { downloadPlanToWatchXml, downloadTasteCardPng } from '../utils/exportCard.js';

  let {
    isOpen = false,
    animeList = [],
    globalCatalog = [],
    watchlist = { entries: {}, updatedAt: null },
    hideWatched = $bindable(false),
    onUpdateWatchlist = () => {},
    onSelectAnime = () => {},
    onClose = () => {},
  } = $props();

  let pasteText = $state('');
  let statusMsg = $state('');
  let errorMsg = $state('');

  let analysisPool = $derived(globalCatalog?.length > animeList.length ? globalCatalog : animeList);
  let entryCount = $derived(Object.keys(watchlist?.entries || {}).length);
  let stats = $derived.by(() => computePresetAlignment(analysisPool, watchlist?.entries || {}));
  let unwatchedTop = $derived.by(() => {
    const entries = watchlist?.entries || {};
    return analysisPool
      .filter((it) => {
        const e = entries[String(it.mal_id ?? it.id)];
        return !e || e.status === 'Plan to Watch';
      })
      .slice(0, 10);
  });

  function handleFile(e) {
    errorMsg = '';
    statusMsg = '';
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = parseMalXmlExport(String(reader.result || ''));
        if (parsed.count === 0) {
          errorMsg = 'В файле не найдено ни одной записи <anime>.';
          return;
        }
        onUpdateWatchlist({ entries: parsed.entries, updatedAt: parsed.updatedAt });
        statusMsg = `Импортировано ${parsed.count} тайтлов из ${file.name}.`;
      } catch (err) {
        errorMsg = err?.message || 'Ошибка чтения MAL XML.';
      }
    };
    reader.readAsText(file, 'utf-8');
  }

  function handlePasteImport() {
    errorMsg = '';
    statusMsg = '';
    try {
      const parsed = parseQuickIds(pasteText);
      if (parsed.count === 0) {
        errorMsg = 'Вставьте MAL ID через запятую или JSON-массив.';
        return;
      }
      const merged = { ...(watchlist?.entries || {}), ...parsed.entries };
      onUpdateWatchlist({ entries: merged, updatedAt: parsed.updatedAt });
      pasteText = '';
      statusMsg = `Добавлено ${parsed.count} тайтлов (всего: ${Object.keys(merged).length}).`;
    } catch {
      errorMsg = 'Не удалось разобрать ввод. Используйте ID через запятую или валидный JSON.';
    }
  }

  function clearWatchlist() {
    hideWatched = false;
    onUpdateWatchlist({ entries: {}, updatedAt: null });
    statusMsg = 'Список просмотров очищен.';
    errorMsg = '';
  }

  function handleKeydown(e) {
    if (isOpen && e.key === 'Escape') onClose();
  }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if isOpen}
  <div class="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-xs" role="dialog" aria-modal="true" aria-label="Мои просмотры (MAL XML)">
    <button type="button" class="flex-1 cursor-default border-0 bg-transparent" aria-label="Закрыть панель" onclick={onClose}></button>
    <div class="w-full max-w-lg bg-[#0b1120] border-l border-slate-700/80 shadow-2xl h-full overflow-y-auto p-5 space-y-5 text-slate-200">
      <div class="flex items-start justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h2 class="text-lg font-extrabold text-white">Мои просмотры (100% локально)</h2>
          <p class="text-xs text-slate-400 mt-1">
            Импорт экспорта <strong>MyAnimeList XML</strong> или списка ID. Данные хранятся только в вашем браузере (<code>localStorage</code>).
          </p>
        </div>
        <button
          type="button"
          onclick={onClose}
          class="rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-300 cursor-pointer shrink-0"
        >
          Закрыть
        </button>
      </div>

      <!-- Upload MAL XML -->
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
        <div class="text-xs font-bold uppercase tracking-wider text-indigo-300">Импорт списка</div>
        <label class="block w-full rounded-xl border border-dashed border-indigo-500/50 bg-indigo-950/20 hover:bg-indigo-950/40 p-4 text-center cursor-pointer transition">
          <span class="block text-xs font-semibold text-indigo-200">Загрузить файл экспорта MAL (.xml)</span>
          <span class="block text-[10px] text-slate-400 mt-1">MAL → List → Export (формат &lt;myanimelist&gt;)</span>
          <input type="file" accept=".xml,text/xml" onchange={handleFile} class="sr-only" />
        </label>

        <div class="flex gap-2">
          <input
            type="text"
            bind:value={pasteText}
            placeholder="Или MAL ID через запятую (5114, 9253, 820)..."
            class="flex-1 min-w-0 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="button"
            onclick={handlePasteImport}
            class="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-xs font-bold text-white cursor-pointer shrink-0"
          >
            Добавить
          </button>
        </div>

        {#if statusMsg}
          <div class="rounded-lg bg-emerald-950/50 border border-emerald-700/50 px-3 py-2 text-xs text-emerald-300">{statusMsg}</div>
        {/if}
        {#if errorMsg}
          <div class="rounded-lg bg-rose-950/50 border border-rose-700/50 px-3 py-2 text-xs text-rose-300">{errorMsg}</div>
        {/if}

        <div class="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-800/80">
          <span class="text-xs font-mono text-slate-400">
            В базе: <strong class="text-white">{entryCount}</strong> (совпало в коллекции: <strong class="text-emerald-400">{stats.matchedWatched}</strong>)
          </span>
          <div class="flex items-center gap-2">
            {#if entryCount > 0}
              <button
                type="button"
                aria-pressed={hideWatched}
                onclick={() => (hideWatched = !hideWatched)}
                class="rounded-lg border px-2.5 py-1 text-[11px] font-semibold cursor-pointer transition {hideWatched ? 'border-emerald-500 bg-emerald-600/30 text-emerald-200' : 'border-slate-700 bg-slate-900 text-slate-300'}"
              >
                {hideWatched ? 'Просмотренное скрыто' : 'Скрыть просмотренное'}
              </button>
              <button
                type="button"
                onclick={clearWatchlist}
                class="rounded-lg border border-rose-800/60 bg-rose-950/40 hover:bg-rose-900/50 px-2.5 py-1 text-[11px] font-semibold text-rose-300 cursor-pointer"
              >
                Очистить
              </button>
            {/if}
          </div>
        </div>
      </div>

      <!-- Preset Alignment -->
      {#if stats.alignments.length > 0}
        <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
          <div class="flex items-center justify-between">
            <div class="text-xs font-bold uppercase tracking-wider text-amber-300">К какому рейтингу ты ближе?</div>
            <span class="text-[10px] font-mono text-slate-400">оценок: {stats.matchedRated}</span>
          </div>
          <div class="space-y-2">
            {#each stats.alignments as al, idx}
              {@const pct = Math.max(5, Math.min(100, Math.round(((al.corr + 1) / 2) * 100)))}
              <div class="space-y-1">
                <div class="flex justify-between text-xs">
                  <span class="font-semibold {idx === 0 ? 'text-emerald-300' : 'text-slate-300'}">
                    {idx === 0 ? '★ ' : ''}{al.label}
                  </span>
                  <span class="font-mono text-slate-300">r = {al.corr >= 0 ? '+' : ''}{al.corr.toFixed(2)}</span>
                </div>
                <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                  <div class="h-full rounded-full {idx === 0 ? 'bg-emerald-400' : 'bg-indigo-500/70'}" style="width: {pct}%"></div>
                </div>
              </div>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Top-10 Unwatched Recommendations -->
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="text-xs font-bold uppercase tracking-wider text-emerald-300">
            Топ-10 непросмотренных ({analysisPool.length} в пуле)
          </div>
          <div class="flex flex-wrap gap-1.5">
            {#if entryCount > 0}
              <button
                type="button"
                onclick={() => downloadTasteCardPng(stats, unwatchedTop)}
                class="rounded-lg border border-indigo-600/50 bg-indigo-950/60 hover:bg-indigo-900/70 px-2.5 py-1 text-[10px] font-bold text-indigo-200 cursor-pointer"
              >
                Карточка PNG
              </button>
            {/if}
            {#if unwatchedTop.length > 0}
              <button
                type="button"
                onclick={() => downloadPlanToWatchXml(unwatchedTop)}
                class="rounded-lg border border-amber-600/50 bg-amber-950/50 hover:bg-amber-900/60 px-2.5 py-1 text-[10px] font-bold text-amber-200 cursor-pointer"
              >
                Экспорт в PTW XML
              </button>
            {/if}
          </div>
        </div>
        <div class="space-y-1.5">
          {#each unwatchedTop as item, i (item.id)}
            <button
              type="button"
              onclick={() => { onSelectAnime(item); onClose(); }}
              class="w-full flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/70 hover:bg-slate-800 px-3 py-2 text-left transition cursor-pointer"
            >
              <div class="min-w-0 flex items-center gap-2">
                <span class="font-mono text-[11px] font-bold text-slate-500 w-5">#{i + 1}</span>
                <span class="text-xs font-semibold text-white truncate">{item.en}</span>
              </div>
              <span class="font-mono text-xs font-bold text-indigo-300 shrink-0">{(item.cqi_rank ?? item.cqi)?.toFixed(2)}</span>
            </button>
          {/each}
        </div>
      </div>
    </div>
  </div>
{/if}
