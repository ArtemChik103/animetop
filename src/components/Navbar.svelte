<script>
  import SeasonSelector from './SeasonSelector.svelte';
  import { pluralizeTitles } from '../utils/formatters.js';
  import { tr } from '../utils/i18n.js';

  let {
    animeList = [],
    manifest = [],
    activeCollectionId = '2026-summer',
    activeCollectionLabel = 'Лето 2026',
    lang = 'en',
    onToggleLang = () => {},
    onSelectCollection = () => {},
    onPrefetchCollection = () => {},
    onOpenFormula = () => {}
  } = $props();

  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const lp = $derived(lang === 'en' ? '' : '/ru');
  let isMoreOpen = $state(false);
  let isExportOpen = $state(false);

  function closeMenus() {
    isMoreOpen = false;
    isExportOpen = false;
  }

  function handleKeydown(e) {
    if (e.key === 'Escape') closeMenus();
  }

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

<svelte:window onkeydown={handleKeydown} />

<header class="sticky top-0 z-40 border-b border-slate-800/90 bg-[#090d16]/95 sm:bg-[#090d16]/90 sm:backdrop-blur-xl">
  <div class="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 py-2 flex flex-wrap lg:flex-nowrap items-center justify-between gap-2">
    <!-- Brand -->
    <div class="flex items-center gap-2 shrink-0">
      <a href={`${basePrefix}${lp}/`} class="flex items-center gap-2 group">
        <span aria-hidden="true" class="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-500 text-white font-black text-base shadow-md shadow-indigo-500/20 shrink-0">
          A
        </span>
        <span class="text-sm sm:text-base font-black tracking-tight text-white group-hover:text-indigo-200 transition">AnimeTop</span>
      </a>
      <span class="hidden md:inline-block rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-300 border border-emerald-500/30 whitespace-nowrap">
        Honest CQI
      </span>
    </div>

    <!-- Season selector & Quick Stats -->
    <div class="flex items-center gap-2 shrink-0 order-3 lg:order-2 w-full sm:w-auto justify-between sm:justify-start">
      <SeasonSelector
        {manifest}
        {activeCollectionId}
        {lang}
        {onSelectCollection}
        {onPrefetchCollection}
      />
      <div class="hidden 2xl:flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1 text-[11px] text-slate-400">
        <span>{tr(lang, 'auditLabel')}: <strong class="text-white font-mono">{animeList.length}</strong> {pluralizeTitles(animeList.length, lang)}</span>
      </div>
    </div>

    <!-- Action Buttons -->
    <div class="flex items-center gap-1.5 shrink-0 justify-end order-2 lg:order-3">
      <!-- Explore Dropdown -->
      <div class="relative">
        <button
          type="button"
          onclick={() => { isExportOpen = false; isMoreOpen = !isMoreOpen; }}
          aria-expanded={isMoreOpen}
          class="relative z-50 inline-flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-900/90 hover:bg-slate-800 px-2.5 py-1.5 text-[11px] font-semibold text-slate-200 transition whitespace-nowrap cursor-pointer"
        >
          <span>{lang === 'en' ? 'Explore' : 'Разделы'}</span>
          <span class="text-[10px] opacity-75">▾</span>
        </button>
        {#if isMoreOpen}
          <button type="button" aria-label={lang === 'en' ? 'Close menu' : 'Закрыть меню'} class="fixed inset-0 z-40 cursor-default bg-transparent border-0" onclick={closeMenus}></button>
          <nav aria-label={lang === 'en' ? 'Sections' : 'Разделы сайта'} class="absolute left-0 sm:left-auto sm:right-0 mt-1.5 z-50 w-[min(15rem,calc(100vw-1.5rem))] rounded-2xl border border-slate-700 bg-[#0b1120] p-2 shadow-2xl text-xs space-y-1 max-h-[80vh] overflow-y-auto">
            <div class="px-2.5 pt-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">{lang === 'en' ? 'Discover' : 'Каталоги'}</div>
            <a href={`${basePrefix}${lp}/catalog/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{tr(lang, 'catalog')}</a>
            <a href={`${basePrefix}${lp}/reading/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{lang === 'en' ? 'Manga & Novels' : 'Манга и новеллы'}</a>
            <a href={`${basePrefix}${lp}/franchises/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{tr(lang, 'franchises')}</a>
            <a href={`${basePrefix}${lp}/creators/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{tr(lang, 'creators')}</a>
            <a href={`${basePrefix}${lp}/movers/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{lang === 'en' ? 'Weekly Movers' : 'Сдвиги недели'}</a>
            <a href={`${basePrefix}${lp}/retro-2026/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{lang === 'en' ? '2026 Year in Review' : 'Итоги 2026 года'}</a>
            <a href={`${basePrefix}${lp}/winter-2027/`} class="block rounded-lg px-2.5 py-1.5 text-slate-100 hover:bg-slate-800 font-medium">{lang === 'en' ? 'Winter 2027 Forecast' : 'Прогноз Зима 2027'}</a>

            <div class="my-1 border-t border-slate-800"></div>
            <div class="px-2.5 pt-0.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">{lang === 'en' ? 'Interactive' : 'Интерактив'}</div>
            <a href={`${basePrefix}${lp}/dna/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{lang === 'en' ? 'Anime DNA & Roulette' : 'Anime DNA и рулетка'}</a>
            <a href={`${basePrefix}${lp}/versus/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{lang === 'en' ? '1v1 Arena & Quiz' : 'Арена 1v1 и квиз'}</a>
            <a href={`${basePrefix}${lp}/tierlist/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{lang === 'en' ? 'Tier-List Maker' : 'Конструктор тир-листов'}</a>
            <a href={`${basePrefix}${lp}/explore/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{lang === 'en' ? '5D Similarity Graph' : 'Граф похожих аниме'}</a>

            <div class="my-1 border-t border-slate-800"></div>
            <div class="px-2.5 pt-0.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">{lang === 'en' ? 'Research' : 'Аналитика'}</div>
            <a href={`${basePrefix}${lp}/methodology/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{lang === 'en' ? 'Why Not Raw MAL?' : 'Почему не MAL?'}</a>
            <a href={`${basePrefix}${lp}/insights/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{lang === 'en' ? 'Genres & Eras Map' : 'Карта жанров и эпох'}</a>
            <a href={`${basePrefix}${lp}/lab/`} class="block rounded-lg px-2.5 py-1.5 text-slate-200 hover:bg-slate-800">{tr(lang, 'lab')}</a>

            <div class="my-1 border-t border-slate-800"></div>
            <a href={`${basePrefix}${lp}/developers/`} class="block rounded-lg px-2.5 py-1.5 text-slate-300 hover:bg-slate-800">{lang === 'en' ? 'API & Embeds' : 'API и виджеты'}</a>
            <a href={`${basePrefix}${lp}/privacy/`} class="block rounded-lg px-2.5 py-1.5 text-slate-400 hover:bg-slate-800">{lang === 'en' ? 'Privacy Policy' : 'Приватность'}</a>
          </nav>
        {/if}
      </div>

      <!-- Language Toggle -->
      <button
        type="button"
        onclick={onToggleLang}
        class="inline-flex items-center rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2 py-1.5 text-[11px] font-mono font-bold text-slate-200 transition cursor-pointer"
        title={lang === 'en' ? 'Switch language to Russian' : 'Переключить язык на английский'}
      >
        {lang === 'ru' ? 'EN' : 'RU'}
      </button>

      <!-- Formula Button -->
      <button
        id="openFormulaBtn"
        type="button"
        onclick={onOpenFormula}
        class="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2.5 py-1.5 text-[11px] font-semibold text-amber-300 transition whitespace-nowrap cursor-pointer"
        title={lang === 'en' ? 'Open Honest CQI methodology & formulas' : 'Открыть методологию и формулы Honest CQI'}
      >
        <svg class="w-3.5 h-3.5 text-amber-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
        </svg>
        <span class="hidden sm:inline">{tr(lang, 'formula')}</span>
        <span class="sm:hidden">CQI</span>
      </button>

      <!-- Export Popover (tucks JSON + XML away from the main navbar!) -->
      <div class="relative">
        <button
          type="button"
          onclick={() => { isMoreOpen = false; isExportOpen = !isExportOpen; }}
          aria-expanded={isExportOpen}
          aria-label={lang === 'en' ? 'Export collection' : 'Экспорт коллекции'}
          title={lang === 'en' ? 'Download collection (JSON / MAL XML)' : 'Скачать коллекцию (JSON / MAL XML)'}
          class="relative z-50 inline-flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-900/90 hover:bg-slate-800 px-2 py-1.5 text-[11px] font-semibold text-slate-300 transition whitespace-nowrap cursor-pointer"
        >
          <svg class="w-3.5 h-3.5 text-indigo-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" /></svg>
          <span class="hidden sm:inline">{lang === 'en' ? 'Export' : 'Экспорт'}</span>
        </button>
        {#if isExportOpen}
          <button type="button" aria-label={lang === 'en' ? 'Close export menu' : 'Закрыть меню экспорта'} class="fixed inset-0 z-40 cursor-default bg-transparent border-0" onclick={closeMenus}></button>
          <div class="absolute right-0 mt-1.5 z-50 w-44 rounded-xl border border-slate-700 bg-[#0b1120] p-1.5 shadow-2xl text-xs space-y-1">
            <button
              type="button"
              onclick={() => { exportJson(); closeMenus(); }}
              class="w-full text-left flex items-center gap-2 rounded-lg px-2.5 py-2 text-slate-200 hover:bg-slate-800 font-medium cursor-pointer"
              title={lang === 'en' ? 'Download current collection as JSON' : 'Скачать данные текущей коллекции в JSON'}
            >
              <span class="font-mono text-[10px] text-indigo-300">JSON</span>
              <span>{lang === 'en' ? 'Collection data' : 'Данные коллекции'}</span>
            </button>
            <button
              type="button"
              onclick={() => { exportXml(); closeMenus(); }}
              class="w-full text-left flex items-center gap-2 rounded-lg px-2.5 py-2 text-slate-200 hover:bg-slate-800 font-medium cursor-pointer"
              title={lang === 'en' ? 'Download MyAnimeList XML export' : 'Скачать XML экспорт текущей коллекции для MyAnimeList'}
            >
              <span class="font-mono text-[10px] text-emerald-300">XML</span>
              <span>{tr(lang, 'exportXml')}</span>
            </button>
          </div>
        {/if}
      </div>
    </div>
  </div>
</header>
