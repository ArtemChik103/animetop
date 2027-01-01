<script>
  import { parseMalXmlExport, parseQuickIds, parseShikimoriRatesJson, fetchShikimoriWatchlist, fetchAniListWatchlist, computePresetAlignment, computeFiveDimRecommendations } from '../utils/watchlist.js';
  import { computeTasteExtra, computeBacklogAdvice, buildFullBackupPayload, applyFullBackupPayload } from '../utils/watchlistActions.js';
  import { downloadPlanToWatchXml, downloadTasteCardPng, downloadBacklogCardPng } from '../utils/exportCard.js';
  import { encodeTasteHash, decodeTasteHash, computeTasteCompatibility } from '../utils/tasteShare.js';
  import { computeMalShelfAudit } from '../utils/malShelfAudit.js';
  import { tr } from '../utils/i18n.js';

  let {
    isOpen = false,
    animeList = [],
    globalCatalog = [],
    lang = 'en',
    watchlist = { entries: {}, updatedAt: null },
    hideWatched = $bindable(false),
    onUpdateWatchlist = () => {},
    onSelectAnime = () => {},
    onClose = () => {},
  } = $props();

  let isEn = $derived(lang === 'en');
  let pasteText = $state('');
  let syncSource = $state('shikimori'); // 'shikimori' | 'anilist'
  let syncUsername = $state('');
  let isSyncing = $state(false);
  let statusMsg = $state('');
  let errorMsg = $state('');

  let friendTaste = $derived.by(() => {
    if (typeof window === 'undefined' || !isOpen) return [];
    return decodeTasteHash(window.location.hash || '');
  });

  let tasteMatch = $derived.by(() => {
    if (friendTaste.length === 0) return null;
    const mine = Object.entries(watchlist?.entries || {})
      .filter(([, v]) => Number(v?.score) >= 1)
      .map(([id, v]) => ({ malId: id, score: Number(v.score) }));
    return computeTasteCompatibility(mine, friendTaste, analysisPool);
  });

  function handleShareMyTaste() {
    const hash = encodeTasteHash(watchlist?.entries || {});
    if (!hash) {
      errorMsg = lang === 'en' ? 'Add at least one score (1–10) to generate a shareable taste link.' : 'Добавьте хотя бы одну оценку (1–10), чтобы создать ссылку на вкус.';
      return;
    }
    const url = `${window.location.origin}${window.location.pathname}#${hash}`;
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(url).catch(() => {});
    }
    statusMsg = lang === 'en' ? 'Taste compatibility link copied! Send it to a friend.' : 'Ссылка на совпадение вкусов скопирована! Отправьте её другу.';
    errorMsg = '';
  }

  let analysisPool = $derived(globalCatalog?.length > animeList.length ? globalCatalog : animeList);
  let entryCount = $derived(Object.keys(watchlist?.entries || {}).length);
  let stats = $derived.by(() => computePresetAlignment(analysisPool, watchlist?.entries || {}));
  let shelfAudit = $derived.by(() => computeMalShelfAudit(analysisPool, watchlist?.entries || {}, 5));
  let fiveDimRecs = $derived.by(() => computeFiveDimRecommendations(analysisPool, watchlist?.entries || {}, 8));
  let tasteExtra = $derived.by(() => computeTasteExtra(analysisPool, watchlist?.entries || {}, lang));
  const DIM_LABELS = $derived(
    lang === 'en'
      ? { plot: 'Plot', animation: 'Animation', sound: 'Sound', characters: 'Characters', pacing: 'Pacing' }
      : { plot: 'Сюжет', animation: 'Анимация', sound: 'Звук', characters: 'Персонажи', pacing: 'Темп' }
  );
  let unwatchedTop = $derived.by(() => {
    const entries = watchlist?.entries || {};
    return analysisPool
      .filter((it) => {
        const e = entries[String(it.mal_id ?? it.id)];
        return !e || e.status === 'Plan to Watch';
      })
      .slice(0, 10);
  });
  let backlogAdvice = $derived.by(() => computeBacklogAdvice(analysisPool, watchlist?.entries || {}, fiveDimRecs.recs));

  function handleFile(e) {
    errorMsg = '';
    statusMsg = '';
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const text = String(reader.result || '');
        const isJson = file.name.toLowerCase().endsWith('.json') || text.trim().startsWith('[');
        const parsed = isJson ? parseShikimoriRatesJson(text) : parseMalXmlExport(text);
        if (parsed.count === 0) {
          errorMsg = isJson
            ? (lang === 'en' ? 'No Shikimori entries found in JSON file.' : 'В JSON-файле не найдено ни одной записи Shikimori.')
            : (lang === 'en' ? 'No <anime> entries found in XML file.' : 'В файле не найдено ни одной записи <anime>.');
          return;
        }
        onUpdateWatchlist({ entries: parsed.entries, updatedAt: parsed.updatedAt });
        statusMsg = lang === 'en' ? `Imported ${parsed.count} titles from ${file.name}.` : `Импортировано ${parsed.count} тайтлов из ${file.name}.`;
      } catch (err) {
        errorMsg = err?.message || (isEn ? 'Failed to read export file.' : 'Ошибка чтения файла экспорта.');
      }
    };
    reader.readAsText(file, 'utf-8');
  }

  async function handleRemoteSync() {
    errorMsg = '';
    statusMsg = '';
    const nick = syncUsername.trim();
    if (!nick) {
      errorMsg = isEn ? 'Enter a public username.' : 'Введите публичный никнейм.';
      return;
    }
    isSyncing = true;
    try {
      const parsed = syncSource === 'shikimori'
        ? await fetchShikimoriWatchlist(nick)
        : await fetchAniListWatchlist(nick);
      if (parsed.count === 0) {
        errorMsg = isEn
          ? `User "${nick}" list is empty or private.`
          : `Список пользователя «${nick}» пуст или скрыт настройками приватности.`;
        return;
      }
      onUpdateWatchlist({ entries: parsed.entries, updatedAt: parsed.updatedAt });
      statusMsg = isEn
        ? `Loaded ${parsed.count} titles from ${syncSource === 'shikimori' ? 'Shikimori' : 'AniList'} (${nick}).`
        : `Загружено ${parsed.count} тайтлов из ${syncSource === 'shikimori' ? 'Shikimori' : 'AniList'} (${nick}).`;
    } catch (err) {
      errorMsg = err?.message || (isEn ? 'Failed to fetch list.' : 'Не удалось загрузить список.');
    } finally {
      isSyncing = false;
    }
  }

  function handlePasteImport() {
    errorMsg = '';
    statusMsg = '';
    try {
      const parsed = parseQuickIds(pasteText);
      if (parsed.count === 0) {
        errorMsg = isEn ? 'Paste comma-separated MAL IDs or a JSON array.' : 'Вставьте MAL ID через запятую или JSON-массив.';
        return;
      }
      const merged = { ...(watchlist?.entries || {}), ...parsed.entries };
      onUpdateWatchlist({ entries: merged, updatedAt: parsed.updatedAt });
      pasteText = '';
      statusMsg = isEn
        ? `Added ${parsed.count} titles (total: ${Object.keys(merged).length}).`
        : `Добавлено ${parsed.count} тайтлов (всего: ${Object.keys(merged).length}).`;
    } catch {
      errorMsg = isEn
        ? 'Could not parse input. Use comma-separated IDs or valid JSON.'
        : 'Не удалось разобрать ввод. Используйте ID через запятую или валидный JSON.';
    }
  }

  function clearWatchlist() {
    hideWatched = false;
    onUpdateWatchlist({ entries: {}, updatedAt: null });
    statusMsg = lang === 'en' ? 'Watchlist cleared.' : 'Список просмотров очищен.';
    errorMsg = '';
  }

  function exportFullBackup() {
    try {
      const payload = buildFullBackupPayload(watchlist, lang);
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `animetop_backup_${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      statusMsg = lang === 'en' ? 'Full backup JSON downloaded.' : 'Полный бэкап JSON сохранён.';
      errorMsg = '';
    } catch {
      errorMsg = lang === 'en' ? 'Failed to export backup.' : 'Не удалось выгрузить бэкап.';
    }
  }

  function importFullBackup(e) {
    errorMsg = '';
    statusMsg = '';
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(String(reader.result || '{}'));
        if (!applyFullBackupPayload(data, onUpdateWatchlist)) {
          errorMsg = lang === 'en' ? 'Invalid AnimeTop backup file.' : 'Файл не похож на бэкап AnimeTop.';
          return;
        }
        statusMsg = lang === 'en' ? 'Backup restored (refresh page to sync bookmarks).' : 'Бэкап восстановлен (обновите страницу для синхронизации закладок).';
      } catch {
        errorMsg = lang === 'en' ? 'Could not parse backup JSON.' : 'Не удалось прочитать JSON-бэкап.';
      }
    };
    reader.readAsText(file, 'utf-8');
  }

  function handleKeydown(e) {
    if (isOpen && e.key === 'Escape') onClose();
  }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if isOpen}
  <div class="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-xs" role="dialog" aria-modal="true" aria-label={tr(lang, 'watchlistTitle')}>
    <button type="button" class="flex-1 cursor-default border-0 bg-transparent" aria-label={isEn ? 'Close drawer' : 'Закрыть панель'} onclick={onClose}></button>
    <div class="w-full max-w-lg bg-[#0b1120] border-l border-slate-700/80 shadow-2xl h-full overflow-y-auto p-5 space-y-5 text-slate-200">
      <div class="flex items-start justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h2 class="text-lg font-extrabold text-white">{tr(lang, 'watchlistTitle')}</h2>
          <p class="text-xs text-slate-400 mt-1">
            {#if isEn}
              Import <strong>MyAnimeList XML</strong> or a list of IDs. Stored strictly in your browser (<code>localStorage</code>).
            {:else}
              Импорт экспорта <strong>MyAnimeList XML</strong> или списка ID. Данные хранятся только в вашем браузере (<code>localStorage</code>).
            {/if}
          </p>
        </div>
        <button
          type="button"
          onclick={onClose}
          class="rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-300 cursor-pointer shrink-0"
        >
          {tr(lang, 'closeLabel')}
        </button>
      </div>

      <!-- Upload MAL XML -->
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
        <div class="text-xs font-bold uppercase tracking-wider text-indigo-300">{isEn ? 'Import list' : 'Импорт списка'}</div>
        <label class="block w-full rounded-xl border border-dashed border-indigo-500/50 bg-indigo-950/20 hover:bg-indigo-950/40 p-4 text-center cursor-pointer transition">
          <span class="block text-xs font-semibold text-indigo-200">{isEn ? 'Upload MAL XML (.xml) or Shikimori JSON (.json)' : 'Загрузить MAL XML (.xml) или Shikimori JSON (.json)'}</span>
          <span class="block text-[10px] text-slate-400 mt-1">{isEn ? 'MAL → Export (<myanimelist>) or Shikimori → anime_rates.json' : 'MAL → Export (<myanimelist>) или Shikimori → anime_rates.json'}</span>
          <input type="file" accept=".xml,text/xml,.json,application/json" onchange={handleFile} class="sr-only" />
        </label>

        <div class="rounded-lg border border-slate-800 bg-slate-900/60 p-3 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <span class="text-[11px] font-bold text-slate-200">{isEn ? 'Direct sync by username (Shikimori / AniList)' : 'Прямой импорт по нику (Shikimori / AniList)'}</span>
            <div class="inline-flex rounded-md border border-slate-700 bg-slate-950 p-0.5 text-[10px]">
              <button type="button" onclick={() => (syncSource = 'shikimori')} class="px-2 py-0.5 rounded font-semibold cursor-pointer {syncSource === 'shikimori' ? 'bg-indigo-600 text-white' : 'text-slate-400'}">Shikimori</button>
              <button type="button" onclick={() => (syncSource = 'anilist')} class="px-2 py-0.5 rounded font-semibold cursor-pointer {syncSource === 'anilist' ? 'bg-cyan-600 text-white' : 'text-slate-400'}">AniList</button>
            </div>
          </div>
          <div class="flex gap-2">
            <input
              type="text"
              bind:value={syncUsername}
              placeholder={syncSource === 'shikimori' ? (isEn ? 'shikimori.one username...' : 'Ник на shikimori.one...') : (isEn ? 'anilist.co username...' : 'Username на anilist.co...')}
              class="flex-1 min-w-0 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
            <button
              type="button"
              disabled={isSyncing}
              onclick={handleRemoteSync}
              class="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-3 py-1.5 text-xs font-bold text-white cursor-pointer shrink-0"
            >
              {isSyncing ? (isEn ? 'Loading...' : 'Загрузка...') : (isEn ? 'Import' : 'Импорт')}
            </button>
          </div>
        </div>

        <div class="flex gap-2">
          <input
            type="text"
            bind:value={pasteText}
            placeholder={isEn ? 'Or comma-separated MAL IDs (5114, 9253, 820)...' : 'Или MAL ID через запятую (5114, 9253, 820)...'}
            class="flex-1 min-w-0 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="button"
            onclick={handlePasteImport}
            class="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-xs font-bold text-white cursor-pointer shrink-0"
          >
            {isEn ? 'Add' : 'Добавить'}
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
            {isEn ? 'Saved:' : 'В базе:'} <strong class="text-white">{entryCount}</strong> ({isEn ? 'matched:' : 'совпало в коллекции:'} <strong class="text-emerald-400">{stats.matchedWatched}</strong>)
          </span>
          <div class="flex items-center gap-2">
            {#if entryCount > 0}
              <button
                type="button"
                aria-pressed={hideWatched}
                onclick={() => (hideWatched = !hideWatched)}
                class="rounded-lg border px-2.5 py-1 text-[11px] font-semibold cursor-pointer transition {hideWatched ? 'border-emerald-500 bg-emerald-600/30 text-emerald-200' : 'border-slate-700 bg-slate-900 text-slate-300'}"
              >
                {hideWatched ? (isEn ? 'Watched hidden' : 'Просмотренное скрыто') : (isEn ? 'Hide watched' : 'Скрыть просмотренное')}
              </button>
              <button
                type="button"
                onclick={clearWatchlist}
                class="rounded-lg border border-rose-800/60 bg-rose-950/40 hover:bg-rose-900/50 px-2.5 py-1 text-[11px] font-semibold text-rose-300 cursor-pointer"
              >
                {isEn ? 'Clear' : 'Очистить'}
              </button>
            {/if}
          </div>
        </div>
      </div>

      <!-- Shareable Friend Taste Compatibility -->
      {#if friendTaste.length > 0 && tasteMatch}
        <div class="rounded-xl border border-cyan-700/60 bg-cyan-950/25 p-4 space-y-2.5">
          <div class="flex items-center justify-between">
            <div class="text-xs font-bold uppercase tracking-wider text-cyan-300">{isEn ? 'Taste Compatibility with Friend' : 'Совпадение вкусов с другом'}</div>
            {#if tasteMatch.pct != null}
              <span class="rounded-full bg-cyan-500/20 border border-cyan-400/40 px-2.5 py-0.5 text-xs font-mono font-black text-cyan-200">
                {tasteMatch.pct}% ({tasteMatch.overlapCount} {isEn ? 'shared' : 'общих'})
              </span>
            {/if}
          </div>
          {#if tasteMatch.overlapCount === 0}
            <p class="text-[11px] text-slate-400">
              {isEn
                ? `Import your rated list to compare against the shared profile (${friendTaste.length} titles).`
                : `Импортируйте свой список с оценками, чтобы сравнить себя с профилем из ссылки (${friendTaste.length} тайтлов).`}
            </p>
          {:else}
            {#if tasteMatch.sharedGems.length > 0}
              <div class="text-[11px] text-emerald-300 font-semibold">{isEn ? 'Shared favorites:' : 'Общие фавориты:'} {tasteMatch.sharedGems.map((g) => `${g.en} (${g.myScore}/${g.friendScore})`).join(', ')}</div>
            {/if}
            {#if tasteMatch.disputes.length > 0}
              <div class="text-[11px] text-rose-300 font-semibold">{isEn ? 'Biggest disagreements:' : 'Главные споры:'} {tasteMatch.disputes.map((d) => `${d.en} (${d.myScore} vs ${d.friendScore})`).join(', ')}</div>
            {/if}
          {/if}
        </div>
      {/if}

      <!-- Preset Alignment -->
      {#if shelfAudit}
        <div class="rounded-xl border border-cyan-800/60 bg-cyan-950/20 p-4 space-y-2.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="text-xs font-bold uppercase tracking-wider text-cyan-300">
              {isEn ? 'Local Shelf Audit (MAL XML)' : 'Локальный аудит полки (MAL XML)'}
            </div>
            <span class="rounded-full bg-slate-900 border border-slate-700 px-2 py-0.5 text-[10px] font-mono text-slate-200">
              {shelfAudit.leanKey === 'east'
                ? (isEn ? 'East-leaning' : 'Крен к Востоку')
                : shelfAudit.leanKey === 'west'
                  ? (isEn ? 'West-leaning' : 'Крен к Западу')
                  : shelfAudit.leanKey === 'balanced'
                    ? (isEn ? 'Balanced' : 'Баланс')
                    : (isEn ? 'No E−W data' : 'Нет E−W данных')}
              {#if shelfAudit.avgEw != null}
                · {shelfAudit.avgEw >= 0 ? '+' : ''}{shelfAudit.avgEw.toFixed(2)}
              {/if}
            </span>
          </div>
          <div class="flex flex-wrap gap-3 text-[11px] font-mono text-slate-300">
            <span>{isEn ? 'Watched:' : 'Просмотрено:'} <strong class="text-white">{shelfAudit.watchedCount}</strong></span>
            {#if shelfAudit.meanUserDelta != null}
              <span>{isEn ? 'You − CQI:' : 'Вы − CQI:'} <strong class={shelfAudit.meanUserDelta >= 0 ? 'text-emerald-300' : 'text-rose-300'}>{shelfAudit.meanUserDelta >= 0 ? '+' : ''}{shelfAudit.meanUserDelta.toFixed(2)}</strong></span>
            {/if}
            {#if shelfAudit.topGenres.length > 0}
              <span class="font-sans text-slate-400">{shelfAudit.topGenres.join(' · ')}</span>
            {/if}
          </div>
          {#if shelfAudit.revImpacts.length > 0}
            <div class="space-y-1 pt-1 border-t border-slate-800/70">
              <div class="text-[10px] font-semibold uppercase text-slate-400">{isEn ? 'Biggest rev_adj shifts on your list' : 'Главные сдвиги rev_adj на вашей полке'}</div>
              {#each shelfAudit.revImpacts as ri (ri.mal_id)}
                <button
                  type="button"
                  onclick={() => { onSelectAnime(ri.raw); onClose(); }}
                  class="w-full flex items-center justify-between gap-2 text-[11px] rounded-lg px-2 py-1 hover:bg-slate-800/70 text-left cursor-pointer"
                >
                  <span class="truncate text-slate-200">{ri.en}</span>
                  <span class="font-mono shrink-0 {ri.rev_adj >= 0 ? 'text-emerald-300' : 'text-amber-300'}">
                    {ri.rev_adj >= 0 ? '+' : ''}{ri.rev_adj.toFixed(2)} ({ri.cqi_no_rev_adj.toFixed(2)} → {ri.cqi_rank.toFixed(2)})
                  </span>
                </button>
              {/each}
            </div>
          {/if}
        </div>
      {/if}

      {#if stats.alignments.length > 0}
        <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
          <div class="flex items-center justify-between">
            <div class="text-xs font-bold uppercase tracking-wider text-amber-300">{isEn ? 'Closest Ranking Preset' : 'К какому рейтингу ты ближе?'}</div>
            <span class="text-[10px] font-mono text-slate-400">{isEn ? 'rated:' : 'оценок:'} {stats.matchedRated}</span>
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

      <!-- 5D Aspect Cosine Recommendations -->
      {#if fiveDimRecs.recs.length > 0 && fiveDimRecs.profile}
        <div class="rounded-xl border border-indigo-800/60 bg-indigo-950/25 p-4 space-y-2.5">
          <div>
            <div class="text-xs font-bold uppercase tracking-wider text-indigo-300">{isEn ? 'Matched to My 5D Taste' : 'По моему 5D-вкусу'}</div>
            <p class="text-[10px] text-slate-400 mt-0.5">
              {isEn
                ? `Profile built from your ${fiveDimRecs.favCount} favorites (9–10/10), ranked by cosine aspect similarity:`
                : `Профиль построен по ${fiveDimRecs.favCount} вашим фаворитам (9–10/10), подбор по косинусному сходству аспектов:`}
            </p>
            <div class="flex flex-wrap gap-1.5 mt-2 font-mono text-[10px]">
              {#each Object.entries(fiveDimRecs.profile) as [dim, val]}
                <span class="rounded bg-slate-900/90 border border-slate-700/80 px-1.5 py-0.5 text-slate-200">
                  {DIM_LABELS[dim] || dim}: <strong class="text-indigo-300">{val.toFixed(1)}</strong>
                </span>
              {/each}
            </div>
          </div>
          <div class="space-y-1.5">
            {#each fiveDimRecs.recs as rec (rec.id)}
              <button
                type="button"
                onclick={() => { onSelectAnime(rec); onClose(); }}
                class="w-full flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/70 hover:bg-slate-800 px-3 py-2 text-left transition cursor-pointer"
              >
                <span class="text-xs font-semibold text-white truncate">{rec.en}</span>
                <span class="shrink-0 flex items-center gap-1.5 font-mono text-[11px]">
                  <span class="rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-1.5 py-0.5 font-bold">{rec.matchPct}%</span>
                  <span class="text-indigo-300 font-bold">{(rec.cqi_rank ?? rec.cqi)?.toFixed(2)}</span>
                </span>
              </button>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Personal Backlog Advisor (Plan to Watch sorter) -->
      {#if backlogAdvice.length > 0}
        <div class="rounded-xl border border-amber-700/60 bg-amber-950/20 p-4 space-y-2.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div class="text-xs font-bold uppercase tracking-wider text-amber-300">
                {lang === 'en' ? `Plan to Watch Priority (${backlogAdvice.length})` : `Приоритет Plan to Watch (${backlogAdvice.length})`}
              </div>
              <p class="text-[10px] text-slate-400 mt-0.5">
                {lang === 'en' ? 'Your planned titles ranked by Honest CQI + 5D taste + z_genre:' : 'Ваши запланированные тайтлы по Honest CQI + 5D-вкусу + z_genre:'}
              </p>
            </div>
            <button
              type="button"
              onclick={() => downloadBacklogCardPng(backlogAdvice, lang)}
              class="rounded-lg border border-amber-500/50 bg-amber-950/60 hover:bg-amber-900/60 px-2.5 py-1 text-[10px] font-bold text-amber-200 cursor-pointer"
            >
              {lang === 'en' ? 'Backlog PNG (1200×630)' : 'Backlog PNG (1200×630)'}
            </button>
          </div>
          <div class="space-y-1.5">
            {#each backlogAdvice.slice(0, 8) as item, i (item.id)}
              <button
                type="button"
                onclick={() => { onSelectAnime(item); onClose(); }}
                class="w-full flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/70 hover:bg-slate-800 px-3 py-2 text-left transition cursor-pointer"
              >
                <div class="min-w-0 flex items-center gap-2">
                  <span class="font-mono text-[11px] font-bold text-amber-300 w-5">#{i + 1}</span>
                  <span class="text-xs font-semibold text-white truncate">{item.en}</span>
                </div>
                <span class="shrink-0 flex items-center gap-1.5 font-mono text-[11px]">
                  {#if item.matchPct != null}
                    <span class="rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-1.5 py-0.5 font-bold">{item.matchPct}%</span>
                  {/if}
                  <span class="text-indigo-300 font-bold">{(item.cqi_rank ?? item.cqi)?.toFixed(2)}</span>
                </span>
              </button>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Top-10 Unwatched Recommendations -->
      <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="text-xs font-bold uppercase tracking-wider text-emerald-300">
            {isEn ? `Top-10 Unwatched (${analysisPool.length} in pool)` : `Топ-10 непросмотренных (${analysisPool.length} в пуле)`}
          </div>
          <div class="flex flex-wrap gap-1.5">
            <button
              type="button"
              onclick={exportFullBackup}
              class="rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2.5 py-1 text-[10px] font-bold text-slate-200 cursor-pointer"
            >
              {tr(lang, 'backupExport')}
            </button>
            <label class="rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2.5 py-1 text-[10px] font-bold text-slate-200 cursor-pointer">
              {tr(lang, 'backupImport')}
              <input type="file" accept=".json,application/json" onchange={importFullBackup} class="sr-only" />
            </label>
            {#if entryCount > 0}
              <button
                type="button"
                onclick={handleShareMyTaste}
                class="rounded-lg border border-cyan-600/50 bg-cyan-950/60 hover:bg-cyan-900/70 px-2.5 py-1 text-[10px] font-bold text-cyan-200 cursor-pointer"
              >
                {tr(lang, 'copyTasteLink')}
              </button>
              <button
                type="button"
                onclick={() => downloadTasteCardPng(stats, unwatchedTop, tasteExtra)}
                class="rounded-lg border border-indigo-600/50 bg-indigo-950/60 hover:bg-indigo-900/70 px-2.5 py-1 text-[10px] font-bold text-indigo-200 cursor-pointer"
              >
                {isEn ? 'Taste Card PNG' : 'Мой вкус PNG (1200×630)'}
              </button>
            {/if}
            {#if unwatchedTop.length > 0}
              <button
                type="button"
                onclick={() => downloadPlanToWatchXml(unwatchedTop)}
                class="rounded-lg border border-amber-600/50 bg-amber-950/50 hover:bg-amber-900/60 px-2.5 py-1 text-[10px] font-bold text-amber-200 cursor-pointer"
              >
                {isEn ? 'Export PTW XML' : 'Экспорт в PTW XML'}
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
                <span class="font-mono text-[11px] font-bold text-slate-400 w-5">#{i + 1}</span>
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
