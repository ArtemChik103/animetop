<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { cleanBadgeText } from '../utils/formatters.js';

  let {
    animeList = [],
    density = 'comfortable', // 'compact' | 'comfortable' | 'detailed'
    lang = 'ru',
    bookmarks = [],
    compareIds = [],
    onSelectAnime = null,
    onToggleBookmark = null,
    onToggleCompare = null,
    onResetFilters = null
  } = $props();

  function aspectVal(aspects, key) {
    const v = aspects?.[key];
    if (v === undefined || v === null) return lang === 'en' ? 'N/A' : 'Н/Д';
    const num = typeof v === 'object' ? v.score : v;
    if (num === undefined || num === null) return lang === 'en' ? 'N/A' : 'Н/Д';
    return Number(num).toFixed(1);
  }

  function showForecastRow(item) {
    return Math.abs((item.cqi ?? 0) - (item.cqi_rank ?? item.cqi ?? 0)) >= 0.03;
  }

  function showHourglass(item) {
    return showForecastRow(item);
  }

  function displayDelta(item) {
    if (showForecastRow(item)) return Number(item.delta ?? 0);
    return Number((item.cqi_rank ?? item.cqi ?? 0).toFixed(2)) - Number((item.mal_score ?? 0).toFixed(2));
  }
</script>

{#if animeList.length === 0}
  <div class="rounded-2xl border border-slate-800 bg-slate-900/80 p-12 text-center shadow-xl">
    <div class="text-sm font-bold text-slate-300">{lang === 'en' ? 'No titles match these filters' : 'По выбранным фильтрам тайтлы не найдены'}</div>
    <p class="text-xs text-slate-400 mt-1">{lang === 'en' ? 'Try changing the search query or resetting filters.' : 'Попробуйте изменить поисковый запрос или сбросить фильтры.'}</p>
    {#if onResetFilters}
      <button
        type="button"
        onclick={onResetFilters}
        class="mt-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-xs font-semibold text-white transition cursor-pointer"
      >
        {lang === 'en' ? 'Reset all filters' : 'Сбросить все фильтры'}
      </button>
    {/if}
  </div>
{:else}
  <div class="grid gap-4 {density === 'compact' ? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4' : density === 'detailed' ? 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3' : 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3'}">
    {#each animeList as item, idx (item.id)}
      {@const isBookmarked = bookmarks.includes(item.id)}
      {@const isCompared = compareIds.includes(item.id)}

      <div class="perf-card group relative rounded-2xl border border-slate-800/80 bg-slate-900/80 p-4 shadow-xl backdrop-blur-sm transition duration-200 hover:-translate-y-1 hover:border-slate-700 hover:shadow-indigo-500/10 flex flex-col justify-between">
        <div>
          <!-- Top row: Rank badge + Badges + Actions -->
          <div class="flex items-center justify-between gap-2 mb-3">
            <div class="flex flex-wrap items-center gap-1.5">
              <span class="inline-flex h-6 w-6 items-center justify-center rounded-lg font-mono text-xs font-black {item.rank === 1 ? 'bg-amber-400 text-slate-950' : item.rank === 2 ? 'bg-slate-300 text-slate-950' : item.rank === 3 ? 'bg-amber-600 text-white' : 'bg-slate-800 text-slate-300'}">
                #{item.rank}
              </span>
              {#if item.is_donghua || item.country === 'CN'}
                <span class="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] font-bold text-rose-300 border border-rose-500/40" title={lang === 'en' ? 'Chinese animation (Donghua)' : 'Китайская анимация (Дунхуа)'}>{lang === 'en' ? 'DONGHUA' : 'ДУНХУА'}</span>
              {/if}
              {#if item.is_dpp_diverse_pick}
                <span class="rounded bg-indigo-500/20 px-1.5 py-0.5 text-[10px] font-bold text-indigo-300 border border-indigo-500/40">DPP</span>
              {/if}
              {#if item.is_hidden_gem}
                <span class="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-400 border border-emerald-500/40">GEM</span>
              {/if}
              {#if item.is_review_bombed}
                <span class="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] font-bold text-rose-400 border border-rose-500/40" title="Аномальная поляризация оценок">WAR</span>
              {/if}
            </div>

            <!-- Quick actions -->
            <div class="flex items-center gap-1 shrink-0">
              <button
                type="button"
                onclick={() => onToggleBookmark && onToggleBookmark(item.id)}
                class="p-1.5 rounded-lg border transition cursor-pointer {isBookmarked ? 'bg-amber-400/20 text-amber-300 border-amber-400/40' : 'bg-slate-800/50 text-slate-400 border-slate-700/50 hover:text-white'}"
                title={isBookmarked ? "Удалить из закладок" : "В закладки"}
              >
                <svg class="w-3.5 h-3.5" fill={isBookmarked ? "currentColor" : "none"} stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" /></svg>
              </button>
              <button
                type="button"
                onclick={() => onToggleCompare && onToggleCompare(item.id)}
                class="p-1.5 rounded-lg border transition cursor-pointer {isCompared ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-800/50 text-slate-400 border-slate-700/50 hover:text-white'}"
                title={isCompared ? "Убрать из сравнения" : "Сравнить"}
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" /></svg>
              </button>
            </div>
          </div>

          <!-- Poster + Info -->
          <div class="flex gap-3">
            <button
              type="button"
              onclick={() => onSelectAnime && onSelectAnime(item)}
              aria-label={`Открыть ${item.en}`}
              class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-xl overflow-hidden"
            >
              <img
                src={item.poster || item.image}
                alt={item.en}
                width="80"
                height="112"
                class="h-28 w-20 block object-cover border border-slate-700/80 shadow-md group-hover:border-indigo-500/50 transition bg-slate-900 rounded-xl"
                loading={idx < 3 ? 'eager' : 'lazy'}
                decoding="async"
                fetchpriority={idx === 0 ? 'high' : undefined}
                referrerpolicy="no-referrer"
                onerror={(e) => handleImageError(e, item.en, item.primary_genre, item.studio)}
              />
            </button>

            <div class="min-w-0 flex-1">
              <div class="text-[11px] font-semibold text-indigo-400 uppercase tracking-wide truncate">
                {item.studio} • {item.format_type || 'TV'}
              </div>
              <h3 class="mt-0.5">
                <button
                  type="button"
                  class="text-left text-sm font-bold text-white group-hover:text-indigo-300 transition line-clamp-2 cursor-pointer bg-transparent border-0 p-0"
                  onclick={() => onSelectAnime && onSelectAnime(item)}
                >
                  {item.en}
                </button>
              </h3>
              {#if item.ru}
                <div class="text-xs text-slate-400 line-clamp-1 mt-0.5">{item.ru}</div>
              {/if}

              <!-- Score Pill Block -->
              <div class="mt-2.5 flex flex-wrap items-center gap-1.5">
                <div class="rounded-lg bg-emerald-950/70 border border-emerald-700/50 px-2 py-1 text-center" title={item.ci_95 ? `Ранг CQI: ${(item.cqi_rank ?? item.cqi)?.toFixed(2)} | Прогноз: ${item.cqi?.toFixed(2)} [${item.ci_95[0]?.toFixed(2)}, ${item.ci_95[1]?.toFixed(2)}]` : 'Ранжирующий скор CQI_rank'}>
                  <div class="text-[9px] uppercase font-bold text-emerald-300">
                    Ранг CQI {showHourglass(item) ? '⏳' : ''}
                  </div>
                  <div class="text-sm font-black text-emerald-400 font-mono">{(item.cqi_rank ?? item.cqi)?.toFixed(2)}</div>
                  {#if showForecastRow(item)}
                    <div class="text-[9px] font-mono text-emerald-200/75">прогноз {item.cqi?.toFixed(2)}</div>
                  {/if}
                </div>
                {#if item.kemeny_rank}
                  <div class="rounded-lg bg-purple-950/50 border border-purple-800/40 px-2 py-1 text-center" title="Кондорсе ранг Kemeny-Young">
                    <div class="text-[9px] uppercase font-bold text-purple-300">Kemeny</div>
                    <div class="text-sm font-bold text-purple-200 font-mono">#{item.kemeny_rank}</div>
                  </div>
                {/if}
                <div class="rounded-lg bg-slate-950/70 border border-slate-800 px-2 py-1 text-center">
                  <div class="text-[9px] uppercase font-bold text-slate-400">MAL</div>
                  <div class="text-sm font-bold text-slate-200 font-mono">{item.mal_score?.toFixed(2)}</div>
                </div>
                <div class="rounded-lg bg-slate-950/70 border border-slate-800 px-2 py-1 text-center" title={`Дельта прогноза к MAL: ${(item.delta ?? 0) > 0 ? '+' : ''}${(item.delta ?? 0).toFixed(3)}`}>
                  <div class="text-[9px] uppercase font-bold text-slate-400">Δ Дельта</div>
                  <div class="text-sm font-bold font-mono {displayDelta(item) > 0.001 ? 'text-emerald-400' : displayDelta(item) < -0.001 ? 'text-rose-400' : 'text-slate-400'}">
                    {displayDelta(item) > 0.001 ? '+' : ''}{displayDelta(item).toFixed(2)}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Additional info for Comfortable and Detailed modes -->
          {#if density !== 'compact'}
            <div class="mt-3.5 pt-3 border-t border-slate-800/80 space-y-2">
              <!-- Retention & CRI -->
              <div class="flex items-center justify-between text-xs gap-2">
                <div class="flex items-center gap-1.5 text-slate-400">
                  <span>Удержание:</span>
                  <span class="font-bold text-slate-200">{item.retention?.retention_rate}%</span>
                </div>
                <div>
                  <span class="rounded bg-slate-800/80 px-2 py-0.5 text-[10px] text-slate-300 border border-slate-700/60 font-mono whitespace-nowrap">
                    {cleanBadgeText(item.cultural?.badge) || 'CRI 1.0'}
                  </span>
                </div>
              </div>

              <!-- EDT Badge -->
              {#if item.edt}
                <div class="rounded-lg px-2.5 py-1 text-[11px] {item.edt.edt_regime === 'POSITIVE_DISCONFIRMATION' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-800/40' : item.edt.edt_regime === 'NEGATIVE_DISCONFIRMATION' ? 'bg-rose-950/40 text-rose-300 border border-rose-800/40' : 'bg-slate-950/40 text-slate-400 border border-slate-800/60'}">
                  {cleanBadgeText(item.edt.status_badge)}
                </div>
              {/if}

              <!-- Detailed mode: Aspect bars & Quotes -->
              {#if density === 'detailed' && item.aspects}
                <div class="space-y-1 pt-1">
                  <div class="text-[10px] font-bold uppercase tracking-wider text-slate-500">Оценки по аспектам</div>
                  <div class="grid grid-cols-2 gap-1.5 text-[11px]">
                    <div class="flex justify-between bg-slate-950/50 px-2 py-0.5 rounded border border-slate-800">
                      <span class="text-slate-400">Сюжет</span>
                      <span class="font-bold text-indigo-300">{aspectVal(item.aspects, 'plot')}</span>
                    </div>
                    <div class="flex justify-between bg-slate-950/50 px-2 py-0.5 rounded border border-slate-800">
                      <span class="text-slate-400">Анимация</span>
                      <span class="font-bold text-indigo-300">{aspectVal(item.aspects, 'animation')}</span>
                    </div>
                    <div class="flex justify-between bg-slate-950/50 px-2 py-0.5 rounded border border-slate-800">
                      <span class="text-slate-400">Звук</span>
                      <span class="font-bold text-indigo-300">{aspectVal(item.aspects, 'sound')}</span>
                    </div>
                    <div class="flex justify-between bg-slate-950/50 px-2 py-0.5 rounded border border-slate-800">
                      <span class="text-slate-400">Персонажи</span>
                      <span class="font-bold text-indigo-300">{aspectVal(item.aspects, 'characters')}</span>
                    </div>
                  </div>
                </div>

                {#if item.quote}
                  <div class="rounded-lg bg-slate-950/60 p-2 text-[11px] text-slate-300 italic border-l-2 border-indigo-500 line-clamp-2">
                    "{item.quote}"
                  </div>
                {/if}
              {/if}
            </div>
          {/if}
        </div>

        <!-- Card footer button -->
        <div class="mt-4 pt-3 border-t border-slate-800/80">
          <button
            type="button"
            onclick={() => onSelectAnime && onSelectAnime(item)}
            class="w-full rounded-xl bg-slate-800/90 py-1.5 text-xs font-semibold text-indigo-300 hover:bg-indigo-600 hover:text-white transition shadow-sm cursor-pointer"
          >
            Полный аудит тайтла →
          </button>
        </div>
      </div>
    {/each}
  </div>
{/if}
