<script>
  import ShapWaterfall from '../ShapWaterfall.svelte';
  import { computeSimilarTitles } from '../../utils/watchlist.js';
  import { handleImageError } from '../../utils/imageFallback.js';
  import arbitrationLookup from '../../../public/data/absa_arbitration_lookup.json';
  import prosConsEnMap from '../../../data/pros_cons_en_cache.json';
  import ratingDecay from '../../../public/data/rating_decay_report.json';
  import studioAdaptDoc from '../../../public/data/studio_adaptation_index.json';

  let { anime, animeList = [], lang = 'ru', onSelectAnime = null } = $props();
  let similarTitles = $derived.by(() => computeSimilarTitles(anime, animeList, 6));
  let whyLovedText = $derived(lang === 'en' ? (anime.why_loved_en || anime.why_loved) : anime.why_loved);
  let complaintText = $derived(lang === 'en' ? (anime.main_complaint_en || anime.main_complaint) : anime.main_complaint);
  let prosList = $derived.by(() => {
    if (lang === 'en') {
      const mid = String(anime?.mal_id || anime?.id || '');
      const cached = /** @type {Record<string, any>} */ (prosConsEnMap)[mid]?.pros_en;
      if (Array.isArray(anime.pros_en) && anime.pros_en.length) return anime.pros_en;
      if (Array.isArray(cached) && cached.length) return cached;
    }
    return anime.pros?.length ? anime.pros : [lang === 'en' ? 'No structured pros extracted yet' : 'Нет выделенных плюсов'];
  });
  let consList = $derived.by(() => {
    if (lang === 'en') {
      const mid = String(anime?.mal_id || anime?.id || '');
      const cached = /** @type {Record<string, any>} */ (prosConsEnMap)[mid]?.cons_en;
      if (Array.isArray(anime.cons_en) && anime.cons_en.length) return anime.cons_en;
      if (Array.isArray(cached) && cached.length) return cached;
    }
    return anime.cons?.length ? anime.cons : [lang === 'en' ? 'No structured flaws extracted yet' : 'Нет выделенных минусов'];
  });
  let arbEntry = $derived.by(() => {
    const mid = String(anime?.mal_id || anime?.id || '');
    return /** @type {Record<string, any>} */ (arbitrationLookup)[mid] || null;
  });
  let decayEntry = $derived.by(() => {
    const mid = String(anime?.mal_id || anime?.id || '');
    return /** @type {Record<string, any>} */ (ratingDecay?.by_mal_id || {})[mid] || null;
  });
  let studioAdaptEntry = $derived.by(() => {
    const st = String(anime?.studio || '').trim().toLowerCase();
    if (!st) return null;
    const rows = studioAdaptDoc?.studios_franchise_dedup || studioAdaptDoc?.studios || [];
    return rows.find((r) => String(r.name || '').toLowerCase() === st) || null;
  });
</script>

<div class="space-y-6">
  <ShapWaterfall shapData={anime.shap} {lang} />

  {#if whyLovedText || complaintText || (anime.similar_to && anime.similar_to.length > 0)}
    <div class="rounded-xl border border-indigo-900/40 bg-indigo-950/20 p-4 space-y-2.5 text-xs">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="text-[11px] font-bold uppercase tracking-wider text-indigo-300">
          {lang === 'en' ? 'LLM Critic Summary (Balanced Reviews)' : 'Сводка LLM-критика (по сбалансированным отзывам)'}
        </div>
        {#if anime.absa_disagreement != null}
          {@const d = Number(anime.absa_disagreement)}
          <span class="rounded border px-1.5 py-0.5 text-[10px] font-mono {d < 0.5 ? 'border-emerald-700/60 bg-emerald-950/40 text-emerald-300' : d <= 0.85 ? 'border-cyan-700/60 bg-cyan-950/40 text-cyan-300' : d > 1.5 ? 'border-rose-600/70 bg-rose-950/50 text-rose-200 font-bold' : 'border-amber-700/60 bg-amber-950/40 text-amber-300'}">
            {d < 0.5 ? (lang === 'en' ? 'High agreement' : 'Согласие') : d <= 0.85 ? (lang === 'en' ? 'Moderate' : 'Умеренно') : d > 1.5 ? (lang === 'en' ? '2M disagree' : 'Спор моделей') : (lang === 'en' ? 'Divergent' : 'Расхождение')} ({d.toFixed(2)})
          </span>
        {/if}
      </div>
      {#if whyLovedText}
        <p class="text-slate-200"><strong class="text-emerald-300">{lang === 'en' ? 'Why loved:' : 'За что любят:'}</strong> {whyLovedText}</p>
      {/if}
      {#if complaintText}
        <p class="text-slate-200"><strong class="text-rose-300">{lang === 'en' ? 'Main complaint:' : 'Главная претензия:'}</strong> {complaintText}</p>
      {/if}
      {#if decayEntry || studioAdaptEntry}
        <div class="flex flex-wrap gap-1.5 pt-0.5 font-mono text-[10px]">
          {#if decayEntry}
            <span class="rounded border px-2 py-0.5 {decayEntry.band === 'decay_risk' ? 'border-amber-600/60 bg-amber-950/40 text-amber-200' : decayEntry.band === 'sleeper_rise' ? 'border-emerald-600/60 bg-emerald-950/40 text-emerald-200' : 'border-slate-700 bg-slate-900 text-slate-300'}">
              {lang === 'en' ? '2–4Y forecast:' : 'Прогноз 2–4г:'} {decayEntry.drift >= 0 ? '+' : ''}{Number(decayEntry.drift).toFixed(2)}
            </span>
          {/if}
          {#if studioAdaptEntry}
            <span class="rounded border px-2 py-0.5 {studioAdaptEntry.eb_uplift_vs_avg >= 0 ? 'border-purple-600/60 bg-purple-950/40 text-purple-200' : 'border-rose-600/60 bg-rose-950/40 text-rose-200'}">
              {lang === 'en' ? 'Studio adapt:' : 'Студия адапт.:'} {studioAdaptEntry.eb_uplift_vs_avg >= 0 ? '+' : ''}{Number(studioAdaptEntry.eb_uplift_vs_avg).toFixed(2)} (n={studioAdaptEntry.n})
            </span>
          {/if}
        </div>
      {/if}
      {#if arbEntry}
        <div class="rounded-lg border border-rose-500/35 bg-rose-950/25 px-2.5 py-1.5 text-[11px] font-mono text-rose-100 flex flex-wrap items-center gap-x-3 gap-y-0.5">
          <span class="font-bold text-rose-300">{lang === 'en' ? '3M Arbitration:' : 'Арбитраж 3M:'}</span>
          <span>Qwen <strong>{arbEntry.q}</strong></span>
          <span>Gemini <strong>{arbEntry.g}</strong></span>
          <span>{arbEntry.m} <strong>{arbEntry.a}</strong></span>
          <span class="text-amber-300">({arbEntry.v === 'gemini' ? (lang === 'en' ? 'closer to Gemini' : 'ближе к Gemini') : arbEntry.v === 'qwen' ? (lang === 'en' ? 'closer to Qwen' : 'ближе к Qwen') : (lang === 'en' ? 'exact tie' : 'ничья')})</span>
        </div>
      {/if}
      {#if anime.similar_to && anime.similar_to.length > 0}
        <div class="flex flex-wrap items-center gap-1.5 pt-1">
          <span class="text-slate-400 font-semibold">{lang === 'en' ? 'Similar to:' : 'Похоже на:'}</span>
          {#each anime.similar_to as s}
            <span class="rounded bg-slate-800/90 border border-slate-700 px-2 py-0.5 text-[11px] text-slate-200">{s}</span>
          {/each}
        </div>
      {/if}
    </div>
  {/if}

  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div class="rounded-xl border border-emerald-900/40 bg-emerald-950/20 p-4">
      <div class="text-xs font-bold uppercase tracking-wider text-emerald-400 mb-2">
        {lang === 'en' ? 'Strengths (Reviews)' : 'Сильные стороны (Критики)'}
      </div>
      <ul class="space-y-1.5 text-xs text-slate-300">
        {#each prosList as pro}
          <li class="flex items-start gap-2">
            <span class="text-emerald-400 mt-0.5">•</span>
            <span>{pro}</span>
          </li>
        {/each}
      </ul>
    </div>

    <div class="rounded-xl border border-rose-900/40 bg-rose-950/20 p-4">
      <div class="text-xs font-bold uppercase tracking-wider text-rose-400 mb-2">
        {lang === 'en' ? 'Noted Flaws' : 'Замеченные недостатки'}
      </div>
      <ul class="space-y-1.5 text-xs text-slate-300">
        {#each consList as con}
          <li class="flex items-start gap-2">
            <span class="text-rose-400 mt-0.5">•</span>
            <span>{con}</span>
          </li>
        {/each}
      </ul>
    </div>
  </div>

  {#if similarTitles.length > 0}
    <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
      <div class="text-xs font-bold uppercase tracking-wider text-indigo-300">
        {lang === 'en' ? 'Similar by 5D profile & genres' : 'Похоже по 5D-профилю и жанрам'}
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
        {#each similarTitles as sim (sim.id)}
          <button
            type="button"
            onclick={() => onSelectAnime && onSelectAnime(sim)}
            class="flex items-center gap-2.5 rounded-xl border border-slate-800 bg-slate-900/80 hover:border-indigo-500/60 p-2 text-left transition cursor-pointer"
          >
            <img
              src={sim.poster || sim.image}
              alt={sim.en}
              width="36"
              height="52"
              loading="lazy"
              referrerpolicy="no-referrer"
              onerror={(e) => handleImageError(e, sim.en, sim.primary_genre, sim.studio)}
              class="w-9 h-[52px] shrink-0 rounded-md object-cover border border-slate-700 bg-slate-950"
            />
            <div class="min-w-0 flex-1">
              <div class="text-xs font-bold text-slate-100 truncate">{sim.en}</div>
              <div class="flex items-center gap-1.5 text-[10px] font-mono mt-0.5">
                <span class="text-emerald-300 font-bold">{sim.matchPct}%</span>
                <span class="text-indigo-300">CQI {(sim.cqi_rank ?? sim.cqi ?? 0).toFixed(2)}</span>
              </div>
            </div>
          </button>
        {/each}
      </div>
    </div>
  {/if}
</div>
