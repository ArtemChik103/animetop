<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { downloadAnimeCardPng } from '../utils/exportCard.js';
  import { tr } from '../utils/i18n.js';
  import ModalAspectsTab from './modal/ModalAspectsTab.svelte';
  import ModalConsensusTab from './modal/ModalConsensusTab.svelte';
  import ModalCulturalTab from './modal/ModalCulturalTab.svelte';
  import ModalMetrologyTab from './modal/ModalMetrologyTab.svelte';
  import ModalOverviewTab from './modal/ModalOverviewTab.svelte';

  let { anime = null, animeList = [], lang = 'en', onSelectAnime = null, onClose = null } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let activeTab = $state('overview');
  let lastAnimeId = null;

  $effect(() => {
    const curId = anime?.id ?? null;
    if (curId && curId !== lastAnimeId) {
      lastAnimeId = curId;
      activeTab = 'overview';
    }
  });

  const TABS = $derived([
    { id: 'overview', label: tr(lang, 'modalTabOverview'), accent: 'indigo' },
    { id: 'aspects', label: tr(lang, 'modalTabAspects') },
    { id: 'stats', label: tr(lang, 'modalTabStats'), accent: 'cyan' },
    { id: 'franchise', label: tr(lang, 'modalTabFranchise') },
    { id: 'cultural', label: tr(lang, 'modalTabCultural') },
  ]);

  function tabClass(tab) {
    const isActive = activeTab === tab.id;
    return isActive
      ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white font-bold shadow-md'
      : 'bg-slate-800/70 text-slate-400 hover:text-slate-200 hover:bg-slate-800';
  }

  function formatEpisodes(label, total) {
    const raw = label || `${total || 12} ${lang === 'en' ? 'ep.' : 'эп.'}`;
    if (lang !== 'en') return raw;
    return String(raw)
      .replace(/(^|\s)эп\./g, '$1ep.')
      .replace(/Заверш[её]н/gi, 'Finished')
      .replace(/Онгоинг/gi, 'Airing')
      .replace(/Анонс/gi, 'Upcoming')
      .replace(/Фильм/gi, 'Movie');
  }

  function handleKeydown(e) {
    if (anime && e.key === 'Escape') {
      onClose?.();
    }
  }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if anime}
  <div class="fixed inset-0 z-[60] flex items-center justify-center p-3 sm:p-6 bg-slate-950/80 backdrop-blur-md overflow-y-auto">
    <button
      type="button"
      class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
      onclick={() => onClose?.()}
      aria-label={lang === 'en' ? 'Close modal' : 'Закрыть карточку'}
    ></button>
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="anime-modal-title"
      class="relative w-full max-w-4xl max-h-[90vh] overflow-y-auto rounded-3xl border border-slate-700/80 bg-slate-900 shadow-2xl text-slate-100 flex flex-col"
    >
      <button
        onclick={onClose}
        aria-label={lang === 'en' ? 'Close modal' : 'Закрыть карточку'}
        class="absolute top-4 right-4 z-10 flex h-9 w-9 items-center justify-center rounded-full bg-slate-800/80 text-slate-400 hover:bg-slate-700 hover:text-white transition"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>

      <!-- Hero Header -->
      <div class="p-5 sm:p-7 bg-gradient-to-b from-indigo-950/35 to-transparent border-b border-slate-800">
        <div class="flex flex-col sm:flex-row gap-5 items-start">
          <img
            src={anime.poster || anime.image}
            alt={anime.en}
            class="h-44 w-32 shrink-0 rounded-2xl object-cover border-2 border-slate-700 shadow-2xl bg-slate-900"
            referrerpolicy="no-referrer"
            onerror={(e) => handleImageError(e, anime.en, anime.primary_genre, anime.studio)}
          />

          <div class="flex-1 min-w-0 pr-6 sm:pr-10">
            <div class="flex flex-wrap items-center gap-2 mb-2">
              <span class="rounded-lg bg-indigo-500/20 text-indigo-300 font-mono text-xs font-bold px-2.5 py-1 border border-indigo-500/30">
                #{anime.rank ?? anime.global_rank ?? '—'}
              </span>
              {#if anime.is_donghua || anime.country === 'CN'}
                <span class="rounded bg-rose-500/15 text-rose-300 text-[11px] font-bold px-2 py-0.5 border border-rose-500/30">{lang === 'en' ? 'Donghua' : 'Дунхуа'}</span>
              {/if}
              <span class="text-xs text-slate-400 font-semibold uppercase">{anime.studio}</span>
              <span class="text-slate-600">•</span>
              <span class="text-xs text-slate-400">{formatEpisodes(anime.episodes_label, anime.episodes_total)}</span>
              {#if anime.is_hidden_gem}
                <span class="rounded bg-emerald-500/15 text-emerald-300 text-[11px] font-bold px-2 py-0.5 border border-emerald-500/30">{lang === 'en' ? 'Gem' : 'Находка'}</span>
              {/if}
              {#if anime.is_review_bombed}
                <span class="rounded bg-rose-500/15 text-rose-300 text-[11px] font-bold px-2 py-0.5 border border-rose-500/30">{lang === 'en' ? 'Polarized' : 'Спорный'}</span>
              {/if}
              {#if anime.mal_id || anime.id}
                <a
                  href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/anime/${anime.mal_id || anime.id}/`}
                  class="rounded bg-slate-800/80 hover:bg-slate-700 text-slate-200 hover:text-white text-[11px] font-medium px-2 py-0.5 border border-slate-700 transition"
                  title={lang === 'en' ? 'Open full title page' : 'Открыть страницу тайтла'}
                >
                  {lang === 'en' ? 'Title page' : 'Страница тайтла'}
                </a>
                <button
                  type="button"
                  onclick={() => downloadAnimeCardPng(anime, lang)}
                  class="rounded bg-slate-800/80 hover:bg-slate-700 text-emerald-300 text-[11px] font-medium px-2 py-0.5 border border-slate-700 transition cursor-pointer"
                  title={lang === 'en' ? 'Download share card (PNG 1200×630)' : 'Скачать карточку тайтла (PNG 1200×630)'}
                >
                  PNG 1200×630
                </button>
              {/if}
            </div>

            <h2 id="anime-modal-title" class="text-xl sm:text-2xl font-black text-white tracking-tight">{anime.en}</h2>
            {#if anime.ru && lang !== 'en'}
              <div class="text-sm text-slate-400 mt-0.5 font-medium">{anime.ru}</div>
            {/if}

            <div class="mt-4 flex flex-wrap gap-2.5">
              <div class="rounded-xl bg-emerald-950/70 border border-emerald-700/50 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-emerald-300">Honest CQI</div>
                <div class="text-xl font-black text-emerald-400 font-mono">{(anime.cqi_rank ?? anime.cqi)?.toFixed(2)}</div>
              </div>
              <div class="rounded-xl bg-slate-950/80 border border-slate-800 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-slate-400">MAL</div>
                <div class="text-xl font-bold text-slate-200 font-mono">{anime.mal_score?.toFixed(2)}</div>
              </div>
              <div class="rounded-xl bg-slate-950/80 border border-slate-800 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-slate-400">{lang === 'en' ? 'Delta' : 'Дельта'}</div>
                <div class="text-xl font-bold font-mono {anime.delta > 0 ? 'text-emerald-400' : anime.delta < 0 ? 'text-rose-400' : 'text-slate-300'}">
                  {anime.delta > 0 ? '+' : ''}{anime.delta?.toFixed(2)}
                </div>
              </div>
              <div class="rounded-xl bg-slate-950/80 border border-slate-800 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-slate-400">{lang === 'en' ? 'Retention' : 'Удержание'}</div>
                <div class="text-xl font-bold text-slate-200 font-mono">{anime.retention?.retention_rate != null ? `${anime.retention.retention_rate}%` : '—'}</div>
              </div>
            </div>

            <details class="mt-3 rounded-xl border border-slate-800 bg-slate-950/50 px-3 py-1.5 text-[11px] font-mono text-slate-400">
              <summary class="cursor-pointer font-sans font-semibold text-slate-300 hover:text-white select-none">
                {lang === 'en' ? 'Model diagnostics' : 'Технические метрики модели'}
              </summary>
              <div class="flex flex-wrap items-center gap-2 pt-2">
                <span>CQI: <strong class="text-slate-200">{anime.cqi?.toFixed(3)}</strong></span>
                <span>CQI_rank: <strong class="text-slate-200">{(anime.cqi_rank ?? anime.cqi)?.toFixed(3)}</strong></span>
                {#if anime.kemeny_rank}
                  <span>Kemeny: <strong class="text-purple-300">#{anime.kemeny_rank}</strong></span>
                {/if}
                {#if anime.confidence_tier}
                  <span>{lang === 'en' ? 'Confidence' : 'Надёжность'}: <strong class="text-slate-200">{anime.confidence_score ?? 0}/100 ({anime.confidence_tier})</strong></span>
                {/if}
                {#if anime.rev_shrink_w != null && Number(anime.rev_shrink_w) < 0.999}
                  <a href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/methodology/#eb-survival`} class="text-cyan-300 hover:underline">EB w_rev: {Math.round(Number(anime.rev_shrink_w) * 100)}%</a>
                {/if}
                {#if anime.rev_adj_raw != null && anime.rev_adj != null}
                  <a href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/methodology/#sort-bias`} class="text-slate-300 hover:underline">rev_adj: {Number(anime.rev_adj_raw) >= 0 ? '+' : ''}{Number(anime.rev_adj_raw).toFixed(3)} → {Number(anime.rev_adj) >= 0 ? '+' : ''}{Number(anime.rev_adj).toFixed(3)}</a>
                {/if}
                {#if anime.absa_disagreement != null}
                  <span class="text-amber-300">Qwen↔Gemini MAE: {Number(anime.absa_disagreement).toFixed(2)}</span>
                {/if}
              </div>
            </details>
          </div>
        </div>

        <div role="tablist" aria-label={lang === 'en' ? 'Title audit sections' : 'Разделы карточки тайтла'} class="mt-5 flex flex-nowrap overflow-x-auto gap-1.5 border-t border-slate-800/80 pt-3.5 text-[11px] font-semibold pb-0.5">
          {#each TABS as tab}
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === tab.id}
              onclick={() => activeTab = tab.id}
              class="shrink-0 rounded-lg px-3 py-1.5 transition cursor-pointer whitespace-nowrap {tabClass(tab)}"
            >
              {tab.label}
            </button>
          {/each}
        </div>
      </div>

      <!-- Tab Content Area -->
      <div role="tabpanel" class="p-5 sm:p-7 space-y-6">
        {#if activeTab === 'overview'}
          <ModalOverviewTab {anime} {animeList} {lang} {onSelectAnime} />
        {:else if activeTab === 'aspects'}
          <ModalAspectsTab {anime} {lang} />
        {:else if activeTab === 'stats'}
          <ModalMetrologyTab {anime} {lang} />
        {:else if activeTab === 'franchise'}
          <ModalConsensusTab {anime} {animeList} {lang} {onSelectAnime} />
        {:else if activeTab === 'cultural'}
          <ModalCulturalTab {anime} {lang} />
        {/if}
      </div>
    </div>
  </div>
{/if}
