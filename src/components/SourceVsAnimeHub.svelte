<script>
  import { onMount } from 'svelte';
  import { loadReadingLite } from '../utils/readingLiteLoader.js';

  let { items = null, gapReport = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let loadedItems = $state(/** @type {any[]} */ ([]));
  const activeItems = $derived(Array.isArray(items) && items.length ? items : loadedItems);

  onMount(async () => {
    if (!Array.isArray(items) || !items.length) {
      loadedItems = await loadReadingLite(basePrefix);
    }
  });

  let catFilter = $state('all');
  let hovered = $state(null);

  const pairs = $derived.by(() => {
    return activeItems
      .filter((it) => it?.anime_adaptation?.cqi_rank != null && it?.cqi_rank != null)
      .filter((it) => catFilter === 'all' || it.reading_category === catFilter)
      .map((it) => {
        const src = Number(it.cqi_rank);
        const ani = Number(it.anime_adaptation.cqi_rank);
        return {
          id: it.id,
          en: it.en,
          ru: it.ru || '',
          cat: it.reading_category,
          src,
          ani,
          delta: Number((ani - src).toFixed(3)),
          animeMalId: String(it.anime_adaptation.mal_id || ''),
          animeEn: it.anime_adaptation.en || '',
        };
      });
  });

  const stats = $derived.by(() => {
    if (!pairs.length) return { n: 0, meanDelta: 0, animeWins: 0, sourceWins: 0 };
    const meanDelta = pairs.reduce((a, p) => a + p.delta, 0) / pairs.length;
    const animeWins = pairs.filter((p) => p.delta > 0).length;
    return { n: pairs.length, meanDelta, animeWins, sourceWins: pairs.length - animeWins };
  });

  const topAnimeWins = $derived([...pairs].sort((a, b) => b.delta - a.delta).slice(0, 6));
  const topSourceWins = $derived([...pairs].sort((a, b) => a.delta - b.delta).slice(0, 6));

  const W = 560;
  const H = 300;
  const PAD = 38;
  const MIN = 6.2;
  const MAX = 9.5;
  /** @param {number} v */
  const sx = (v) => PAD + ((Math.max(MIN, Math.min(MAX, v)) - MIN) / (MAX - MIN)) * (W - PAD * 2);
  /** @param {number} v */
  const sy = (v) => H - PAD - ((Math.max(MIN, Math.min(MAX, v)) - MIN) / (MAX - MIN)) * (H - PAD * 2);

  /** @param {string} cat */
  function catColor(cat) {
    if (cat === 'manga') return '#22d3ee';
    if (cat === 'light_novel') return '#fbbf24';
    if (cat === 'manhwa') return '#fb7185';
    if (cat === 'manhua') return '#34d399';
    return '#e879f9';
  }
</script>

<section id="source-vs-anime" class="rounded-3xl border border-slate-800 bg-slate-900/85 p-5 sm:p-6 space-y-5 shadow-xl">
  <div class="flex flex-wrap items-start justify-between gap-3">
    <div>
      <div class="text-[10px] font-bold uppercase tracking-wider text-cyan-300">
        {isEn ? 'Cross-Media Benchmark' : 'Кросс-медиа сравнение'}
      </div>
      <h2 class="text-lg sm:text-xl font-black text-white mt-0.5">
        {isEn ? `Source vs Anime Adaptation (${stats.n} linked pairs)` : `Первоисточник vs Аниме-адаптация (${stats.n} пар)`}
      </h2>
      <p class="text-xs text-slate-400 mt-1">
        {#if isEn}
          Points above the diagonal = anime surpassed the source. Below = readers rate the original higher. Mean Δ (Anime − Source): <strong class="font-mono text-amber-300">{stats.meanDelta >= 0 ? '+' : ''}{stats.meanDelta.toFixed(3)}</strong> ({stats.animeWins} anime wins / {stats.sourceWins} source wins).
        {:else}
          Точки выше диагонали — аниме превзошло оригинал. Ниже — первоисточник сильнее. Средняя Δ (Аниме − Книга): <strong class="font-mono text-amber-300">{stats.meanDelta >= 0 ? '+' : ''}{stats.meanDelta.toFixed(3)}</strong> ({stats.animeWins} побед аниме / {stats.sourceWins} побед первоисточника).
        {/if}
      </p>
    </div>
    <div class="flex flex-wrap gap-1.5 text-[11px]">
      {#each ['all', 'manga', 'light_novel', 'manhwa', 'web_novel'] as cid (cid)}
        <button
          type="button"
          onclick={() => (catFilter = cid)}
          class="rounded-lg border px-2.5 py-1 font-mono cursor-pointer transition {catFilter === cid ? 'border-cyan-400 bg-cyan-500/20 text-white' : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'}"
        >{cid}</button>
      {/each}
    </div>
  </div>

  <!-- Interactive Scatter SVG -->
  <div class="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
    <div class="xl:col-span-7 rounded-2xl border border-slate-800 bg-slate-950/90 p-3 relative">
      <svg viewBox="0 0 {W} {H}" class="w-full h-auto" role="group" aria-label="Source CQI vs Anime CQI scatter plot">
        <!-- Grid lines -->
        {#each [6.5, 7.0, 7.5, 8.0, 8.5, 9.0] as tick (tick)}
          <line x1={sx(tick)} y1={PAD} x2={sx(tick)} y2={H - PAD} stroke="#1e293b" stroke-width="1" />
          <line x1={PAD} y1={sy(tick)} x2={W - PAD} y2={sy(tick)} stroke="#1e293b" stroke-width="1" />
          <text x={sx(tick)} y={H - PAD + 14} text-anchor="middle" fill="#94a3b8" font-size="9.5" font-family="monospace">{tick.toFixed(1)}</text>
          <text x={PAD - 6} y={sy(tick) + 3} text-anchor="end" fill="#94a3b8" font-size="9.5" font-family="monospace">{tick.toFixed(1)}</text>
        {/each}
        <!-- Parity diagonal (Anime == Source) -->
        <line x1={sx(MIN)} y1={sy(MIN)} x2={sx(MAX)} y2={sy(MAX)} stroke="#475569" stroke-dasharray="4 4" stroke-width="1.4" />
        <text x={W - PAD - 4} y={sy(MAX) + 12} text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">{isEn ? 'Anime > Source ↑' : 'Аниме > Книга ↑'}</text>
        <text x={W - PAD - 4} y={H - PAD - 6} text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">{isEn ? 'Source > Anime ↓' : 'Книга > Аниме ↓'}</text>
        <text x={W / 2} y={H - 6} text-anchor="middle" fill="#cbd5e1" font-size="10" font-weight="600">{isEn ? 'Source Honest CQI (Reading)' : 'Honest CQI первоисточника'}</text>
        <text x="12" y={H / 2} text-anchor="middle" fill="#cbd5e1" font-size="10" font-weight="600" transform="rotate(-90 12 {H / 2})">{isEn ? 'Anime Honest CQI' : 'Honest CQI аниме'}</text>
        {#each pairs as p (p.id)}
          <a href={`${basePrefix}${isEn ? '/en' : ''}/reading/${p.id}/`} aria-label={`${p.en}: ${p.src.toFixed(2)} vs ${p.ani.toFixed(2)}`}>
            <circle
              cx={sx(p.src)}
              cy={sy(p.ani)}
              r={hovered?.id === p.id ? 6.5 : 4.2}
              fill={catColor(p.cat)}
              fill-opacity="0.82"
              stroke="#0f172a"
              stroke-width="1"
              onmouseenter={() => (hovered = p)}
              onfocus={() => (hovered = p)}
              onmouseleave={() => (hovered = null)}
              role="presentation"
            />
          </a>
        {/each}
      </svg>
      {#if hovered}
        <div class="mt-2 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-[11px] flex flex-wrap items-center justify-between gap-2">
          <div class="font-bold text-white truncate">{isEn ? hovered.en : (hovered.ru || hovered.en)}</div>
          <div class="font-mono text-slate-300">
            {isEn ? 'Source' : 'Книга'} <strong class="text-amber-300">{hovered.src.toFixed(2)}</strong> vs {isEn ? 'Anime' : 'Аниме'} <strong class="text-cyan-300">{hovered.ani.toFixed(2)}</strong>
            <span class="ml-1.5 font-bold {hovered.delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}">({hovered.delta >= 0 ? '+' : ''}{hovered.delta.toFixed(2)})</span>
          </div>
        </div>
      {/if}
    </div>

    <div class="xl:col-span-5 grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-3">
      <div class="rounded-2xl border border-emerald-800/50 bg-slate-950/80 p-3.5 space-y-2">
        <div class="text-xs font-black text-emerald-300">{isEn ? 'Top Adaptation Upgrades (+Δ)' : 'Аниме лучше оригинала (+Δ)'}</div>
        <ul class="space-y-1.5 text-[11px]">
          {#each topAnimeWins as p (p.id)}
            <li class="flex items-center justify-between gap-2">
              <a href={`${basePrefix}${isEn ? '/en' : ''}/reading/${p.id}/`} class="text-slate-200 hover:text-emerald-300 truncate">{isEn ? p.en : (p.ru || p.en)}</a>
              <span class="font-mono text-emerald-400 font-bold shrink-0">{p.src.toFixed(2)}→{p.ani.toFixed(2)} (+{p.delta.toFixed(2)})</span>
            </li>
          {/each}
        </ul>
      </div>
      <div class="rounded-2xl border border-rose-800/50 bg-slate-950/80 p-3.5 space-y-2">
        <div class="text-xs font-black text-rose-300">{isEn ? 'Read the Source Instead (−Δ)' : 'Лучше читать оригинал (−Δ)'}</div>
        <ul class="space-y-1.5 text-[11px]">
          {#each topSourceWins as p (p.id)}
            <li class="flex items-center justify-between gap-2">
              <a href={`${basePrefix}${isEn ? '/en' : ''}/reading/${p.id}/`} class="text-slate-200 hover:text-rose-300 truncate">{isEn ? p.en : (p.ru || p.en)}</a>
              <span class="font-mono text-rose-400 font-bold shrink-0">{p.src.toFixed(2)}→{p.ani.toFixed(2)} ({p.delta.toFixed(2)})</span>
            </li>
          {/each}
        </ul>
      </div>
    </div>
  </div>

  {#if gapReport?.axis_comparison?.length}
    <div class="rounded-2xl border border-indigo-800/40 bg-slate-950/75 p-4 space-y-3">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h3 class="text-xs font-black uppercase tracking-wider text-indigo-300">
          {isEn ? `Blind ABSA Axis Audit (${gapReport.paired_source_vs_anime_absa} pairs)` : `Аспектный ABSA-аудит (${gapReport.paired_source_vs_anime_absa} пар)`}
        </h3>
        <span class="font-mono text-[10px] text-slate-400">
          {isEn ? 'Cross-corpus shift:' : 'Сдвиг корпусов:'} {Number(gapReport.global_cross_corpus_shift ?? 0).toFixed(3)}
        </span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-[11px] font-mono">
        {#each gapReport.axis_comparison as ax (ax.pair)}
          {@const rel = Number(ax.relative_vs_corpus_shift ?? 0)}
          {@const zVal = ax.mean_z_anime_minus_source != null ? Number(ax.mean_z_anime_minus_source) : null}
          <div class="rounded-xl border border-slate-800 bg-slate-900/90 p-3 space-y-1.5">
            <div class="font-sans text-xs font-bold text-white capitalize">{ax.anime_axis} vs {ax.source_axis}</div>
            <div class="text-[10px] text-slate-400">n={ax.n_pairs} • raw {Number(ax.mean_anime_minus_source).toFixed(3)}</div>
            <div class="flex items-center justify-between gap-1">
              <span class="{rel >= 0 ? 'text-emerald-400' : 'text-rose-400'} font-bold">{isEn ? 'Rel' : 'Отн.'}: {rel >= 0 ? '+' : ''}{rel.toFixed(3)}</span>
              <span class="text-[10px] text-slate-400">{ax.anime_wins}A / {ax.source_wins}S</span>
            </div>
            {#if zVal != null}
              <div class="flex items-center justify-between text-[10px]">
                <span class="{zVal >= 0 ? 'text-cyan-300' : 'text-amber-300'} font-bold">z Δ: {zVal >= 0 ? '+' : ''}{zVal.toFixed(3)}</span>
                <span class="text-slate-400">{ax.z_anime_wins}A / {ax.z_source_wins}S</span>
              </div>
            {/if}
            <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
              <div class="h-full rounded-full {rel >= 0 ? 'bg-emerald-400' : 'bg-rose-400'}" style="width:{Math.max(12, Math.min(100, 50 + rel * 75))}%"></div>
            </div>
          </div>
        {/each}
      </div>
      <p class="text-[10px] text-slate-400 leading-relaxed">{gapReport.scale_note}</p>
    </div>
  {/if}
</section>
