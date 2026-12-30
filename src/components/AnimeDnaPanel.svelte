<script>
  import { onMount } from 'svelte';
  import { computeAnimeDna, computeReadingDna, exportUnifiedProfileJson, importUnifiedProfileJson } from '../utils/profileBackup.js';
  import { downloadAnimeDnaCardPng, downloadYearRecapPng } from '../utils/exportCard.js';

  let { pool = [], entries = {}, lang = 'en', onProfileRestored = () => {} } = $props();

  let toast = $state('');
  let readingEntries = $state(/** @type {Record<string, any>} */ ({}));
  let animeToReading = $state(/** @type {Record<string, any>} */ ({}));
  let dna = $derived.by(() => computeAnimeDna(pool, entries));
  let readingDna = $derived.by(() => computeReadingDna(readingEntries, animeToReading));

  onMount(() => {
    try {
      const raw = JSON.parse(localStorage.getItem('animetop_reading_list') || '{"entries":{}}');
      if (raw?.entries && typeof raw.entries === 'object') readingEntries = raw.entries;
    } catch { /* ignore */ }
    const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
    fetch(`${basePrefix}/data/anime_to_reading.json`)
      .then((r) => (r.ok ? r.json() : {}))
      .then((d) => { if (d && typeof d === 'object') animeToReading = d; })
      .catch(() => {});
  });

  function handleExportJson() {
    const payload = exportUnifiedProfileJson();
    if (!payload) return;
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `animetop_profile_${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast = lang === 'en' ? 'Profile JSON saved!' : 'Бэкап профиля сохранён!';
    setTimeout(() => { toast = ''; }, 2400);
  }

  /** @param {Event} e */
  function handleImportJson(e) {
    const input = /** @type {HTMLInputElement} */ (e.currentTarget);
    const file = input?.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result || '{}'));
        const cnt = importUnifiedProfileJson(parsed);
        toast = lang === 'en' ? `Restored ${cnt} entries!` : `Восстановлено ${cnt} записей!`;
        onProfileRestored(parsed);
      } catch {
        toast = lang === 'en' ? 'Invalid backup JSON.' : 'Неверный JSON-файл бэкапа.';
      }
      setTimeout(() => { toast = ''; }, 2800);
    };
    reader.readAsText(file);
    input.value = '';
  }

  function handleDownloadPng() {
    downloadAnimeDnaCardPng(dna, lang, readingDna);
    toast = lang === 'en' ? 'DNA PNG 1200×630 saved!' : 'DNA-карточка PNG 1200×630 скачана!';
    setTimeout(() => { toast = ''; }, 2400);
  }

  function handleDownloadRecap() {
    downloadYearRecapPng(pool, entries, 2026, lang === 'en' ? 'en' : 'ru');
    toast = lang === 'en' ? '2026 Recap PNG 1200×630 saved!' : 'Итоги 2026 PNG 1200×630 скачаны!';
    setTimeout(() => { toast = ''; }, 2400);
  }
</script>

<section class="rounded-2xl border border-fuchsia-500/40 bg-gradient-to-r from-fuchsia-950/30 via-slate-900/90 to-cyan-950/30 p-4 sm:p-5 shadow-xl space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <h2 class="text-sm font-black text-white">
        {lang === 'en' ? 'My Anime DNA (100% Local Profile)' : 'Мой Anime DNA (100% локальный профиль)'}
      </h2>
      <p class="text-[11px] text-slate-400">
        {lang === 'en'
          ? 'East vs West taste balance, era sweet spot, hidden gems ratio & full JSON backup.'
          : 'Баланс Восток vs Запад, любимая эпоха, доля скрытых гемов и единый бэкап профиля.'}
      </p>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <button type="button" onclick={handleDownloadPng} class="rounded-lg border border-fuchsia-500/50 bg-fuchsia-950/60 hover:bg-fuchsia-900/60 px-3 py-1.5 text-[11px] font-bold text-fuchsia-200 cursor-pointer">
        {lang === 'en' ? 'DNA PNG (1200×630)' : 'DNA PNG (1200×630)'}
      </button>
      <button type="button" onclick={handleDownloadRecap} class="rounded-lg border border-sky-500/50 bg-sky-950/60 hover:bg-sky-900/60 px-3 py-1.5 text-[11px] font-bold text-sky-200 cursor-pointer">
        {lang === 'en' ? '2026 Recap PNG' : 'Итоги 2026 PNG'}
      </button>
      <button type="button" onclick={handleExportJson} class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1.5 text-[11px] text-slate-200 cursor-pointer">
        {lang === 'en' ? 'Backup JSON' : 'Бэкап JSON'}
      </button>
      <label class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1.5 text-[11px] text-slate-200 cursor-pointer">
        {lang === 'en' ? 'Restore JSON' : 'Восстановить'}
        <input type="file" accept=".json,application/json" onchange={handleImportJson} class="sr-only" />
      </label>
    </div>
  </div>

  {#if toast}
    <div class="text-[11px] font-mono text-emerald-300">{toast}</div>
  {/if}

  <div class="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-center font-mono text-xs">
    <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
      <div class="text-[10px] font-sans uppercase text-slate-400">{lang === 'en' ? 'Watched' : 'Просмотрено'}</div>
      <div class="text-lg font-black text-white">{dna.watchedCount}</div>
    </div>
    <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
      <div class="text-[10px] font-sans uppercase text-slate-400">{lang === 'en' ? 'Hidden Gems' : 'Скрытые гемы'}</div>
      <div class="text-lg font-black text-emerald-400">{dna.gemsPct}%</div>
    </div>
    <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
      <div class="text-[10px] font-sans uppercase text-slate-400">{lang === 'en' ? 'Sweet Spot' : 'Эпоха'}</div>
      <div class="text-lg font-black text-amber-300">{dna.topEra}</div>
    </div>
    <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5">
      <div class="text-[10px] font-sans uppercase text-slate-400">{lang === 'en' ? 'vs MAL' : 'Δ к MAL'}</div>
      <div class="text-lg font-black {(dna.avgDeltaVsMal ?? 0) >= 0 ? 'text-cyan-300' : 'text-rose-400'}">
        {dna.avgDeltaVsMal != null ? `${dna.avgDeltaVsMal >= 0 ? '+' : ''}${dna.avgDeltaVsMal.toFixed(2)}` : '—'}
      </div>
    </div>
    <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-2.5 col-span-2 sm:col-span-1">
      <div class="text-[10px] font-sans uppercase text-slate-400">{lang === 'en' ? 'Top Studio' : 'Топ-студия'}</div>
      <div class="text-xs font-sans font-bold text-indigo-200 truncate mt-1.5">{dna.topStudio || '—'}</div>
    </div>
  </div>

  <div class="space-y-1">
    <div class="flex justify-between text-[10px] font-mono text-slate-400">
      <span>{lang === 'en' ? 'West (MAL/AL)' : 'Запад (MAL/AL)'}: <strong class="text-indigo-300">{dna.westPct}%</strong></span>
      <span>{dna.hasEastSignal ? (lang === 'en' ? 'East vs West affinity' : 'Склонность Восток vs Запад') : (lang === 'en' ? 'Rate ≥3 titles for East/West split' : 'Оцените ≥3 тайтла для баланса')}</span>
      <span>{lang === 'en' ? 'East (BGM/ADB/FM)' : 'Восток (BGM/ADB/FM)'}: <strong class="text-emerald-300">{dna.eastPct}%</strong></span>
    </div>
    <div class="h-2 rounded-full bg-indigo-900/70 overflow-hidden flex">
      <div class="h-full bg-indigo-400" style={`width:${dna.westPct}%`}></div>
      <div class="h-full bg-emerald-400" style={`width:${dna.eastPct}%`}></div>
    </div>
  </div>
  {#if readingDna.trackedCount > 0}
    <div class="flex flex-wrap items-center gap-3 pt-1 border-t border-slate-800/80 text-[11px] font-mono text-slate-300">
      <span class="text-amber-300 font-sans font-bold">{lang === 'en' ? 'Reading DNA:' : 'Reading DNA:'}</span>
      <span>{lang === 'en' ? 'Tracked' : 'В списке'}: <strong class="text-white">{readingDna.trackedCount}</strong></span>
      {#if readingDna.topFormat}<span>{lang === 'en' ? 'Top format' : 'Формат'}: <strong class="text-cyan-300">{readingDna.topFormat}</strong></span>{/if}
      {#if readingDna.avgAdaptDelta != null}<span>{lang === 'en' ? 'Mean Anime−Src' : 'Средняя Δ'}: <strong class="{readingDna.avgAdaptDelta >= 0 ? 'text-emerald-400' : 'text-rose-400'}">{readingDna.avgAdaptDelta >= 0 ? '+' : ''}{readingDna.avgAdaptDelta.toFixed(2)}</strong></span>{/if}
    </div>
  {/if}
</section>
