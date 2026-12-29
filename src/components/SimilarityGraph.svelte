<script>
  import { onMount, untrack } from 'svelte';
  import { loadLang } from '../utils/i18n.js';
  import { hydrateCatalogLite } from '../utils/catalogLite.js';

  let { items = [], totalCount = 0, initialLang = null } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let allItems = $state(untrack(() => items));
  let lang = $state(untrack(() => (initialLang === 'en' ? 'en' : 'ru')));
  let centerId = $state(untrack(() => String(items.find((x) => String(x.mal_id) === '19')?.mal_id || items[0]?.mal_id || '820')));
  let search = $state('');
  let genreFilter = $state('all');

  const AXES = ['plot', 'animation', 'sound', 'characters', 'pacing'];
  const byId = $derived(new Map(allItems.map((x) => [String(x.mal_id || x.id), x])));
  const center = $derived(byId.get(centerId) || allItems[0]);
  const genres = $derived(Array.from(new Set(allItems.flatMap((x) => x.genres || []))).sort());

  /** @param {any} it */
  function vec(it) {
    const out = [];
    for (const k of AXES) {
      const raw = it?.aspects?.[k];
      const n = Number(typeof raw === 'object' ? raw?.score : raw);
      out.push(Number.isFinite(n) && n > 0 ? n : null);
    }
    return out;
  }

  /** @param {any} a @param {any} b */
  function simScore(a, b) {
    const va = vec(a);
    const vb = vec(b);
    let dot = 0, na = 0, nb = 0, shared = 0;
    for (let i = 0; i < 5; i++) {
      if (va[i] != null && vb[i] != null) {
        dot += va[i] * vb[i];
        na += va[i] * va[i];
        nb += vb[i] * vb[i];
        shared++;
      }
    }
    const cos = shared >= 2 && na > 0 && nb > 0 ? dot / (Math.sqrt(na) * Math.sqrt(nb)) : 0.7;
    const ga = new Set(a.genres || []);
    const gb = new Set(b.genres || []);
    let inter = 0;
    for (const g of ga) if (gb.has(g)) inter++;
    const union = new Set([...ga, ...gb]).size || 1;
    const jaccard = inter / union;
    const textA = (a.similar_to || []).map((s) => String(s).toLowerCase());
    const bName = String(b.en || '').toLowerCase();
    const mentioned = textA.some((s) => s.length > 3 && (bName.includes(s) || s.includes(bName))) ? 0.14 : 0;
    return 0.50 * cos + 0.36 * jaccard + mentioned;
  }

  const neighbors = $derived.by(() => {
    if (!center) return [];
    const cid = String(center.mal_id || center.id);
    return allItems
      .filter((it) => {
        const id = String(it.mal_id || it.id);
        if (id === cid) return false;
        if (genreFilter !== 'all' && !(it.genres || []).includes(genreFilter)) return false;
        return true;
      })
      .map((it) => ({ item: it, score: simScore(center, it) }))
      .sort((a, b) => b.score - a.score)
      .slice(0, 12);
  });

  const nodes = $derived.by(() => {
    return neighbors.map((n, i) => {
      const inner = i < 6;
      const ring = inner ? 132 : 228;
      const idx = inner ? i : i - 6;
      const count = inner ? Math.min(6, neighbors.length) : Math.max(1, neighbors.length - 6);
      const offset = inner ? 0 : Math.PI / count;
      const angle = (idx / count) * Math.PI * 2 - Math.PI / 2 + offset;
      const x = 360 + Math.cos(angle) * ring;
      const y = 270 + Math.sin(angle) * (ring * 0.90);
      return { ...n, x, y };
    });
  });

  const searchHits = $derived.by(() => {
    const q = search.trim().toLowerCase();
    if (!q) return [];
    return allItems.filter((it) => `${it.en || ''} ${it.ru || ''}`.toLowerCase().includes(q)).slice(0, 8);
  });

  onMount(async () => {
    const qLang = new URLSearchParams(window.location.search).get('lang');
    lang = initialLang === 'en' || qLang === 'en' ? 'en' : 'ru';
    const onLang = (e) => { if (e?.detail === 'en' || e?.detail === 'ru') lang = e.detail; };
    window.addEventListener('animetop-lang-change', onLang);
    if (!totalCount || allItems.length < totalCount) {
      try {
        const res = await fetch(`${basePrefix}/data/catalog_lite.json`);
        if (res.ok) {
          const full = await res.json();
          if (Array.isArray(full) && full.length > allItems.length) {
            allItems = hydrateCatalogLite(full);
          }
        }
      } catch { /* ignore */ }
    }
    const qId = new URLSearchParams(window.location.search).get('id');
    if (qId && byId.has(qId)) centerId = qId;
    return () => window.removeEventListener('animetop-lang-change', onLang);
  });
</script>

<div class="space-y-5">
  <div class="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-800 bg-slate-900/90 p-4">
    <div class="relative flex-1 min-w-[220px]">
      <input type="text" bind:value={search} placeholder={lang === 'en' ? 'Recenter graph on any anime...' : 'Перецентрировать граф на любое аниме...'} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-purple-500 focus:outline-none" />
      {#if searchHits.length > 0}
        <div class="absolute left-0 right-0 top-10 z-20 rounded-xl border border-slate-700 bg-slate-950 shadow-2xl divide-y divide-slate-800 overflow-hidden">
          {#each searchHits as hit (hit.mal_id || hit.id)}
            <button type="button" onclick={() => { centerId = String(hit.mal_id || hit.id); search = ''; }} class="w-full px-3 py-2 text-left text-xs text-slate-200 hover:bg-slate-800 flex justify-between cursor-pointer">
              <span class="truncate">{hit.en}</span>
              <span class="font-mono text-emerald-400 ml-2 shrink-0">{Number(hit.cqi_rank ?? 0).toFixed(2)}</span>
            </button>
          {/each}
        </div>
      {/if}
    </div>
    <select bind:value={genreFilter} aria-label="Genre filter" class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
      <option value="all">{lang === 'en' ? 'All genres' : 'Все жанры'}</option>
      {#each genres as g}
        <option value={g}>{g}</option>
      {/each}
    </select>
    {#if center}
      <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${center.mal_id || center.id}/`} class="rounded-xl border border-indigo-500/50 bg-indigo-950/60 hover:bg-indigo-900/60 px-3.5 py-2 text-xs font-semibold text-indigo-200 whitespace-nowrap">
        {lang === 'en' ? 'Open title page' : 'Открыть карточку'}
      </a>
    {/if}
  </div>

  {#if center}
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      <div class="hidden sm:block lg:col-span-8 rounded-2xl border border-slate-800 bg-slate-950/90 p-3 shadow-2xl overflow-hidden">
        <svg viewBox="0 0 720 560" class="w-full h-auto select-none">
          {#each nodes as n (n.item.mal_id || n.item.id)}
            <line x1="360" y1="280" x2={n.x} y2={n.y + 10} stroke={n.score > 0.72 ? '#10b981' : '#6366f1'} stroke-opacity={Math.max(0.2, n.score - 0.15)} stroke-width={1 + n.score * 2} />
          {/each}
          <!-- Neighbor nodes -->
          {#each nodes as n (n.item.mal_id || n.item.id)}
            {@const cy = n.y + 10}
            {@const isAbove = cy < 270}
            {@const rawName = String(n.item.en || '')}
            {@const shortName = rawName.length > 22 ? `${rawName.slice(0, 12).trimEnd()}…${rawName.slice(-7).trimStart()}` : rawName}
            <g class="cursor-pointer" onclick={() => (centerId = String(n.item.mal_id || n.item.id))} role="button" tabindex="0" onkeydown={(e) => e.key === 'Enter' && (centerId = String(n.item.mal_id || n.item.id))}>
              <title>{rawName} ({Math.round(n.score * 100)}% • CQI {Number(n.item.cqi_rank ?? 0).toFixed(2)})</title>
              <circle cx={n.x} cy={cy} r="27" fill="#0f172a" stroke="#6366f1" stroke-width="2" />
              <text x={n.x} y={cy - 2} text-anchor="middle" fill="#6ee7b7" font-size="11" font-family="monospace" font-weight="700">{Number(n.item.cqi_rank ?? 0).toFixed(2)}</text>
              <text x={n.x} y={cy + 11} text-anchor="middle" fill="#94a3b8" font-size="8" font-family="monospace">{Math.round(n.score * 100)}%</text>
              <text x={n.x} y={isAbove ? cy - 35 : cy + 41} text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="600">{shortName}</text>
            </g>
          {/each}
          <!-- Center node -->
          <g>
            <circle cx="360" cy="280" r="44" fill="#312e81" stroke="#34d399" stroke-width="3" />
            <text x="360" y="274" text-anchor="middle" fill="#ffffff" font-size="13" font-family="monospace" font-weight="800">{Number(center.cqi_rank ?? 0).toFixed(2)}</text>
            <text x="360" y="290" text-anchor="middle" fill="#a7f3d0" font-size="9" font-family="monospace">{lang === 'en' ? 'CENTER' : 'ЦЕНТР'}</text>
            <text x="360" y="340" text-anchor="middle" fill="#ffffff" font-size="11.5" font-weight="800">{String(center.en || '').length > 28 ? `${String(center.en).slice(0, 26).trimEnd()}…` : String(center.en || '')}</text>
          </g>
        </svg>
      </div>

      <div class="lg:col-span-4 rounded-2xl border border-slate-800 bg-slate-900/90 p-4 space-y-2.5">
        <div class="text-xs font-bold uppercase tracking-wider text-purple-300">
          {lang === 'en' ? 'Closest 5D Cluster' : 'Ближайший 5D-кластер'}
        </div>
        {#each neighbors as n (n.item.mal_id || n.item.id)}
          <button type="button" onclick={() => (centerId = String(n.item.mal_id || n.item.id))} class="w-full flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 hover:border-emerald-500/50 px-3 py-2 text-left transition cursor-pointer">
            <div class="min-w-0">
              <div class="text-xs font-bold text-white truncate">{n.item.en}</div>
              <div class="text-[10px] text-slate-400 truncate">{n.item.studio} • {(n.item.genres || []).slice(0, 2).join(', ')}</div>
            </div>
            <div class="text-right font-mono shrink-0">
              <div class="text-xs font-bold text-emerald-400">{Number(n.item.cqi_rank ?? 0).toFixed(2)}</div>
              <div class="text-[10px] text-purple-300">{Math.round(n.score * 100)}% sim</div>
            </div>
          </button>
        {/each}
      </div>
    </div>
  {/if}
</div>
