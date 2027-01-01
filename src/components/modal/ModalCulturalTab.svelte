<script>
  import RatingTimelineChart from '../RatingTimelineChart.svelte';
  import { getEasternCombo } from '../../utils/easternCombo.js';
  let { anime, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');
  const eastCombo = $derived.by(() => getEasternCombo(anime));

  const LABELS = { mal: 'MAL', anilist: 'AniList', bangumi: 'Bangumi', anidb: 'AniDB', filmarks: 'Filmarks' };
  const observedList = $derived((anime.cultural?.observed_platforms || []).map((k) => LABELS[k] || k));
  const missingList = $derived((anime.cultural?.missing_platforms || []).map((k) => LABELS[k] || k));

  function cleanQuote(text) {
    if (!text) return '';
    return String(text).replace(/\*([^*]+)\*/g, '$1').trim();
  }
</script>

<div class="space-y-6">
  <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-5">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
      <h3 class="text-base font-bold text-white">{isEn ? 'Cross-Platform Consensus (Observed-Only)' : 'Кросс-платформенный консенсус (Observed-Only)'}</h3>
      {#if observedList.length > 0}
        <div class="flex flex-wrap items-center gap-1.5">
          <span class={`rounded text-[10px] font-mono font-bold px-2 py-0.5 border ${eastCombo.isVerifiedMerged ? 'bg-amber-950/40 text-amber-200 border-amber-500/45' : eastCombo.isWestOnly ? 'bg-rose-950/40 text-rose-200 border-rose-500/45' : 'bg-indigo-950/40 text-indigo-200 border-indigo-500/40'}`}>
            {eastCombo.isVerifiedMerged ? 'Merged BGM' : eastCombo.combo}
          </span>
          <span class="rounded bg-emerald-500/15 text-emerald-300 text-[10px] font-mono font-semibold px-2 py-0.5 border border-emerald-500/30">
            {isEn ? 'Observed' : 'Наблюдаемо'}: {observedList.join(', ')}{missingList.length ? ` • ${isEn ? 'Missing' : 'Нет данных'}: ${missingList.join(', ')}` : ''}
          </span>
        </div>
      {/if}
    </div>
    <p class="text-xs text-slate-400 mb-3">
      {isEn
        ? 'Missing external platforms are never imputed from MAL. When both groups are observed, Curator blends West / Connoisseurs (35% / 65%, up to 75% when connoisseurs rate higher; Hall of Fame uses symmetric 50/50).'
        : 'Недостающие внешние платформы никогда не додумываются формулой из рейтинга MAL. При наличии обеих групп применяется кураторский баланс Запад / Знатоки (по умолчанию 35% / 65% с ростом до 75% при более высокой оценке знатоков; в «Зале славы» — симметрично 50/50).'}
    </p>
    {#if anime.cultural?.z_west != null || anime.cultural?.z_east != null}
      <div class="mb-4 flex flex-wrap gap-2 text-[11px] font-mono">
        {#if anime.cultural?.z_west != null}
          <span class="rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 px-2 py-0.5">
            {isEn ? 'West' : 'Запад'} ({Math.round((anime.cultural.west_share ?? 1) * 100)}%): Z = {anime.cultural.z_west >= 0 ? '+' : ''}{anime.cultural.z_west.toFixed(2)}
          </span>
        {/if}
        {#if anime.cultural?.z_east != null}
          <span class="rounded bg-amber-500/15 text-amber-300 border border-amber-500/30 px-2 py-0.5">
            {isEn ? 'East / Connoisseurs' : 'Восток / Знатоки'} ({Math.round((anime.cultural.east_share ?? 0) * 100)}%): Z = {anime.cultural.z_east >= 0 ? '+' : ''}{anime.cultural.z_east.toFixed(2)}
          </span>
        {/if}
        {#if anime.passion_ratio != null}
          <span class="rounded bg-rose-500/15 text-rose-300 border border-rose-500/30 px-2 py-0.5">
            CultRes: {(anime.passion_ratio * 100).toFixed(1)}% (Z = {(anime.passion_z ?? 0) >= 0 ? '+' : ''}{(anime.passion_z ?? 0).toFixed(2)})
          </span>
        {/if}
        {#if anime.peak_excess != null && anime.peak_excess !== 0}
          <span class="rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 px-2 py-0.5">
            Excess 10s: {(anime.peak_excess * 100 >= 0 ? '+' : '')}{(anime.peak_excess * 100).toFixed(1)} {isEn ? 'pp' : 'п.п.'}
          </span>
        {/if}
        {#if anime.niche_adj != null && anime.niche_adj > 0}
          <span class="rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 px-2 py-0.5">
            Δ_niche: +{anime.niche_adj.toFixed(2)}
          </span>
        {/if}
      </div>
    {/if}

    <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 text-center">
      <div class="rounded-lg bg-slate-900 p-3 border border-slate-800">
        <div class="text-[10px] text-slate-400 font-bold uppercase">{isEn ? 'MAL (West)' : 'MAL (Запад)'}</div>
        <div class="text-lg font-black text-slate-200 mt-1">{anime.cultural?.mal ? Number(anime.cultural.mal).toFixed(2) : anime.mal_score?.toFixed(2)}</div>
      </div>
      <div class="rounded-lg bg-slate-900 p-3 border border-slate-800">
        <div class="text-[10px] text-slate-400 font-bold uppercase">AniList</div>
        {#if anime.cultural?.anilist}
          <div class="text-lg font-black text-slate-200 mt-1">{Number(anime.cultural.anilist).toFixed(2)}</div>
        {:else}
          <div class="text-xs font-mono text-slate-500 mt-2">{isEn ? 'No data' : 'Нет данных'}</div>
        {/if}
      </div>
      <div class="rounded-lg bg-slate-900 p-3 border border-slate-800">
        <div class="text-[10px] text-slate-400 font-bold uppercase">Bangumi (CN)</div>
        {#if anime.cultural?.bangumi}
          <div class="text-lg font-black text-slate-200 mt-1">{Number(anime.cultural.bangumi).toFixed(2)}</div>
        {:else}
          <div class="text-xs font-mono text-slate-500 mt-2">{isEn ? 'No data' : 'Нет данных'}</div>
        {/if}
      </div>
      <div class="rounded-lg bg-slate-900 p-3 border border-slate-800">
        <div class="text-[10px] text-amber-300/90 font-bold uppercase">AniDB</div>
        {#if anime.cultural?.anidb}
          <div class="text-lg font-black text-amber-200 mt-1">{Number(anime.cultural.anidb).toFixed(2)}</div>
        {:else}
          <div class="text-xs font-mono text-slate-500 mt-2">{isEn ? 'No data' : 'Нет данных'}</div>
        {/if}
      </div>
      <div class="rounded-lg bg-slate-900 p-3 border border-slate-800">
        <div class="text-[10px] text-cyan-300/90 font-bold uppercase">Filmarks (JP)</div>
        {#if anime.cultural?.filmarks}
          <div class="text-lg font-black text-cyan-200 mt-1">{Number(anime.cultural.filmarks).toFixed(2)} / 5</div>
        {:else}
          <div class="text-xs font-mono text-slate-500 mt-2">{isEn ? 'No data' : 'Нет данных'}</div>
        {/if}
      </div>
    </div>
  </div>

  <RatingTimelineChart timeline={anime.rating_timeline || []} trend={anime.timeline_trend ?? null} {lang} />

  {#if anime.multicultural_quotes?.western}
    <div class="space-y-3">
      <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400">{isEn ? 'Real Review Excerpt (MAL)' : 'Фрагмент реальной рецензии (MAL)'}</h4>
      <div class="rounded-xl bg-slate-950/60 p-4 border border-slate-800">
        <div class="text-[10px] text-indigo-400 font-bold uppercase mb-1">
          {anime.multicultural_quotes.western_user || 'MAL Reviewer'}
          {#if anime.multicultural_quotes.mal_score}
            • {isEn ? `Score ${anime.multicultural_quotes.mal_score}/10` : `Оценка ${anime.multicultural_quotes.mal_score}/10`}
          {/if}
        </div>
        <div class="text-xs text-slate-200 italic leading-relaxed">"{cleanQuote(anime.multicultural_quotes.western)}"</div>
      </div>
    </div>
  {/if}
</div>
