<script>
  import SeasonSelector from './SeasonSelector.svelte';
  import { pluralizeTitles } from '../utils/formatters.js';
  import { tr } from '../utils/i18n.js';

  let {
    animeList = [],
    manifest = [],
    activeCollectionId = '2026-summer',
    activeCollectionLabel = 'Лето 2026',
    lang = 'ru',
    onToggleLang = () => {},
    onSelectCollection = () => {},
    onPrefetchCollection = () => {},
    onOpenFormula = () => {}
  } = $props();

  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let isMoreOpen = $state(false);

  function triggerBlobDownload(content, mimeType, filename) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function escapeXml(val) {
    return String(val ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&apos;');
  }

  function safeCdata(val) {
    return String(val ?? '').replace(/\]\]>/g, ']]]]><![CDATA[>');
  }

  function exportXml() {
    const total = animeList.length;
    const now = Math.floor(Date.now() / 1000);
    const lines = [
      '<?xml version="1.0" encoding="UTF-8" ?>',
      '<myanimelist>',
      ' <myinfo>',
      ' <user_id>0</user_id>',
      ' <user_name>AnimeTopUser</user_name>',
      ' <user_export_type>1</user_export_type>',
      ` <user_total_anime>${total}</user_total_anime>`,
      ' <user_total_watching>0</user_total_watching>',
      ' <user_total_completed>0</user_total_completed>',
      ' <user_total_onhold>0</user_total_onhold>',
      ' <user_total_dropped>0</user_total_dropped>',
      ` <user_total_plantowatch>${total}</user_total_plantowatch>`,
      ' </myinfo>'
    ];
    for (const item of animeList) {
      const aid = item.mal_id ?? item.id ?? 0;
      const title = item.en || item.title_en || item.title || 'Unknown';
      const cat = item.category || 'TV';
      const eps = Math.max(0, Math.trunc(Number(item.episodes_total ?? item.episodes ?? 0) || 0));
      const cqi = item.cqi ?? 0.0;
      const rank = item.rank ?? 0;
      const tags = `AnimeTop ${activeCollectionLabel} Rank #${rank} | CQI: ${cqi}`;
      lines.push(
        ' <anime>',
        ` <series_animedb_id>${escapeXml(aid)}</series_animedb_id>`,
        ` <series_title><![CDATA[${safeCdata(title)}]]></series_title>`,
        ` <series_type>${escapeXml(cat)}</series_type>`,
        ` <series_episodes>${eps}</series_episodes>`,
        ' <my_id>0</my_id>',
        ' <my_watched_episodes>0</my_watched_episodes>',
        ' <my_start_date>0000-00-00</my_start_date>',
        ' <my_finish_date>0000-00-00</my_finish_date>',
        ' <my_score>0</my_score>',
        ' <my_status>Plan to Watch</my_status>',
        ' <my_rewatching>0</my_rewatching>',
        ' <my_rewatching_ep>0</my_rewatching_ep>',
        ` <my_last_updated>${now}</my_last_updated>`,
        ` <my_tags><![CDATA[${safeCdata(tags)}]]></my_tags>`,
        ' </anime>'
      );
    }
    lines.push('</myanimelist>');
    triggerBlobDownload(lines.join('\n'), 'application/xml;charset=utf-8', `animetop_${activeCollectionId}.xml`);
  }

  function exportJson() {
    triggerBlobDownload(JSON.stringify(animeList, null, 2), 'application/json;charset=utf-8', `animetop_${activeCollectionId}.json`);
  }
</script>

<header class="sticky top-0 z-40 border-b border-slate-800 bg-[#090d16]/95 sm:bg-[#090d16]/90 sm:backdrop-blur-xl">
 <div class="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 py-2 sm:py-3.5 flex flex-wrap lg:flex-nowrap items-center justify-between gap-2 sm:gap-3">
 <!-- Brand / Title -->
 <div class="flex items-center gap-2 sm:gap-3">
 <div class="flex h-8 w-8 sm:h-10 sm:w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-purple-500 text-white font-black text-base sm:text-lg shadow-lg shadow-indigo-500/25 shrink-0">
        A
 </div>
 <div>
 <div class="flex items-center gap-1.5 sm:gap-2">
 <h1 class="text-sm sm:text-lg font-black tracking-tight text-white">AnimeTop</h1>
 <span class="rounded-full bg-emerald-500/20 px-1.5 sm:px-2 py-0.5 text-[9px] sm:text-[10px] font-extrabold text-emerald-300 border border-emerald-500/40 whitespace-nowrap">
            Honest CQI
 </span>
 <span class="rounded-full bg-purple-500/20 px-2 py-0.5 text-[10px] font-bold text-purple-300 border border-purple-500/40 hidden sm:inline-block">
            Astro + Svelte 5
 </span>
 </div>
 <p class="hidden sm:block text-[11px] text-slate-400">{tr(lang, 'brandSubtitle')}</p>
 </div>
 </div>

 <!-- Season selector & Quick Stats -->
 <div class="flex items-center gap-2 sm:gap-3">
      <SeasonSelector
        {manifest}
        {activeCollectionId}
        {lang}
        {onSelectCollection}
        {onPrefetchCollection}
      />

      <div class="hidden 2xl:flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/80 px-3 py-1.5 text-xs text-slate-400">
        <span>{tr(lang, 'auditLabel')}: <strong class="text-white font-mono">{animeList.length}</strong> {pluralizeTitles(animeList.length, lang)}</span>
      </div>
 </div>

 <!-- Action Buttons (strict single-row at 1280px via compact More dropdown) -->
 <div class="flex flex-wrap sm:flex-nowrap items-center gap-1.5 sm:gap-2 shrink-0 justify-end">
 <div class="relative">
   <button
     type="button"
     onclick={() => (isMoreOpen = !isMoreOpen)}
     aria-expanded={isMoreOpen}
     class="inline-flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-900/90 hover:bg-slate-800 px-2.5 py-1.5 text-[11px] font-semibold text-slate-200 transition whitespace-nowrap cursor-pointer"
   >
     <span>{lang === 'en' ? 'Explore' : 'Разделы'}</span>
     <span class="text-[9px] opacity-75">▾</span>
   </button>
   {#if isMoreOpen}
     <button type="button" aria-label="Close menu" class="fixed inset-0 z-40 cursor-default bg-transparent border-0" onclick={() => (isMoreOpen = false)}></button>
     <div class="absolute right-0 mt-1.5 z-50 w-52 rounded-2xl border border-slate-700 bg-[#0b1120] p-1.5 shadow-2xl text-xs space-y-0.5">
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/catalog/`} class="block rounded-xl px-3 py-2 text-cyan-200 hover:bg-slate-800 font-semibold">{tr(lang, 'catalog')}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/reading/`} class="block rounded-xl px-3 py-2 text-amber-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Manga & Novels' : 'Манга и новеллы'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/dna/`} class="block rounded-xl px-3 py-2 text-fuchsia-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Anime DNA & Roulette' : 'Anime DNA и рулетка'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/winter-2027/`} class="block rounded-xl px-3 py-2 text-indigo-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Winter 2027 Forecast' : 'Прогноз Зима 2027'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/franchises/`} class="block rounded-xl px-3 py-2 text-purple-200 hover:bg-slate-800 font-semibold">{tr(lang, 'franchises')}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/creators/`} class="block rounded-xl px-3 py-2 text-amber-200 hover:bg-slate-800 font-semibold">{tr(lang, 'creators')}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/lab/`} class="block rounded-xl px-3 py-2 text-emerald-200 hover:bg-slate-800 font-semibold">{tr(lang, 'lab')}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/movers/`} class="block rounded-xl px-3 py-2 text-purple-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Weekly Movers' : 'Сдвиги недели'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/methodology/`} class="block rounded-xl px-3 py-2 text-amber-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Why Not Raw MAL?' : 'Почему не MAL?'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/versus/`} class="block rounded-xl px-3 py-2 text-rose-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? '1v1 Arena & Quiz' : '1v1 Арена и Квиз'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/tierlist/`} class="block rounded-xl px-3 py-2 text-amber-100 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Tier-List Maker' : 'Тир-лист (PNG)'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/explore/`} class="block rounded-xl px-3 py-2 text-indigo-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? '5D Similarity Graph' : 'Граф 5D-сходства'}</a>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/insights/`} class="block rounded-xl px-3 py-2 text-teal-200 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'Genres & Eras Map' : 'Карта жанров и эпох'}</a>
       <div class="my-1 border-t border-slate-800"></div>
       <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/developers/`} class="block rounded-xl px-3 py-2 text-cyan-300 hover:bg-slate-800 font-semibold">{lang === 'en' ? 'API & Embeds' : 'API и виджеты'}</a>
       <a href={`${basePrefix}/privacy/`} class="block rounded-xl px-3 py-2 text-slate-400 hover:bg-slate-800">{lang === 'en' ? 'Privacy Policy' : 'Приватность'}</a>
     </div>
   {/if}
 </div>
 <button
        type="button"
        onclick={() => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, bubbles: true }))}
        class="hidden sm:inline-flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-900/90 hover:bg-slate-800 px-2 py-1.5 text-[10px] font-mono text-slate-300 transition cursor-pointer whitespace-nowrap"
        title={lang === 'en' ? 'Quick search across archive (Ctrl+K)' : 'Быстрый поиск по всем тайтлам (Ctrl+K)'}
      >
        <span>{tr(lang, 'quickSearch')}</span>
        <kbd class="rounded bg-slate-800 px-1 py-0.2 text-[9px] text-slate-400 border border-slate-700">^K</kbd>
      </button>
 <button
        type="button"
        onclick={onToggleLang}
        class="inline-flex items-center rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2 py-1 sm:py-1.5 text-[11px] font-mono font-bold text-slate-200 transition cursor-pointer"
        title="Switch language RU / EN"
      >
        {lang === 'ru' ? 'EN' : 'RU'}
      </button>
 <!-- Formula Button -->
 <button
        id="openFormulaBtn"
        type="button"
        onclick={onOpenFormula}
        class="flex items-center gap-1.5 rounded-xl border border-amber-500/40 bg-amber-500/10 hover:bg-amber-500/20 px-2.5 sm:px-3 py-1 sm:py-1.5 text-[11px] sm:text-xs font-bold text-amber-300 transition shadow-sm whitespace-nowrap cursor-pointer"
        title={lang === 'en' ? 'Open Honest CQI methodology & formulas' : 'Открыть методологию и формулы Honest CQI'}
      >
 <svg class="w-3.5 h-3.5 text-amber-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
 <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
 </svg>
 <span>{tr(lang, 'formula')}</span>
 </button>

 <button
        type="button"
        onclick={exportJson}
        class="flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-800/80 px-2.5 sm:px-3 py-1 sm:py-1.5 text-[11px] sm:text-xs font-semibold text-slate-200 hover:bg-slate-700 transition shadow-sm whitespace-nowrap cursor-pointer"
        title={lang === 'en' ? 'Download current collection as JSON' : 'Скачать данные текущей коллекции в JSON'}
      >
 <svg class="w-3.5 h-3.5 text-indigo-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" /></svg>
 <span>JSON</span>
 </button>

 <button
        type="button"
        onclick={exportXml}
        class="flex items-center gap-1 rounded-xl border border-indigo-700/60 bg-indigo-950/60 px-2.5 sm:px-3 py-1 sm:py-1.5 text-[11px] sm:text-xs font-semibold text-indigo-300 hover:bg-indigo-900/80 transition shadow-sm whitespace-nowrap cursor-pointer"
        title={lang === 'en' ? 'Download MyAnimeList XML export' : 'Скачать XML экспорт текущей коллекции для MyAnimeList'}
      >
 <svg class="w-3.5 h-3.5 text-indigo-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" /></svg>
 <span>{tr(lang, 'exportXml')}</span>
 </button>
 </div>
 </div>
</header>
