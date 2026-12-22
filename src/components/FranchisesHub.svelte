<script>
  import { untrack } from 'svelte';

  let { franchises = [], sequelUplifts = [], lang = 'ru', totalCount = 0 } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const isEn = $derived(lang === 'en');
  let query = $state('');
  let sortBy = $state('parts'); // 'parts' | 'avg' | 'peak'
  let visibleLimit = $state(24);
  let showUplifts = $state(true);

  const svgFallbackDataUri = `data:image/svg+xml;utf8,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='64' height='92' viewBox='0 0 64 92'><rect width='64' height='92' fill='%230f172a'/><text x='32' y='48' fill='%23818cf8' font-family='sans-serif' font-size='14' font-weight='700' text-anchor='middle'>AT</text></svg>`)}`;

  /** @param {string | undefined} p */
  function resolvePoster(p) {
    if (!p) return '';
    if (p.startsWith('/posters/') && (!basePrefix || !p.startsWith(`${basePrefix}/`))) return `${basePrefix}${p}`;
    return p;
  }

  /** @param {Array<any>} entries */
  function sparkPoints(entries, width = 260, height = 56) {
    const vals = entries.map((e) => Number(e.cqi_rank ?? e.cqi ?? 0));
    const minV = Math.min(...vals, 6.5);
    const maxV = Math.max(...vals, 9.3);
    const span = Math.max(0.4, maxV - minV);
    return vals
      .map((v, i) => {
        const x = entries.length === 1 ? width / 2 : (i / (entries.length - 1)) * (width - 16) + 8;
        const y = height - 8 - ((v - minV) / span) * (height - 16);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');
  }

  let allFranchises = $state(untrack(() => franchises));
  let filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    let list = q
      ? allFranchises.filter(
          (fr) =>
            String(fr.title || '').toLowerCase().includes(q) ||
            (fr.entries || []).some((e) => String(e.en || '').toLowerCase().includes(q))
        )
      : [...allFranchises];
    list.sort((a, b) => {
      if (sortBy === 'avg') return b.avgCqi - a.avgCqi;
      if (sortBy === 'peak') return b.maxCqi - a.maxCqi;
      if (b.entries.length !== a.entries.length) return b.entries.length - a.entries.length;
      return b.avgCqi - a.avgCqi;
    });
    return list;
  });

  // Load full franchises list client-side when SSR ships a slim slice
  $effect(() => {
    if (allFranchises.length < totalCount && typeof window !== 'undefined') {
      fetch(`${basePrefix}/data/franchises_index.json`)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (Array.isArray(data) && data.length > allFranchises.length) {
            allFranchises = data;
          }
        })
        .catch(() => {});
    }
  });
</script>

<div class="space-y-6">
  {#if sequelUplifts.length > 0}
    <section class="rounded-2xl border border-emerald-800/50 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-lg font-black text-emerald-300">
            {isEn
              ? 'Where the Sequel Truly Beat the Original (after B_seq)'
              : 'Где сиквел реально превзошёл оригинал (после B_seq)'}
          </h2>
          <p class="text-xs text-slate-400 mt-0.5">
            {isEn
              ? 'Net uplift CQI_rank(sequel) − CQI_rank(root) after funnel-attrition discount, alongside raw MAL delta.'
              : 'Чистый прирост CQI_rank(сиквел) − CQI_rank(корень) после штрафа воронки выживших зрителей рядом с сырой дельтой MAL.'}
          </p>
        </div>
        <button
          type="button"
          onclick={() => (showUplifts = !showUplifts)}
          class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1 text-xs font-semibold text-slate-300 cursor-pointer"
        >
          {showUplifts ? (isEn ? 'Hide' : 'Скрыть') : (isEn ? 'Show' : 'Показать')}
        </button>
      </div>
      {#if showUplifts}
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
          {#each sequelUplifts as u, idx (`${u.key}-${u.sequel.id}`)}
            <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3 space-y-1.5">
              <div class="flex items-center justify-between font-mono text-[10px]">
                <span class="text-slate-400">#{idx + 1} • {String(u.franchise || '').slice(0, 22)}</span>
                <span class="font-black text-emerald-400">+{Number(u.cqiUplift).toFixed(2)} CQI</span>
              </div>
              <a href={`${basePrefix}${isEn ? '/en' : ''}/anime/${u.sequel.id}/`} class="block font-bold text-white hover:text-emerald-300 truncate">{u.sequel.en}</a>
              <div class="text-[11px] text-slate-400 truncate">vs {u.root.en}</div>
              <div class="flex justify-between font-mono text-[10px] pt-1 border-t border-slate-800/70">
                <span class="text-slate-300">MAL Δ {u.malDelta >= 0 ? '+' : ''}{Number(u.malDelta).toFixed(2)}</span>
                <span class="text-rose-300">B_seq {Number(u.bSeq).toFixed(2)}</span>
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </section>
  {/if}

  <div class="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-800 bg-slate-900/90 p-4 text-xs">
    <input
      type="text"
      bind:value={query}
      oninput={() => (visibleLimit = 24)}
      placeholder={isEn ? 'Search franchise or entry (e.g. Gintama, JoJo, Fate)...' : 'Поиск франшизы или части (Gintama, JoJo, Fate)...'}
      class="flex-1 min-w-[220px] rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2 text-xs text-slate-100 placeholder-slate-400 focus:border-purple-500 focus:outline-none"
    />
    <select aria-label={isEn ? 'Sort franchises' : 'Сортировка франшиз'} bind:value={sortBy} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
      <option value="parts">{isEn ? 'Sort: Most entries' : 'По числу частей'}</option>
      <option value="avg">{isEn ? 'Sort: Highest Avg CQI' : 'По среднему CQI'}</option>
      <option value="peak">{isEn ? 'Sort: Highest Peak CQI' : 'По пиковому CQI'}</option>
    </select>
    <span class="font-mono text-slate-400 shrink-0">
      {isEn ? `Showing ${Math.min(visibleLimit, filtered.length)} of ${filtered.length}` : `Показано ${Math.min(visibleLimit, filtered.length)} из ${filtered.length}`}
    </span>
  </div>

  <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
    {#each filtered.slice(0, visibleLimit) as fr (fr.key)}
      <section id={String(fr.key).toLowerCase()} class="perf-card scroll-mt-20 rounded-2xl border border-slate-800 bg-slate-900/85 p-5 shadow-xl space-y-4">
        <div class="flex items-start gap-4">
          {#if fr.poster}
            <img
              src={resolvePoster(fr.poster)}
              alt={fr.title}
              width="64"
              height="92"
              loading="lazy"
              decoding="async"
              class="w-16 h-[92px] rounded-xl object-cover border border-slate-700 shrink-0 bg-slate-950"
              onerror={(e) => {
                const img = /** @type {HTMLImageElement} */ (e.currentTarget);
                img.onerror = null;
                img.src = svgFallbackDataUri;
              }}
            />
          {/if}
          <div class="flex-1 min-w-0">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h2 class="text-base sm:text-lg font-black text-white truncate">{fr.title}</h2>
              <span class="rounded-full bg-indigo-500/20 border border-indigo-500/30 px-2.5 py-0.5 text-[11px] font-mono font-bold text-indigo-300 shrink-0">
                {fr.entries.length} {isEn ? 'entries' : 'частей'}
              </span>
            </div>
            <div class="mt-1 flex flex-wrap gap-3 text-[11px] font-mono text-slate-400">
              <span>{isEn ? 'Avg CQI' : 'Ср. CQI'}: <strong class="text-emerald-400">{fr.avgCqi.toFixed(2)}</strong></span>
              <span>{isEn ? 'Peak' : 'Пик'}: <strong class="text-amber-300">{fr.maxCqi.toFixed(2)}</strong></span>
              <span>{isEn ? 'Min' : 'Минимум'}: <strong class="text-slate-300">{fr.minCqi.toFixed(2)}</strong></span>
            </div>
            <svg viewBox="0 0 260 56" class="w-full max-w-[260px] h-14 mt-2 overflow-visible" role="img" aria-label={`${isEn ? 'Quality curve' : 'Кривая качества'} ${fr.title}`}>
              <polyline fill="none" stroke="#34d399" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points={sparkPoints(fr.entries)} />
              {#each fr.entries as e, idx (e.id)}
                {@const vals = fr.entries.map((x) => Number(x.cqi_rank ?? 0))}
                {@const minV = Math.min(...vals, 6.5)}
                {@const maxV = Math.max(...vals, 9.3)}
                {@const span = Math.max(0.4, maxV - minV)}
                {@const cx = fr.entries.length === 1 ? 130 : (idx / (fr.entries.length - 1)) * 244 + 8}
                {@const cy = 48 - ((vals[idx] - minV) / span) * 40}
                <circle cx={cx.toFixed(1)} cy={cy.toFixed(1)} r="3.5" fill="#818cf8" stroke="#0f172a" stroke-width="1.5"><title>{`${e.en} (${e.year || '—'}): CQI ${vals[idx].toFixed(2)}`}</title></circle>
              {/each}
            </svg>
          </div>
        </div>
        <ol class="space-y-1.5 border-t border-slate-800/80 pt-3">
          {#each fr.entries as e, idx (e.id)}
            <li class="flex items-center justify-between gap-2 text-xs rounded-lg bg-slate-950/60 hover:bg-slate-800/60 px-2.5 py-1.5 transition">
              <div class="flex items-center gap-2 min-w-0">
                <span class="font-mono text-[10px] text-slate-400 w-5 shrink-0">{idx + 1}.</span>
                <a href={`${basePrefix}${isEn ? '/en' : ''}/anime/${e.id}/`} class="font-medium text-slate-200 hover:text-indigo-300 truncate">{e.en}</a>
                {#if e.year}<span class="text-[10px] font-mono text-slate-400 shrink-0">({e.year})</span>{/if}
              </div>
              <div class="flex items-center gap-2 font-mono text-[11px] shrink-0">
                {#if Number(e.discount || 0) < -0.005}<span class="text-rose-400 text-[10px]">{Number(e.discount).toFixed(2)}</span>{/if}
                <span class="text-slate-400">MAL {Number(e.mal || 0).toFixed(2)}</span>
                <span class="font-bold text-emerald-400 w-10 text-right">{Number(e.cqi_rank || 0).toFixed(2)}</span>
              </div>
            </li>
          {/each}
        </ol>
      </section>
    {/each}
  </div>

  {#if filtered.length > visibleLimit}
    <div class="text-center pt-2">
      <button
        type="button"
        onclick={() => (visibleLimit += 36)}
        class="rounded-xl border border-purple-500/50 bg-purple-950/50 hover:bg-purple-900/60 px-5 py-2.5 text-xs font-bold text-purple-200 cursor-pointer transition"
      >
        {isEn ? `Show more (${filtered.length - visibleLimit} left)` : `Показать ещё (${filtered.length - visibleLimit})`}
      </button>
    </div>
  {/if}
</div>
