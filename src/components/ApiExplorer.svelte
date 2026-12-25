<script>
  let { lang = 'ru', basePrefix = '', siteOrigin = 'https://artemchik103.github.io/animetop' } = $props();
  const isEn = $derived(lang === 'en');

  let dataset = $state('anime'); // 'anime' | 'reading' | 'paradox'
  let minCqi = $state(8.0);
  let yearMin = $state(1960);
  let genre = $state('all');
  let limit = $state(5);
  let rows = $state([]);
  let loading = $state(false);
  let loadedKind = $state('');
  let copied = $state('');

  const PRESETS = [
    { id: 'classic', label: '1960–1989 Gems', ds: 'anime', cqi: 7.5, yr: 1960, g: 'all' },
    { id: 'reading', label: 'Top Reading ≥8.5', ds: 'reading', cqi: 8.5, yr: 1960, g: 'all' },
    { id: 'paradox', label: 'Adaptation Paradox (Studios)', ds: 'paradox', cqi: 0, yr: 1960, g: 'all' },
  ];

  /** @param {any} p */
  async function applyPreset(p) {
    dataset = p.ds;
    minCqi = p.cqi;
    yearMin = p.yr;
    genre = p.g;
    rows = [];
    loadedKind = '';
    await ensureData();
  }

  const GENRES = ['all', 'Action', 'Adventure', 'Comedy', 'Drama', 'Fantasy', 'Mystery', 'Psychological', 'Romance', 'Sci-Fi', 'Slice of Life', 'Sports'];

  async function ensureData() {
    if (loadedKind === dataset && rows.length) return;
    loading = true;
    try {
      const path =
        dataset === 'reading'
          ? `${basePrefix}/data/reading_lite.json`
          : dataset === 'paradox'
            ? `${basePrefix}/data/adaptation_paradox_report.json`
            : `${basePrefix}/data/search_index.json`;
      const res = await fetch(path);
      if (res.ok) {
        const d = await res.json();
        rows = Array.isArray(d) ? d : (dataset === 'paradox' ? [...(d?.best_adapters || []), ...(d?.source_stronger_studios || [])] : []);
        loadedKind = dataset;
      }
    } finally {
      loading = false;
    }
  }

  const matched = $derived.by(() => {
    if (dataset === 'paradox') {
      const seen = new Set();
      return rows
        .filter((r) => r?.studio && !seen.has(r.studio) && seen.add(r.studio))
        .map((r) => ({ id: r.studio, en: r.studio, sc: Number(r.mean_delta ?? 0), yr: r.n, studio: `${r.anime_wins}A/${r.source_wins}S` }))
        .sort((a, b) => b.sc - a.sc);
    }
    const out = [];
    for (const r of rows) {
      const sc = Number(r.cqi_rank ?? r.c ?? 0);
      const yr = Number(r.year ?? r.y ?? 0);
      const gs = r.genres ?? r.g ?? [];
      if (sc < minCqi) continue;
      if (yr > 0 && yr < yearMin) continue;
      if (genre !== 'all' && !gs.includes(genre)) continue;
      out.push({ id: r.id ?? r.mal_id, en: r.en, sc, yr, studio: r.studio ?? r.s ?? r.reading_category ?? '' });
    }
    return out.sort((a, b) => b.sc - a.sc);
  });

  const apiUrl = $derived(`${siteOrigin}/api/v1/${dataset === 'reading' ? 'reading-lite.json' : dataset === 'paradox' ? 'adaptation-paradox.json' : 'catalog.parquet'}`);
  const snippetCurl = $derived(
    dataset === 'paradox'
      ? `curl -sL "${siteOrigin}/api/v1/adaptation-paradox.json" | jq '.best_adapters[:${limit}]'`
      : `curl -sL "${siteOrigin}/api/v1/${dataset === 'reading' ? 'reading-lite.json' : 'catalog.json'}" | jq '[.[] | select((.cqi_rank // .cqi // 0) >= ${minCqi})][:${limit}]'`
  );
  const snippetPandas = $derived(
    dataset === 'reading'
      ? `import pandas as pd\ndf = pd.read_json("${siteOrigin}/api/v1/reading-lite.json")\nprint(df[df["cqi_rank"] >= ${minCqi}].head(${limit})[["en","reading_category","cqi_rank"]])`
      : dataset === 'paradox'
        ? `import json, urllib.request\nd = json.load(urllib.request.urlopen("${siteOrigin}/api/v1/adaptation-paradox.json"))\nprint(d["best_adapters"][:${limit}], d["best_directors"][:${limit}])`
        : `import pandas as pd\ndf = pd.read_parquet("${siteOrigin}/api/v1/catalog.parquet")\nprint(df[(df["cqi_rank"] >= ${minCqi}) & (df["year"] >= ${yearMin})].head(${limit})[["en","year","cqi_rank"]])`
  );

  /** @param {string} key @param {string} txt */
  async function copy(key, txt) {
    try {
      await navigator.clipboard.writeText(txt);
      copied = key;
      setTimeout(() => { if (copied === key) copied = ''; }, 1800);
    } catch { /* ignore clipboard errors */ }
  }
</script>

<section id="api-explorer" class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <div class="text-[10px] font-bold uppercase tracking-wider text-cyan-300">{isEn ? 'Live Query Builder' : 'Интерактивный конструктор запросов'}</div>
      <h2 class="text-lg font-black text-white">{isEn ? 'Query Anime & Reading Datasets' : 'Фильтр по Anime и Reading датасетам'}</h2>
    </div>
    <button type="button" onclick={ensureData} class="rounded-xl border border-cyan-500/60 bg-cyan-950/60 hover:bg-cyan-900/70 px-3.5 py-2 text-xs font-bold text-cyan-100 cursor-pointer">
      {loading ? '…' : (loadedKind === dataset && rows.length ? `${isEn ? 'Loaded' : 'Загружено'}: ${rows.length}` : (isEn ? 'Load Preview Data' : 'Загрузить данные'))}
    </button>
  </div>

  <div class="flex flex-wrap gap-1.5 text-[11px]">
    {#each PRESETS as p (p.id)}
      <button type="button" onclick={() => applyPreset(p)} class="rounded-lg border border-slate-700 bg-slate-950 hover:border-cyan-500/60 px-2.5 py-1 text-slate-300 hover:text-white cursor-pointer">{p.label}</button>
    {/each}
  </div>

  <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Dataset</span>
      <select bind:value={dataset} onchange={() => { rows = []; loadedKind = ''; }} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100">
        <option value="anime">Anime (catalog)</option>
        <option value="reading">Reading Edition (lite)</option>
        <option value="paradox">Adaptation Paradox</option>
      </select>
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Min CQI</span>
      <input type="number" step="0.1" min="5" max="9.5" bind:value={minCqi} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 font-mono" />
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Year ≥</span>
      <input type="number" step="5" min="1960" max="2026" bind:value={yearMin} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 font-mono" />
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Genre</span>
      <select bind:value={genre} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100">
        {#each GENRES as g (g)}<option value={g}>{g}</option>{/each}
      </select>
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Limit</span>
      <input type="number" min="1" max="25" bind:value={limit} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 font-mono" />
    </label>
  </div>

  {#if rows.length}
    <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs space-y-1.5">
      <div class="text-[10px] font-mono text-emerald-300">{isEn ? 'Matches:' : 'Совпадений:'} {matched.length}</div>
      {#each matched.slice(0, limit) as m (m.id)}
        <div class="flex items-center justify-between gap-2 font-mono text-[11px] border-t border-slate-800/60 pt-1">
          <span class="font-sans text-slate-100 truncate">{m.en} <span class="text-slate-400 font-mono text-[10px]">{m.yr || ''}</span></span>
          <span class="text-cyan-300 shrink-0">{m.sc.toFixed(2)}</span>
        </div>
      {/each}
    </div>
  {/if}

  <div class="grid grid-cols-1 lg:grid-cols-2 gap-3 text-[11px] font-mono">
    <div class="rounded-xl border border-slate-800 bg-slate-950 p-3 space-y-1.5">
      <div class="flex justify-between"><span class="text-[10px] uppercase font-sans font-bold text-slate-400">cURL + jq</span><button type="button" onclick={() => copy('curl', snippetCurl)} class="text-cyan-300 hover:text-white cursor-pointer">{copied === 'curl' ? 'Copied!' : 'Copy'}</button></div>
      <code class="block text-cyan-300 break-all whitespace-pre-wrap">{snippetCurl}</code>
    </div>
    <div class="rounded-xl border border-slate-800 bg-slate-950 p-3 space-y-1.5">
      <div class="flex justify-between"><span class="text-[10px] uppercase font-sans font-bold text-slate-400">Python pandas ({apiUrl.endsWith('.parquet') ? 'Parquet' : 'JSON'})</span><button type="button" onclick={() => copy('py', snippetPandas)} class="text-emerald-300 hover:text-white cursor-pointer">{copied === 'py' ? 'Copied!' : 'Copy'}</button></div>
      <code class="block text-emerald-300 break-all whitespace-pre-wrap">{snippetPandas}</code>
    </div>
  </div>
</section>
