<script>
  let { animeList = [], lang = 'en', onSelectAnime = () => {} } = $props();
  const isEn = $derived(lang === 'en');

  const DECADES = $derived([
    { key: 'pre2000', label: isEn ? 'Pre-2000' : 'До 2000', match: (y) => y > 0 && y < 2000 },
    { key: '2000s', label: isEn ? '2000s' : '2000-е', match: (y) => y >= 2000 && y < 2010 },
    { key: '2010s', label: isEn ? '2010s' : '2010-е', match: (y) => y >= 2010 && y < 2020 },
    { key: '2020s', label: isEn ? '2020s' : '2020-е', match: (y) => y >= 2020 },
  ]);

  let decadeStats = $derived.by(() => {
    return DECADES.map((d) => {
      const items = animeList.filter((it) => d.match(Number(it.year || it.release_year || 0)));
      const n = items.length;
      if (!n) return { ...d, count: 0, curator: 0, hof: 0, mal: 0, delta: 0 };
      const curator = items.reduce((s, x) => s + Number(x.preset_scores?.curator?.cqi_rank ?? x.cqi_rank ?? x.cqi ?? 0), 0) / n;
      const hof = items.reduce((s, x) => s + Number(x.preset_scores?.hall_of_fame?.cqi_rank ?? x.cqi_rank ?? x.cqi ?? 0), 0) / n;
      const mal = items.reduce((s, x) => s + Number(x.mal_score ?? 0), 0) / n;
      return { ...d, count: n, curator, hof, mal, delta: curator - mal };
    }).filter((d) => d.count > 0);
  });

  let studioStats = $derived.by(() => {
    const map = new Map();
    for (const it of animeList) {
      const raw = String(it.studio || 'Unknown');
      const primary = raw.split(',')[0].trim();
      if (!primary || primary.toLowerCase().includes('unknown')) continue;
      if (!map.has(primary)) map.set(primary, []);
      map.get(primary).push(it);
    }
    return Array.from(map.entries())
      .filter(([, arr]) => arr.length >= 2)
      .map(([name, arr]) => {
        const avgCqi = arr.reduce((s, x) => s + Number(x.cqi_rank ?? x.cqi ?? 0), 0) / arr.length;
        const avgMal = arr.reduce((s, x) => s + Number(x.mal_score ?? 0), 0) / arr.length;
        return {
          name,
          count: arr.length,
          avgCqi,
          avgMal,
          delta: avgCqi - avgMal,
          best: arr[0],
        };
      })
      .sort((a, b) => b.avgCqi - a.avgCqi)
      .slice(0, 12);
  });

  let movers = $derived.by(() => {
    const withShift = animeList.map((it) => ({
      item: it,
      delta: Number(it.cqi_rank ?? it.cqi ?? 0) - Number(it.mal_score ?? 0),
    }));
    const gainers = [...withShift].sort((a, b) => b.delta - a.delta).slice(0, 6);
    const droppers = [...withShift].sort((a, b) => a.delta - b.delta).slice(0, 6);
    return { gainers, droppers };
  });

  let barScale = $derived.by(() => {
    const vals = decadeStats.flatMap((d) => [d.curator, d.hof, d.mal]);
    const minV = vals.length ? Math.max(5.5, Math.min(...vals) - 0.35) : 7.0;
    const maxV = vals.length ? Math.min(10.0, Math.max(...vals) + 0.15) : 9.5;
    return { minV, maxV, span: Math.max(0.5, maxV - minV) };
  });
</script>

<div class="space-y-5">
  <!-- Row 1: Decade / Era Comparison -->
  <div class="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-xl">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
      <div>
        <h3 class="text-base font-extrabold text-white">{isEn ? 'Era Comparison (Curator vs Hall of Fame vs MAL)' : 'Сравнение эпох (Кураторский vs Зал славы vs MAL)'}</h3>
        <p class="text-xs text-slate-400 mt-0.5">{isEn ? 'How presets shift the balance between proven classics and recent releases.' : 'Показывает, как пресеты смещают баланс между проверенной классикой и свежими релизами.'}</p>
      </div>
      <div class="flex items-center gap-3 text-[11px] font-mono">
        <span class="flex items-center gap-1 text-emerald-300"><span class="w-2.5 h-2.5 rounded-xs bg-emerald-500"></span>{isEn ? 'Curator' : 'Кураторский'}</span>
        <span class="flex items-center gap-1 text-amber-300"><span class="w-2.5 h-2.5 rounded-xs bg-amber-500"></span>{isEn ? 'Hall of Fame' : 'Зал славы'}</span>
        <span class="flex items-center gap-1 text-slate-300"><span class="w-2.5 h-2.5 rounded-xs bg-slate-500"></span>MAL</span>
      </div>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      {#each decadeStats as d}
        <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-2.5">
          <div class="flex items-center justify-between">
            <span class="font-bold text-sm text-white">{d.label}</span>
            <span class="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-mono text-slate-300">{d.count} {isEn ? 'titles' : 'шт.'}</span>
          </div>
          <div class="space-y-1.5 text-[11px] font-mono">
            <div>
              <div class="flex justify-between text-emerald-300"><span>{isEn ? 'Curator' : 'Кураторский'}</span><span>{d.curator.toFixed(2)}</span></div>
              <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden mt-0.5">
                <div class="h-full bg-emerald-500 rounded-full" style="width: {Math.max(8, ((d.curator - barScale.minV) / barScale.span) * 100)}%"></div>
              </div>
            </div>
            <div>
              <div class="flex justify-between text-amber-300"><span>{isEn ? 'Hall of Fame' : 'Зал славы'}</span><span>{d.hof.toFixed(2)}</span></div>
              <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden mt-0.5">
                <div class="h-full bg-amber-500 rounded-full" style="width: {Math.max(8, ((d.hof - barScale.minV) / barScale.span) * 100)}%"></div>
              </div>
            </div>
            <div>
              <div class="flex justify-between text-slate-400"><span>MAL</span><span>{d.mal.toFixed(2)}</span></div>
              <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden mt-0.5">
                <div class="h-full bg-slate-500 rounded-full" style="width: {Math.max(8, ((d.mal - barScale.minV) / barScale.span) * 100)}%"></div>
              </div>
            </div>
          </div>
          <div class="text-[11px] font-mono pt-1 border-t border-slate-800/80 flex justify-between">
            <span class="text-slate-400">{isEn ? 'Avg Δ vs MAL' : 'Средняя Δ к MAL'}</span>
            <span class={d.delta >= 0 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
              {d.delta >= 0 ? '+' : ''}{d.delta.toFixed(2)}
            </span>
          </div>
        </div>
      {/each}
    </div>
  </div>

  <!-- Row 2: Top Studios Leaderboard -->
  {#if studioStats.length > 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-xl">
      <h3 class="text-base font-extrabold text-white mb-1">{isEn ? 'Studio Ranking (≥ 2 titles in collection)' : 'Рейтинг студий (≥ 2 тайтлов в коллекции)'}</h3>
      <p class="text-xs text-slate-400 mb-4">{isEn ? 'Which studios gain or lose most from Honest CQI calibration vs MAL.' : 'Кто сильнее всего выигрывает или проигрывает от кураторской калибровки по сравнению с MAL.'}</p>
      <div class="overflow-x-auto">
        <table class="w-full text-xs text-left">
          <thead class="text-[10px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
            <tr>
              <th class="py-2 pr-3">#</th>
              <th class="py-2 px-3">{isEn ? 'Studio' : 'Студия'}</th>
              <th class="py-2 px-3 text-right">{isEn ? 'Titles' : 'Тайтлов'}</th>
              <th class="py-2 px-3 text-right">{isEn ? 'Avg CQI' : 'Ср. CQI'}</th>
              <th class="py-2 px-3 text-right">{isEn ? 'Avg MAL' : 'Ср. MAL'}</th>
              <th class="py-2 px-3 text-right">{isEn ? 'Δ vs MAL' : 'Δ к MAL'}</th>
              <th class="py-2 pl-3">{isEn ? 'Best Release' : 'Лучший релиз'}</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-800/70">
            {#each studioStats as st, idx}
              <tr class="hover:bg-slate-800/40 transition">
                <td class="py-2 pr-3 font-mono text-slate-500">{idx + 1}</td>
                <td class="py-2 px-3 font-bold text-white">{st.name}</td>
                <td class="py-2 px-3 text-right font-mono text-slate-300">{st.count}</td>
                <td class="py-2 px-3 text-right font-mono font-bold text-indigo-300">{st.avgCqi.toFixed(2)}</td>
                <td class="py-2 px-3 text-right font-mono text-slate-400">{st.avgMal.toFixed(2)}</td>
                <td class="py-2 px-3 text-right font-mono font-bold {st.delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
                  {st.delta >= 0 ? '+' : ''}{st.delta.toFixed(2)}
                </td>
                <td class="py-2 pl-3">
                  <button
                    type="button"
                    onclick={() => onSelectAnime(st.best)}
                    class="text-indigo-300 hover:text-white transition truncate max-w-[220px] block cursor-pointer"
                  >
                    {st.best.en}
                  </button>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>
  {/if}

  <!-- Row 3: Biggest Movers vs MAL -->
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
    <div class="rounded-2xl border border-emerald-800/40 bg-slate-900/80 p-5 shadow-xl space-y-2.5">
      <h3 class="text-sm font-extrabold text-emerald-300">{isEn ? '▲ Top Discoveries (above MAL)' : '▲ Главные открытия (выше MAL)'}</h3>
      {#each movers.gainers as m (m.item.id)}
        <button
          type="button"
          onclick={() => onSelectAnime(m.item)}
          class="w-full flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/60 hover:bg-slate-800/70 px-3 py-2 text-left transition cursor-pointer"
        >
          <span class="text-xs font-semibold text-white truncate">{m.item.en}</span>
          <span class="font-mono text-xs font-bold text-emerald-400 shrink-0">
            {m.delta >= 0 ? '+' : ''}{m.delta.toFixed(2)} <span class="text-slate-500">({m.item.mal_score?.toFixed(2)} → {(m.item.cqi_rank ?? m.item.cqi)?.toFixed(2)})</span>
          </span>
        </button>
      {/each}
    </div>

    <div class="rounded-2xl border border-rose-800/40 bg-slate-900/80 p-5 shadow-xl space-y-2.5">
      <h3 class="text-sm font-extrabold text-rose-300">{isEn ? '▼ Biggest Overrates (below MAL)' : '▼ Главные переоценки (ниже MAL)'}</h3>
      {#each movers.droppers as m (m.item.id)}
        <button
          type="button"
          onclick={() => onSelectAnime(m.item)}
          class="w-full flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/60 hover:bg-slate-800/70 px-3 py-2 text-left transition cursor-pointer"
        >
          <span class="text-xs font-semibold text-white truncate">{m.item.en}</span>
          <span class="font-mono text-xs font-bold text-rose-400 shrink-0">
            {m.delta >= 0 ? '+' : ''}{m.delta.toFixed(2)} <span class="text-slate-500">({m.item.mal_score?.toFixed(2)} → {(m.item.cqi_rank ?? m.item.cqi)?.toFixed(2)})</span>
          </span>
        </button>
      {/each}
    </div>
  </div>
</div>
