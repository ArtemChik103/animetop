<script>
  import { onMount, untrack } from 'svelte';
  import { handleImageError } from '../utils/imageFallback.js';
  import { loadReadingText, mergeReadingText } from '../utils/readingLiteLoader.js';

  let { initialItems = [], manifest = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');

  let items = $state(untrack(() => initialItems));
  let activeCategory = $state('all'); // 'all' | 'manga' | 'light_novel' | 'manhwa' | 'manhua' | 'web_novel'
  let statusFilter = $state('all'); // 'all' | 'FINISHED' | 'RELEASING' | 'HIATUS' | 'CANCELLED'
  let confFilter = $state('all'); // 'all' | 'no_low' | 'high'
  let adaptedOnly = $state(false);
  let unadaptedOnly = $state(false);
  let absaOnly = $state(false);
  let sortBy = $state('cqi'); // 'cqi' | 'ref' | 'east' | 'adapt' | 'pop'
  let search = $state('');
  let showCount = $state(60);

  const CAT_LABELS = $derived({
    all: isEn ? 'All Formats' : 'Все форматы',
    manga: isEn ? 'Manga (JP)' : 'Манга (JP)',
    light_novel: isEn ? 'Light Novels (JP)' : 'Ранобэ (JP)',
    manhwa: isEn ? 'Manhwa (KR)' : 'Манхва (KR)',
    manhua: isEn ? 'Manhua (CN)' : 'Маньхуа (CN)',
    web_novel: isEn ? 'Web Novels' : 'Web Novel',
  });

  const CAT_COLORS = {
    manga: 'border-cyan-500/40 bg-cyan-950/50 text-cyan-300',
    light_novel: 'border-amber-500/40 bg-amber-950/50 text-amber-300',
    manhwa: 'border-rose-500/40 bg-rose-950/50 text-rose-300',
    manhua: 'border-emerald-500/40 bg-emerald-950/50 text-emerald-300',
    web_novel: 'border-fuchsia-500/40 bg-fuchsia-950/50 text-fuchsia-300',
  };

  onMount(async () => {
    const total = Number(manifest?.total_titles || 0);
    const textPromise = loadReadingText(basePrefix);
    if (items.length < total) {
      try {
        const res = await fetch(`${basePrefix}/data/reading_lite.json`);
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data) && data.length > 0) items = data;
        }
      } catch {
        // ignore fetch error
      }
    }
    const textMap = await textPromise;
    if (textMap && Object.keys(textMap).length > 0) {
      items = mergeReadingText(items, textMap);
    }
  });

  let filtered = $derived.by(() => {
    const q = search.trim().toLowerCase();
    const out = items.filter((it) => {
      if (activeCategory !== 'all' && it.reading_category !== activeCategory) return false;
      if (statusFilter !== 'all' && it.status !== statusFilter) return false;
      if (confFilter === 'high' && it.confidence_tier !== 'high') return false;
      if (confFilter === 'no_low' && it.confidence_tier === 'low') return false;
      if (adaptedOnly && !it.anime_adaptation) return false;
      if (unadaptedOnly && it.anime_adaptation) return false;
      if (absaOnly && !it.aspects && !it.why_loved) return false;
      if (q) {
        const hay = `${it.en || ''} ${it.romaji || ''} ${it.ru || ''} ${(it.genres || []).join(' ')} ${(it.tags_top || []).join(' ')}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    return out.sort((a, b) => {
      if (sortBy === 'ref') return Number(b.ref_score ?? 0) - Number(a.ref_score ?? 0);
      if (sortBy === 'pop') return Number(b.popularity ?? 0) - Number(a.popularity ?? 0);
      if (sortBy === 'east') {
        const da = (a.east_z ?? -9) - (a.west_z ?? 0);
        const db = (b.east_z ?? -9) - (b.west_z ?? 0);
        return db - da;
      }
      if (sortBy === 'adapt') {
        return Number(a.adaptation_delta ?? 9) - Number(b.adaptation_delta ?? 9);
      }
      return Number(b.cqi_rank ?? b.cqi ?? 0) - Number(a.cqi_rank ?? a.cqi ?? 0);
    });
  });

  const STATUS_LABELS = $derived({
    FINISHED: isEn ? 'Finished' : 'Завершено',
    RELEASING: isEn ? 'Releasing' : 'Выходит',
    HIATUS: isEn ? 'Hiatus' : 'Пауза',
    CANCELLED: isEn ? 'Cancelled' : 'Отменено',
  });

  function getPlatScore(it, pk) {
    const val = it.platform_scores?.[pk] ?? it.platforms?.[pk]?.score;
    const num = Number(val);
    return Number.isFinite(num) && num > 0 ? num : null;
  }

  /** @param {string} rel */
  function resolvePoster(rel) {
    if (!rel) return '';
    return rel.startsWith('/') ? `${basePrefix}${rel}` : rel;
  }
</script>

<div class="space-y-5">
  <!-- Category Tabs -->
  <div class="flex flex-wrap gap-2">
    {#each ['all', 'manga', 'light_novel', 'manhwa', 'manhua', 'web_novel'] as cid (cid)}
      {@const cnt = cid === 'all' ? (manifest?.total_titles || items.length) : (manifest?.categories?.[cid] ?? items.filter((x) => x.reading_category === cid).length)}
      <button
        type="button"
        onclick={() => { activeCategory = cid; showCount = 60; }}
        class="rounded-xl border px-3.5 py-2 text-xs font-bold transition cursor-pointer {activeCategory === cid ? 'border-amber-400 bg-amber-500/20 text-white shadow' : 'border-slate-700 bg-slate-900/80 text-slate-300 hover:border-slate-500'}"
      >
        {CAT_LABELS[cid]}
        <span class="ml-1.5 font-mono text-[10px] opacity-80">{cnt}</span>
      </button>
    {/each}
    <button
      type="button"
      id="reading-unadapted-showcase-btn"
      onclick={() => {
        unadaptedOnly = !unadaptedOnly;
        if (unadaptedOnly) { adaptedOnly = false; sortBy = 'cqi'; }
        showCount = 60;
      }}
      class="rounded-xl border px-3.5 py-2 text-xs font-bold transition cursor-pointer {unadaptedOnly ? 'border-fuchsia-400 bg-fuchsia-500/25 text-white shadow' : 'border-fuchsia-700/60 bg-fuchsia-950/40 text-fuchsia-200 hover:border-fuchsia-400'}"
    >
      {isEn ? 'Top Unadapted' : 'Без экранизации'}
      <span class="ml-1.5 font-mono text-[10px] opacity-90">{items.filter((x) => !x.anime_adaptation).length}</span>
    </button>
  </div>

  <!-- Filter & Sort Bar -->
  <div class="rounded-2xl border border-slate-800 bg-slate-900/85 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
    <div class="flex flex-wrap items-center gap-2 flex-1 min-w-[220px]">
      <input
        type="text"
        bind:value={search}
        placeholder={isEn ? 'Search title, Russian name, genre, tag...' : 'Поиск по названию, RU, жанру, тегу...'}
        class="w-full sm:w-72 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-amber-400 focus:outline-none"
      />
      <select bind:value={statusFilter} aria-label="Status" class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200">
        <option value="all">{isEn ? 'Any status' : 'Любой статус'}</option>
        <option value="FINISHED">{isEn ? 'Finished' : 'Завершено'}</option>
        <option value="RELEASING">{isEn ? 'Releasing' : 'Выходит'}</option>
        <option value="HIATUS">{isEn ? 'Hiatus' : 'Пауза'}</option>
        <option value="CANCELLED">{isEn ? 'Cancelled' : 'Отменено'}</option>
      </select>
      <select bind:value={confFilter} aria-label="Confidence" class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200">
        <option value="all">{isEn ? 'All confidence' : 'Любая точность'}</option>
        <option value="no_low">{isEn ? 'No Low Conf' : 'Без Low Conf'}</option>
        <option value="high">{isEn ? 'High Only' : 'Только High'}</option>
      </select>
      <button
        type="button"
        aria-pressed={adaptedOnly}
        onclick={() => { adaptedOnly = !adaptedOnly; if (adaptedOnly) unadaptedOnly = false; }}
        class="rounded-xl border px-3 py-2 font-semibold cursor-pointer {adaptedOnly ? 'border-emerald-400 bg-emerald-600/25 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-300'}"
      >
        {isEn ? 'Has Anime' : 'Есть аниме'}
      </button>
      <button
        type="button"
        aria-pressed={unadaptedOnly}
        onclick={() => { unadaptedOnly = !unadaptedOnly; if (unadaptedOnly) adaptedOnly = false; }}
        class="rounded-xl border px-3 py-2 font-semibold cursor-pointer {unadaptedOnly ? 'border-amber-400 bg-amber-600/25 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-300'}"
      >
        {isEn ? 'No Anime' : 'Без аниме'}
      </button>
      <button
        type="button"
        aria-pressed={absaOnly}
        onclick={() => (absaOnly = !absaOnly)}
        class="rounded-xl border px-3 py-2 font-semibold cursor-pointer {absaOnly ? 'border-fuchsia-400 bg-fuchsia-600/25 text-fuchsia-200' : 'border-slate-700 bg-slate-950 text-slate-300'}"
      >
        {isEn ? 'With reviews' : 'С отзывами'}
      </button>
    </div>

    <div class="flex items-center gap-2">
      <select bind:value={sortBy} aria-label="Sort" class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200">
        <option value="cqi">{isEn ? 'Sort: Reading CQI' : 'Сортировка: Reading CQI'}</option>
        <option value="ref">{isEn ? 'Sort: MAL / AniList Raw' : 'Сортировка: Оценка MAL / AL'}</option>
        <option value="east">{isEn ? 'Sort: East − West Gap' : 'Сортировка: Восток − Запад'}</option>
        <option value="adapt">{isEn ? 'Sort: Book >> Anime' : 'Сортировка: Книга >> Аниме'}</option>
        <option value="pop">{isEn ? 'Sort: Popularity' : 'Сортировка: Популярность'}</option>
      </select>
      <span class="font-mono text-[11px] text-slate-400">{filtered.length}</span>
    </div>
  </div>

  <!-- Cards Grid -->
  {#if filtered.length === 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center text-sm text-slate-400">
      {isEn ? 'No reading titles match your filters.' : 'Ничего не найдено по текущим фильтрам.'}
    </div>
  {:else}
    <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
      {#each filtered.slice(0, showCount) as it, idx (it.id)}
        {@const title = isEn ? it.en : (it.ru || it.en)}
        {@const subTitle = isEn ? (it.romaji !== it.en ? it.romaji : '') : (it.ru && it.ru !== it.en ? it.en : '')}
        <article class="rounded-2xl border border-slate-800 hover:border-amber-500/50 bg-slate-900/90 p-3.5 shadow-lg transition flex gap-3.5">
          <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/${it.id}/`} class="shrink-0 w-20 h-28 rounded-xl overflow-hidden bg-slate-950 border border-slate-800 block">
            {#if it.poster}
              <img
                src={resolvePoster(it.poster)}
                alt={it.en}
                loading="lazy"
                class="w-full h-full object-cover"
                onerror={(e) => handleImageError(e, it.en, it.genres?.[0] || 'Manga', it.reading_category)}
              />
            {:else}
              <div class="w-full h-full flex items-center justify-center text-[10px] font-mono text-slate-500 p-1 text-center">{it.reading_category}</div>
            {/if}
          </a>

          <div class="flex-1 min-w-0 flex flex-col justify-between space-y-1.5">
            <div class="space-y-1">
              <div class="flex items-center justify-between gap-2 text-[10px] font-mono">
                <span class="text-slate-400">#{idx + 1}</span>
                <span class="rounded border px-1.5 py-0.5 text-[10px] uppercase font-bold {CAT_COLORS[it.reading_category] || 'border-slate-700 text-slate-300'}">
                  {CAT_LABELS[it.reading_category] || it.reading_category}
                </span>
              </div>
              <h3 class="text-sm font-black text-white leading-snug line-clamp-2">
                <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/${it.id}/`} class="hover:text-amber-300 transition">{title}</a>
              </h3>
              {#if subTitle}
                <div class="text-[11px] text-slate-400 truncate">{subTitle}</div>
              {/if}
            </div>

            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11px]">
              <span class="text-emerald-400 font-bold">CQI {Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)}</span>
              <span class="text-slate-300">{isEn ? 'Ref' : 'База'} {Number(it.ref_score ?? 0).toFixed(2)}</span>
              {#if it.drop_rate != null}
                <span class="text-slate-400">drop {(it.drop_rate * 100).toFixed(1)}%</span>
              {/if}
            </div>

            <div class="flex flex-wrap items-center gap-1.5 text-[10px] font-mono">
              {#each it.observed_platforms || Object.keys(it.platform_scores || {}) as pk (pk)}
                {@const pScore = getPlatScore(it, pk)}
                {#if pScore !== null}
                  <span class="rounded bg-slate-950 border border-slate-700/80 px-1.5 py-0.5 text-slate-300">
                    {pk === 'anilist' ? 'AL' : pk === 'shikimori' ? 'Shiki' : pk === 'bangumi' ? 'BGM' : 'MD'} {pScore.toFixed(2)}
                  </span>
                {/if}
              {/each}
              {#if it.aspects || it.why_loved}
                <span class="rounded border border-emerald-700/50 bg-emerald-950/40 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-300">
                  {isEn ? 'Reviewed' : 'С отзывами'}
                </span>
                {#if it.ars === 'bgm' || it.absa_review_source === 'bangumi_comments'}
                  <span
                    class="rounded border border-amber-700/60 bg-amber-950/45 px-1.5 py-0.5 text-[10px] font-bold text-amber-300"
                    title={isEn ? 'Scored from real Bangumi ZH reader comments' : 'Оценка по реальным комментариям Bangumi (ZH)'}
                  >ZH</span>
                {/if}
              {/if}
            </div>

            {#if it.why_loved_en || it.why_loved}
              <p class="text-[10px] leading-snug text-emerald-200/85 line-clamp-2">{isEn ? (it.why_loved_en || it.why_loved) : (it.why_loved || it.why_loved_en)}</p>
            {/if}
            {#if it.aspects}
              <div class="flex flex-wrap gap-1 text-[10px] font-mono text-slate-300">
                {#each [['plot', 'P'], ['art', 'Art'], ['worldbuilding', 'W'], ['characters', 'Ch'], ['pacing', 'Pa']] as [ak, lbl] (ak)}
                  {#if it.aspects[ak] != null}
                    <span class="rounded bg-indigo-950/60 border border-indigo-800/40 px-1 py-0.5">{lbl} {Number(it.aspects[ak]).toFixed(1)}</span>
                  {/if}
                {/each}
              </div>
            {/if}

            <div class="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-slate-800/70 text-[10px] text-slate-400 font-mono">
              <span>
                {it.year || '—'} • {STATUS_LABELS[it.status] || it.status}
                {#if it.chapters} • {it.chapters}{isEn ? ' ch.' : ' гл.'}{:else if it.volumes} • {it.volumes}{isEn ? ' vol.' : ' т.'}{/if}
              </span>
              {#if it.anime_adaptation?.mal_id}
                {@const ad = Number(it.adaptation_delta ?? 0)}
                <a
                  href={`${basePrefix}${isEn ? '' : '/ru'}/anime/${it.anime_adaptation.mal_id}/`}
                  class="text-cyan-300 hover:underline font-semibold whitespace-nowrap"
                >
                  {isEn ? 'Anime' : 'Аниме'} {Number(it.anime_adaptation.cqi_rank ?? 0).toFixed(2)} ({ad >= 0 ? '+' : ''}{ad.toFixed(2)})
                </a>
              {/if}
            </div>
          </div>
        </article>
      {/each}
    </div>

    {#if filtered.length > showCount}
      <div class="text-center pt-2">
        <button
          type="button"
          onclick={() => (showCount += 60)}
          class="rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 px-5 py-2.5 text-xs font-bold text-slate-200 cursor-pointer"
        >
          {isEn ? `Show more (${filtered.length - showCount} left)` : `Показать ещё (осталось ${filtered.length - showCount})`}
        </button>
      </div>
    {/if}
  {/if}
</div>
