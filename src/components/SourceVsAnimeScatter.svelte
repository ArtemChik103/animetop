<script>
  let { items = [], lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '/en' : '');

  let quadrant = $state('all'); // 'all' | 'anime_better' | 'both_masterpiece' | 'source_better'
  let category = $state('all');
  let hovered = $state(/** @type {any} */ (null));

  const paired = $derived.by(() =>
    (Array.isArray(items) ? items : [])
      .filter((x) => x?.anime_adaptation && x.anime_adaptation.cqi_rank != null && x.cqi_rank != null)
      .map((x) => {
        const src = Number(x.cqi_rank);
        const ani = Number(x.anime_adaptation.cqi_rank);
        const d = ani - src;
        const q = src >= 8.2 && ani >= 8.2
          ? 'both_masterpiece'
          : d >= 0.05
            ? 'anime_better'
            : 'source_better';
        return {
          id: String(x.id),
          en: String(x.en || x.id),
          ru: String(x.ru || x.en || x.id),
          cat: String(x.reading_category || 'manga'),
          src,
          ani,
          d,
          q,
          animeEn: String(x.anime_adaptation.en || ''),
        };
      })
  );

  const visible = $derived.by(() =>
    paired.filter((p) => {
      if (category !== 'all' && p.cat !== category) return false;
      if (quadrant !== 'all' && p.q !== quadrant) return false;
      return true;
    })
  );

  const counts = $derived.by(() => {
    const base = category === 'all' ? paired : paired.filter((p) => p.cat === category);
    return {
      all: base.length,
      anime_better: base.filter((p) => p.q === 'anime_better').length,
      both_masterpiece: base.filter((p) => p.q === 'both_masterpiece').length,
      source_better: base.filter((p) => p.q === 'source_better').length,
    };
  });

  const minV = 5.8;
  const maxV = 9.5;
  const sx = (/** @type {number} */ v) => 48 + ((Math.max(minV, Math.min(maxV, v)) - minV) / (maxV - minV)) * 520;
  const sy = (/** @type {number} */ v) => 270 - ((Math.max(minV, Math.min(maxV, v)) - minV) / (maxV - minV)) * 238;

  /** @param {string} q */
  function dotColor(q) {
    if (q === 'both_masterpiece') return '#fbbf24';
    if (q === 'anime_better') return '#34d399';
    return '#818cf8';
  }
</script>

{#if paired.length > 0}
  <section id="source-vs-anime-scatter" class="rounded-3xl border border-slate-800 bg-slate-900/90 p-5 sm:p-6 shadow-2xl space-y-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 class="text-lg sm:text-xl font-black text-white tracking-tight">
          {isEn ? `Source vs Anime Quadrant Scatter (${paired.length} pairs)` : `Диаграмма «Первоисточник vs Аниме» (${paired.length} пар)`}
        </h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? 'Hover or click any point to jump to the Reading profile. Points above the dashed line scored higher as anime.'
            : 'Наведите или кликните по точке для перехода к профилю Reading. Точки выше пунктира лучше в аниме-адаптации.'}
        </p>
      </div>
      <select bind:value={category} aria-label={isEn ? 'Reading format filter' : 'Фильтр формата'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200">
        <option value="all">{isEn ? 'All formats' : 'Все форматы'}</option>
        <option value="manga">Manga</option>
        <option value="light_novel">Light Novel</option>
        <option value="manhwa">Manhwa</option>
        <option value="manhua">Manhua</option>
        <option value="web_novel">Web Novel</option>
      </select>
    </div>

    <div class="flex flex-wrap gap-2">
      {#each [
        ['all', isEn ? `All (${counts.all})` : `Все (${counts.all})`, 'border-slate-600 text-slate-200'],
        ['anime_better', isEn ? `Anime Better (${counts.anime_better})` : `Экранизация лучше (${counts.anime_better})`, 'border-emerald-500/50 text-emerald-300'],
        ['both_masterpiece', isEn ? `Both Masterpieces (${counts.both_masterpiece})` : `Шедевр оба (${counts.both_masterpiece})`, 'border-amber-500/50 text-amber-300'],
        ['source_better', isEn ? `Read the Source (${counts.source_better})` : `Лучше первоисточник (${counts.source_better})`, 'border-indigo-500/50 text-indigo-300'],
      ] as [qid, lbl, cls]}
        <button
          type="button"
          onclick={() => { quadrant = String(qid); }}
          class={`rounded-full border px-3 py-1 text-[11px] font-bold transition cursor-pointer ${quadrant === qid ? `${cls} bg-slate-800` : 'border-slate-800 bg-slate-950/60 text-slate-400 hover:text-white'}`}
        >
          {lbl}
        </button>
      {/each}
    </div>

    <div class="relative overflow-x-auto">
      <svg viewBox="0 0 600 310" class="w-full min-w-[420px] max-w-4xl mx-auto block" role="group" aria-label={isEn ? 'Source CQI vs Anime CQI scatter plot' : 'Точечный график Source CQI vs Anime CQI'}>
        <!-- Masterpiece zone >= 8.2 -->
        <rect x={sx(8.2)} y={sy(maxV)} width={sx(maxV) - sx(8.2)} height={sy(8.2) - sy(maxV)} fill="rgba(251,191,36,0.08)" stroke="rgba(251,191,36,0.25)" stroke-dasharray="3 3" />
        <line x1="48" y1="32" x2="48" y2="270" stroke="#334155" stroke-width="1" />
        <line x1="48" y1="270" x2="568" y2="270" stroke="#334155" stroke-width="1" />
        <!-- Equality diagonal -->
        <line x1={sx(minV)} y1={sy(minV)} x2={sx(maxV)} y2={sy(maxV)} stroke="#64748b" stroke-width="1.2" stroke-dasharray="5 5" />
        {#each [6.0, 7.0, 8.0, 9.0] as t}
          <text x={sx(t)} y="286" fill="#94a3b8" font-size="10" font-family="monospace" text-anchor="middle">{t.toFixed(1)}</text>
          <text x="40" y={sy(t) + 3} fill="#94a3b8" font-size="10" font-family="monospace" text-anchor="end">{t.toFixed(1)}</text>
        {/each}
        <text x="308" y="303" fill="#64748b" font-size="10" font-family="monospace" text-anchor="middle">{isEn ? 'Source Honest CQI' : 'Первоисточник Honest CQI'}</text>
        <text x="14" y="151" fill="#64748b" font-size="10" font-family="monospace" text-anchor="middle" transform="rotate(-90 14 151)">{isEn ? 'Anime Honest CQI' : 'Аниме Honest CQI'}</text>
        {#each visible as pt (pt.id)}
          <a
            href={`${basePrefix}${lp}/reading/${pt.id}/`}
            onmouseenter={() => { hovered = pt; }}
            onmouseleave={() => { hovered = null; }}
            onfocus={() => { hovered = pt; }}
            onblur={() => { hovered = null; }}
          >
            <circle
              cx={sx(pt.src)}
              cy={sy(pt.ani)}
              r={hovered?.id === pt.id ? 6 : 4}
              fill={dotColor(pt.q)}
              fill-opacity="0.85"
              stroke="#090d16"
              stroke-width="1"
            >
              <title>{`${pt.en} (${pt.cat}) — Source ${pt.src.toFixed(2)} vs Anime ${pt.ani.toFixed(2)} (${pt.d >= 0 ? '+' : ''}${pt.d.toFixed(2)})`}</title>
            </circle>
          </a>
        {/each}
      </svg>
      {#if hovered}
        <div class="mt-2 rounded-xl border border-slate-700 bg-slate-950/90 px-3 py-2 text-xs font-mono text-slate-200 flex flex-wrap items-center justify-between gap-2">
          <span class="font-bold text-white">{isEn ? hovered.en : hovered.ru} <span class="text-slate-400 font-normal">({hovered.cat})</span></span>
          <span>Source <strong class="text-indigo-300">{hovered.src.toFixed(2)}</strong> vs Anime <strong class="text-emerald-300">{hovered.ani.toFixed(2)}</strong> ({hovered.d >= 0 ? '+' : ''}{hovered.d.toFixed(2)})</span>
        </div>
      {/if}
    </div>
  </section>
{/if}
