<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { downloadAnimeCardPng } from '../utils/exportCard.js';
  import { tr } from '../utils/i18n.js';
  import ModalAspectsTab from './modal/ModalAspectsTab.svelte';
  import ModalConsensusTab from './modal/ModalConsensusTab.svelte';
  import ModalCulturalTab from './modal/ModalCulturalTab.svelte';
  import ModalMetrologyTab from './modal/ModalMetrologyTab.svelte';
  import ModalOverviewTab from './modal/ModalOverviewTab.svelte';

  let { anime = null, animeList = [], lang = 'ru', onSelectAnime = null, onClose = null } = $props();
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
      <div class="p-6 sm:p-8 bg-gradient-to-b from-indigo-950/40 to-transparent border-b border-slate-800">
        <div class="flex flex-col sm:flex-row gap-5 items-start">
          <img
            src={anime.poster || anime.image}
            alt={anime.en}
            class="h-44 w-32 shrink-0 rounded-2xl object-cover border-2 border-slate-700 shadow-2xl bg-slate-900"
            referrerpolicy="no-referrer"
            onerror={(e) => handleImageError(e, anime.en, anime.primary_genre, anime.studio)}
          />

          <div class="flex-1 min-w-0">
            <div class="flex flex-wrap items-center gap-2 mb-2">
              <span class="rounded-lg bg-indigo-500/20 text-indigo-300 font-mono text-xs font-bold px-2.5 py-1 border border-indigo-500/30">
                {lang === 'en' ? `Rank #${anime.rank}` : `Ранг #${anime.rank}`}
              </span>
              {#if anime.is_donghua || anime.country === 'CN'}
                <span class="rounded bg-rose-500/20 text-rose-300 text-xs font-bold px-2 py-0.5 border border-rose-500/40">{lang === 'en' ? 'DONGHUA (CN)' : 'ДУНХУА (CN)'}</span>
              {/if}
              {#if anime.confidence_tier}
                {@const ct = anime.confidence_tier}
                {@const cs = anime.confidence_score ?? 0}
                <span class="rounded px-2 py-0.5 text-[10px] font-mono font-bold border {ct === 'high' ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40' : ct === 'medium' ? 'bg-amber-500/15 text-amber-300 border-amber-500/40' : 'bg-slate-800 text-slate-300 border-slate-600'}">
                  {lang === 'en' ? `Conf ${cs}/100` : `Надёжн. ${cs}/100`}
                </span>
              {/if}
              <span class="text-xs text-slate-400 font-semibold uppercase">{anime.studio}</span>
              <span class="text-slate-600">•</span>
              <span class="text-xs text-slate-400">{anime.episodes_label || `${anime.episodes_total || 12} эп.`}</span>
              {#if anime.is_dpp_diverse_pick}
                <span class="rounded bg-indigo-500/20 text-indigo-300 text-xs font-bold px-2 py-0.5 border border-indigo-500/40">DPP PICK</span>
              {/if}
              {#if anime.is_hidden_gem}
                <span class="rounded bg-emerald-500/20 text-emerald-400 text-xs font-bold px-2 py-0.5 border border-emerald-500/40">GEM</span>
              {/if}
              {#if anime.is_review_bombed}
                <span class="rounded bg-rose-500/20 text-rose-400 text-xs font-bold px-2 py-0.5 border border-rose-500/40">WAR</span>
              {/if}
              {#if anime.mal_id || anime.id}
                <a
                  href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${anime.mal_id || anime.id}/`}
                  class="rounded bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white text-[10px] font-mono px-2 py-0.5 border border-slate-700 transition"
                  title={lang === 'en' ? 'Open permanent SEO page for this title' : 'Открыть постоянную SEO-страницу тайтла'}
                >
                  {lang === 'en' ? `Page /anime/${anime.mal_id || anime.id} ↗` : `Страница /anime/${anime.mal_id || anime.id} ↗`}
                </a>
                <button
                  type="button"
                  onclick={() => downloadAnimeCardPng(anime, lang)}
                  class="rounded bg-emerald-950/70 hover:bg-emerald-900/70 text-emerald-300 text-[10px] font-mono font-bold px-2 py-0.5 border border-emerald-700/60 transition cursor-pointer"
                >
                  PNG 1200×630
                </button>
              {/if}
            </div>

            <h2 id="anime-modal-title" class="text-xl sm:text-2xl font-black text-white tracking-tight">{anime.en}</h2>
            {#if anime.ru}
              <div class="text-sm text-slate-400 mt-0.5 font-medium">{anime.ru}</div>
            {/if}

            <div class="mt-4 flex flex-wrap gap-3">
              <div class="rounded-xl bg-emerald-950/80 border border-emerald-700/60 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-emerald-300">Honest CQI</div>
                <div class="text-xl font-black text-emerald-400 font-mono">{anime.cqi?.toFixed(3)}</div>
              </div>
              <div class="rounded-xl bg-cyan-950/70 border border-cyan-700/50 px-3 py-1.5 text-center" title="Консервативный ранг-скор с поправкой на возраст">
                <div class="text-[10px] uppercase font-bold text-cyan-300">CQI_rank</div>
                <div class="text-xl font-black text-cyan-300 font-mono">{(anime.cqi_rank ?? anime.cqi)?.toFixed(3)}</div>
              </div>
              {#if anime.kemeny_rank}
                <div class="rounded-xl bg-purple-950/80 border border-purple-700/60 px-3 py-1.5 text-center" title="Ранг Кондорсе Kemeny-Young">
                  <div class="text-[10px] uppercase font-bold text-purple-300">Kemeny</div>
                  <div class="text-xl font-black text-purple-300 font-mono">#{anime.kemeny_rank}</div>
                </div>
              {/if}
              <div class="rounded-xl bg-slate-950/80 border border-slate-800 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-slate-400">MAL</div>
                <div class="text-xl font-bold text-slate-200 font-mono">{anime.mal_score?.toFixed(2)}</div>
              </div>
              <div class="rounded-xl bg-slate-950/80 border border-slate-800 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-slate-400">{lang === 'en' ? 'Delta' : 'Дельта'}</div>
                <div class="text-xl font-bold font-mono {anime.delta > 0 ? 'text-emerald-400' : anime.delta < 0 ? 'text-rose-400' : 'text-slate-300'}">
                  {anime.delta > 0 ? '+' : ''}{anime.delta?.toFixed(3)}
                </div>
              </div>
              <div class="rounded-xl bg-slate-950/80 border border-slate-800 px-3 py-1.5 text-center">
                <div class="text-[10px] uppercase font-bold text-slate-400">{lang === 'en' ? 'Retention' : 'Удержание'}</div>
                <div class="text-xl font-bold text-slate-200 font-mono">{anime.retention?.retention_rate}%</div>
              </div>
            </div>

            {#if (anime.rev_shrink_w != null && Number(anime.rev_shrink_w) < 0.999) || anime.absa_disagreement != null}
              <div class="mt-2.5 flex flex-wrap items-center gap-2 text-[11px] font-mono">
                {#if anime.rev_shrink_w != null && Number(anime.rev_shrink_w) < 0.999}
                  <a
                    href={`${basePrefix}${lang === 'en' ? '/en' : ''}/methodology/#eb-survival`}
                    class="rounded-lg border border-cyan-800/50 bg-cyan-950/40 hover:border-cyan-500/70 px-2 py-0.5 text-cyan-300 transition"
                    title={lang === 'en' ? 'EB shrinkage weight for rev_adj (eb_log_members, k=3.0) — click to read why' : 'Вес EB-сжатия rev_adj (eb_log_members, k=3.0) — открыть объяснение'}
                  >
                    EB w_rev: {Math.round(Number(anime.rev_shrink_w) * 100)}% ?
                  </a>
                  {#if anime.rev_adj_raw != null && anime.rev_adj != null}
                    <a
                      href={`${basePrefix}${lang === 'en' ? '/en' : ''}/methodology/#sort-bias`}
                      class="text-slate-400 hover:text-cyan-300 transition"
                      title={lang === 'en' ? 'Computed strictly from chronological sort=newest MAL reviews — click to read why' : 'Считается строго по хронологическим рецензиям sort=newest — открыть объяснение'}
                    >
                      rev_adj: {Number(anime.rev_adj_raw) >= 0 ? '+' : ''}{Number(anime.rev_adj_raw).toFixed(3)} → <strong class="text-slate-200">{Number(anime.rev_adj) >= 0 ? '+' : ''}{Number(anime.rev_adj).toFixed(3)}</strong> ?
                    </a>
                  {/if}
                {/if}
                {#if anime.absa_disagreement != null}
                  {@const d = Number(anime.absa_disagreement)}
                  <span class="rounded-lg border px-2 py-0.5 {d < 0.5 ? 'border-emerald-700/60 bg-emerald-950/40 text-emerald-300' : d <= 0.85 ? 'border-cyan-700/60 bg-cyan-950/40 text-cyan-300' : 'border-amber-700/60 bg-amber-950/40 text-amber-300'}">
                    Qwen↔Gemini MAE: {d.toFixed(2)}
                  </span>
                {/if}
              </div>
            {/if}
          </div>
        </div>

        <div class="mt-6 flex flex-wrap gap-1.5 border-t border-slate-800/80 pt-4 text-[11px] font-semibold">
          {#each TABS as tab}
            <button type="button" onclick={() => activeTab = tab.id} class="rounded-lg px-2.5 py-1.5 transition cursor-pointer whitespace-nowrap {tabClass(tab)}">
              {tab.label}
            </button>
          {/each}
        </div>
      </div>

      <!-- Tab Content Area -->
      <div class="p-6 sm:p-8 space-y-6">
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
