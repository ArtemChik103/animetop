<script>
  let { lang = 'en', basePrefix = '', siteOrigin = 'https://artemchik103.github.io/animetop' } = $props();
  const isEn = $derived(lang === 'en');

  let dataset = $state('anime'); // 'anime' | 'reading' | 'paradox' | 'sort_bias' | 'reading_bias' | 'reading_rx' | 'reading_abl'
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
    { id: 'paradox', label: 'Adaptation Paradox', ds: 'paradox', cqi: 0, yr: 1960, g: 'all' },
    { id: 'sort_bias', label: 'Anime sort bias', ds: 'sort_bias', cqi: 0, yr: 1960, g: 'all' },
    { id: 'reading_bias', label: 'Reading sort bias (−32.2%)', ds: 'reading_bias', cqi: 0, yr: 1960, g: 'all' },
    { id: 'reading_rx', label: 'Reading RX weights', ds: 'reading_rx', cqi: 0, yr: 1960, g: 'all' },
    { id: 'reading_abl', label: 'Reading rev_adj ablation', ds: 'reading_abl', cqi: 0, yr: 1960, g: 'all' },
    { id: 'spring_2027', label: 'Spring 2027 t0 (frozen)', ds: 'spring_2027', cqi: 0, yr: 1960, g: 'all' },
    { id: 'conformal', label: 'Conformal OOF CI', ds: 'conformal', cqi: 0, yr: 1960, g: 'all' },
    { id: 'disagree_rc', label: 'LLM disagreement causes', ds: 'disagree_rc', cqi: 0, yr: 1960, g: 'all' },
    { id: 'reaction_cqi', label: 'Reaction CQI ablation', ds: 'reaction_cqi', cqi: 0, yr: 1960, g: 'all' },
    { id: 'arbitration', label: '3M ABSA arbitration', ds: 'arbitration', cqi: 0, yr: 1960, g: 'all' },
    { id: 'cross_corpus', label: 'Cross-corpus ABSA shift', ds: 'cross_corpus', cqi: 0, yr: 1960, g: 'all' },
    { id: 'spring_audit', label: 'Spring 2027 audit', ds: 'spring_audit', cqi: 0, yr: 1960, g: 'all' },
    { id: 'ranking_sens', label: 'Top-100 sensitivity', ds: 'ranking_sens', cqi: 0, yr: 1960, g: 'all' },
    { id: 'dispute_or', label: 'Dispute odds ratios', ds: 'dispute_or', cqi: 0, yr: 1960, g: 'all' },
    { id: 'arb_list', label: '308 Arbitration list', ds: 'arb_list', cqi: 0, yr: 1960, g: 'all' },
  ];

  const DATA_PATHS = {
    anime: '/data/search_index.json',
    reading: '/data/reading_lite.json',
    paradox: '/data/adaptation_paradox_report.json',
    sort_bias: '/data/mal_sort_bias_report.json',
    reading_bias: '/data/reading_mal_sort_bias_report.json',
    reading_rx: '/data/reading_reaction_weights_report.json',
    reading_abl: '/data/reading_rev_ablation_report.json',
    spring_2027: '/data/spring_2027_predictions_t0.json',
    conformal: '/data/conformal_calibration_report.json',
    disagree_rc: '/data/absa_disagreement_root_cause.json',
    reaction_cqi: '/data/reaction_cqi_ablation_report.json',
    arbitration: '/data/absa_arbitration_report.json',
    cross_corpus: '/data/reading_absa_cross_corpus_calibration.json',
    spring_audit: '/data/spring_2027_audit.json',
    ranking_sens: '/data/ranking_sensitivity_matrix.json',
    dispute_or: '/data/absa_dispute_rates.json',
    arb_list: '/data/absa_arbitration_list.json',
  };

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
      const res = await fetch(`${basePrefix}${DATA_PATHS[dataset] || DATA_PATHS.anime}`);
      if (res.ok) {
        const d = await res.json();
        if (Array.isArray(d)) {
          rows = d;
        } else if (dataset === 'paradox') {
          rows = [...(d?.best_adapters || []), ...(d?.source_stronger_studios || [])];
        } else if (dataset === 'sort_bias' || dataset === 'reading_bias') {
          rows = [...(d?.spotlight_examples || []), ...(d?.largest_bias_corrections || [])];
        } else if (dataset === 'reading_rx') {
          rows = d?.schemes || [];
        } else if (dataset === 'reading_abl') {
          rows = [
            { id: 'mal_plus_rev_raw_vs_mal', ...(d?.mal_plus_rev_raw_vs_mal || {}) },
            { id: 'mal_plus_rev_eb_vs_mal', ...(d?.mal_plus_rev_eb_vs_mal || {}) },
            { id: 'capped_15plus_eb_vs_mal', ...(d?.capped_15plus_eb_vs_mal || {}) },
          ].filter((x) => x.delta_rho != null);
        } else if (dataset === 'spring_2027') {
          rows = d?.items || [];
        } else if (dataset === 'conformal') {
          rows = d?.reliability_curve || [];
        } else if (dataset === 'disagree_rc') {
          rows = d?.anime?.by_review_bucket || [];
        } else if (dataset === 'reaction_cqi') {
          rows = d?.schemes || [];
        } else if (dataset === 'arbitration') {
          rows = d?.validity_vs_rev_adj
            ? [
                { id: 'qwen', label: 'Qwen (2M)', v: d.validity_vs_rev_adj.rho_qwen },
                { id: 'gemini', label: 'Gemini (2M)', v: d.validity_vs_rev_adj.rho_gemini },
                { id: 'arbiter', label: '3rd Arbiter', v: d.validity_vs_rev_adj.rho_arbiter },
                { id: 'm2', label: '2M Mean', v: d.validity_vs_rev_adj.rho_2m_mean },
                { id: 'm3', label: '3M Median', v: d.validity_vs_rev_adj.rho_3m_median },
              ]
            : [];
        } else if (dataset === 'cross_corpus') {
          rows = Object.entries(d?.per_axis || {}).map(([k, v]) => ({ id: k, ...(v || {}) }));
        } else if (dataset === 'spring_audit') {
          rows = d?.studio_overrides || [];
        } else if (dataset === 'ranking_sens') {
          rows = d?.matrix || [];
        } else if (dataset === 'dispute_or') {
          rows = [...(d?.by_genre || []), ...(d?.by_decade || [])];
        } else {
          rows = [];
        }
        loadedKind = dataset;
      }
    } finally {
      loading = false;
    }
  }

  const isCatalogDataset = $derived(dataset === 'anime' || dataset === 'reading');

  const matched = $derived.by(() => {
    if (dataset === 'paradox') {
      const seen = new Set();
      return rows
        .filter((r) => r?.studio && !seen.has(r.studio) && seen.add(r.studio))
        .map((r) => ({ id: r.studio, en: r.studio, sc: Number(r.mean_delta ?? 0), yr: r.n, studio: `${r.anime_wins}A/${r.source_wins}S` }))
        .sort((a, b) => b.sc - a.sc);
    }
    if (dataset === 'sort_bias' || dataset === 'reading_bias') {
      const seen = new Set();
      return rows
        .filter((r) => r?.en && !seen.has(r.en) && seen.add(r.en))
        .map((r) => ({ id: r.mal_id || r.id || r.en, en: `${r.en} (sug ${r.suggested_mean} → new ${r.newest_mean})`, sc: Number(r.gap_newest_minus_suggested ?? 0), yr: `MAL ${r.mal_score}`, studio: '' }));
    }
    if (dataset === 'reading_rx') {
      return rows.map((r) => ({ id: r.id, en: r.id, sc: Number(r.spearman_vs_east_z ?? 0), yr: `MAL ${Number(r.spearman_vs_mal ?? 0).toFixed(3)}`, studio: '' }));
    }
    if (dataset === 'reading_abl') {
      return rows.map((r) => ({ id: r.id, en: r.id, sc: Number(r.delta_rho ?? 0), yr: `P=${r.p_greater_than_zero}`, studio: '' }));
    }
    if (dataset === 'spring_2027') {
      return rows.map((r) => ({ id: r.anilist_id || r.mal_id, en: r.en, sc: Number(r.eb_expectation_t0 ?? 0), yr: r.risk_tier || '', studio: r.studio || '' }));
    }
    if (dataset === 'conformal') {
      return rows.map((r) => ({ id: r.nominal, en: `nominal ${(r.nominal * 100).toFixed(0)}%`, sc: Number(r.empirical_oof ?? 0), yr: `±${r.mean_halfwidth}`, studio: '' }));
    }
    if (dataset === 'disagree_rc') {
      return rows.map((r) => ({ id: r.bucket, en: `reviews ${r.bucket}`, sc: Number(r.mean_mae ?? 0), yr: `n=${r.n}`, studio: `>1.5: ${r.pct_gt_1_5}%` }));
    }
    if (dataset === 'reaction_cqi') {
      return rows.map((r) => ({ id: r.scheme, en: r.scheme, sc: Number(r.rho_cqi_vs_east_z ?? 0), yr: `raw ${Number(r.rho_raw_vs_east_z ?? 0).toFixed(3)}`, studio: `n=${r.n_titles}` }));
    }
    if (dataset === 'arbitration') {
      return rows.map((r) => ({ id: r.id, en: r.label, sc: Number(r.v ?? 0), yr: 'vs rev_adj', studio: '' }));
    }
    if (dataset === 'cross_corpus') {
      return rows.map((r) => ({ id: r.id, en: r.id, sc: Number(r.rho_z_delta_vs_cqi_delta ?? 0), yr: `raw ${Number(r.rho_raw_delta_vs_cqi_delta ?? 0).toFixed(3)}`, studio: `Δ ${r.paired_mean_anime_minus_source}` }));
    }
    if (dataset === 'spring_audit') {
      return rows.map((r) => ({ id: r.anilist_id, en: r.en, sc: 0, yr: r.frozen_studio, studio: r.verified_studio || 'TBA' }));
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

  const apiEndpointMap = {
    anime: 'catalog.parquet',
    reading: 'reading.parquet',
    paradox: 'adaptation-paradox.json',
    sort_bias: 'mal-sort-bias.json',
    reading_bias: 'reading-mal-sort-bias.json',
    reading_rx: 'reading-reaction-weights.json',
    reading_abl: 'reading-rev-ablation.json',
    spring_2027: 'spring-2027-predictions.json',
    conformal: 'conformal-calibration.json',
    disagree_rc: 'absa-disagreement-root-cause.json',
    reaction_cqi: 'reaction-cqi-ablation.json',
    arbitration: 'absa-arbitration.json',
    cross_corpus: 'reading-cross-corpus-calibration.json',
    spring_audit: 'spring-2027-audit.json',
  };
  const apiUrl = $derived(`${siteOrigin}/api/v1/${apiEndpointMap[dataset] || 'catalog.parquet'}`);
  const snippetCurl = $derived(
    dataset === 'paradox'
      ? `curl -sL "${siteOrigin}/api/v1/adaptation-paradox.json" | jq '.best_adapters[:${limit}]'`
      : dataset === 'sort_bias' || dataset === 'reading_bias'
        ? `curl -sL "${apiUrl}" | jq '{n_paired_capped_titles, std_reduction_pct, top: .largest_bias_corrections[:${limit}]}'`
        : dataset === 'reading_rx'
          ? `curl -sL "${apiUrl}" | jq '{n_titles_evaluated, best_scheme_east, schemes}'`
          : dataset === 'reading_abl'
            ? `curl -sL "${apiUrl}" | jq '{n_titles, decision, mal_plus_rev_eb_vs_mal}'`
            : `curl -sL "${siteOrigin}/api/v1/${dataset === 'reading' ? 'reading.csv' : 'catalog.json'}" | ${dataset === 'reading' ? `head -n ${Number(limit) + 1}` : `jq '[.[] | select((.cqi_rank // .cqi // 0) >= ${minCqi})][:${limit}]'`}`
  );
  const snippetPandas = $derived(
    dataset === 'reading'
      ? `import pandas as pd\ndf = pd.read_parquet("${siteOrigin}/api/v1/reading.parquet")\nprint(df[df["cqi_rank"] >= ${minCqi}].head(${limit})[["en","reading_category","cqi_rank"]])`
      : dataset === 'anime'
        ? `import pandas as pd\ndf = pd.read_parquet("${siteOrigin}/api/v1/catalog.parquet")\nprint(df[(df["cqi_rank"] >= ${minCqi}) & (df["year"] >= ${yearMin})].head(${limit})[["en","year","cqi_rank"]])`
        : `import json, urllib.request\nd = json.load(urllib.request.urlopen("${apiUrl}"))\nprint(json.dumps(d, indent=2)[:800])`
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
      <h2 class="text-lg font-black text-white">{isEn ? 'Query Anime, Reading & Audit Datasets' : 'Фильтр по Anime, Reading и научным отчётам'}</h2>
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
        <option value="anime">Anime (catalog.parquet)</option>
        <option value="reading">Reading (reading.parquet / csv / reading-lite.json)</option>
        <option value="paradox">Adaptation Paradox</option>
        <option value="sort_bias">mal-sort-bias.json</option>
        <option value="reading_bias">reading-mal-sort-bias.json</option>
        <option value="reading_rx">reading-reaction-weights.json</option>
        <option value="reading_abl">reading-rev-ablation.json</option>
      </select>
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Min CQI</span>
      <input type="number" step="0.1" min="5" max="9.5" bind:value={minCqi} disabled={!isCatalogDataset} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 font-mono disabled:opacity-40" />
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Year ≥</span>
      <input type="number" step="5" min="1960" max="2026" bind:value={yearMin} disabled={!isCatalogDataset} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 font-mono disabled:opacity-40" />
    </label>
    <label class="space-y-1">
      <span class="text-[10px] uppercase text-slate-400">Genre</span>
      <select bind:value={genre} disabled={!isCatalogDataset} class="w-full rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 disabled:opacity-40">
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
          <span class="text-cyan-300 shrink-0">{m.sc >= 0 && !isCatalogDataset ? '+' : ''}{m.sc.toFixed(isCatalogDataset ? 2 : 4)}</span>
        </div>
      {/each}
    </div>
  {/if}

  <div class="grid grid-cols-1 lg:grid-cols-2 gap-3 text-[11px] font-mono">
    <div class="rounded-xl border border-slate-800 bg-slate-950 p-3 space-y-1.5">
      <div class="flex justify-between"><span class="text-[10px] uppercase font-sans font-bold text-slate-400">cURL + jq / CSV</span><button type="button" onclick={() => copy('curl', snippetCurl)} class="text-cyan-300 hover:text-white cursor-pointer">{copied === 'curl' ? 'Copied!' : 'Copy'}</button></div>
      <code class="block text-cyan-300 break-all whitespace-pre-wrap">{snippetCurl}</code>
    </div>
    <div class="rounded-xl border border-slate-800 bg-slate-950 p-3 space-y-1.5">
      <div class="flex justify-between"><span class="text-[10px] uppercase font-sans font-bold text-slate-400">Python pandas ({apiUrl.endsWith('.parquet') ? 'Parquet' : 'JSON'})</span><button type="button" onclick={() => copy('py', snippetPandas)} class="text-emerald-300 hover:text-white cursor-pointer">{copied === 'py' ? 'Copied!' : 'Copy'}</button></div>
      <code class="block text-emerald-300 break-all whitespace-pre-wrap">{snippetPandas}</code>
    </div>
  </div>
</section>
