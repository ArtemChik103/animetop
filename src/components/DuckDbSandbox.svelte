<script>
  let { lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const cleanBase = $derived((basePrefix || '').replace(/\/+$/, ''));

  const PRESETS = [
    {
      id: 'top_cqi_vs_mal',
      labelRu: 'Топ-15 CQI vs MAL',
      labelEn: 'Top-15 CQI vs MAL',
      sql: `SELECT global_rank, title_en, year, studio, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 2) AS cqi, ROUND(delta_vs_mal, 2) AS delta
FROM anime
ORDER BY cqi_rank DESC
LIMIT 15;`,
    },
    {
      id: 'east_west_gap',
      labelRu: 'Разрыв Восток − Запад',
      labelEn: 'Biggest East−West Gaps',
      sql: `SELECT title_en, year, members, ROUND(z_east, 2) AS z_east, ROUND(z_west, 2) AS z_west, ROUND(z_east - z_west, 2) AS ew_gap
FROM anime
WHERE members >= 25000 AND z_east IS NOT NULL AND z_west IS NOT NULL
ORDER BY ABS(z_east - z_west) DESC
LIMIT 15;`,
    },
    {
      id: 'hidden_gems',
      labelRu: 'Нишевые находки (<200K)',
      labelEn: 'Niche Gems (<200K)',
      sql: `SELECT title_en, year, members, ROUND(cqi_rank, 2) AS cqi, ROUND(mal_score, 2) AS mal, ROUND(delta_vs_mal, 2) AS delta
FROM anime
WHERE is_hidden_gem = true AND members < 200000
ORDER BY cqi_rank DESC
LIMIT 15;`,
    },
    {
      id: 'reading_formats',
      labelRu: 'Чтение: манга vs манхва',
      labelEn: 'Reading: Formats Avg',
      sql: `SELECT reading_category, COUNT(*) AS titles, ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(score_anilist), 2) AS avg_al, ROUND(AVG(score_bangumi), 2) AS avg_bgm
FROM reading
GROUP BY reading_category
ORDER BY avg_cqi DESC;`,
    },
    {
      id: 'studio_mean',
      labelRu: 'Студии (n ≥ 10)',
      labelEn: 'Studios Mean CQI (n≥10)',
      sql: `SELECT studio, COUNT(*) AS n, ROUND(AVG(cqi_rank), 3) AS mean_cqi,
       ROUND(AVG(delta_vs_mal), 3) AS mean_delta
FROM anime
WHERE studio IS NOT NULL AND studio != '' AND studio != 'Unknown'
GROUP BY studio
HAVING COUNT(*) >= 10
ORDER BY mean_cqi DESC
LIMIT 15;`,
    },
    {
      id: 'hype_drops_2026',
      labelRu: 'Просадки хайпа 2026',
      labelEn: '2026 Hype Drops',
      sql: `SELECT title_en, studio, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 2) AS cqi,
       ROUND(cqi_rank - mal_score, 2) AS cqi_minus_mal, confidence_tier
FROM anime
WHERE year = 2026 AND mal_score >= 7.5
ORDER BY (cqi_rank - mal_score) ASC
LIMIT 15;`,
    },
    {
      id: 'top_adapted_pairs',
      labelRu: 'Лучшие экранизации',
      labelEn: 'Top Adapted Pairs',
      sql: `SELECT r.en AS source_title, r.reading_category AS fmt, ROUND(r.cqi_rank, 2) AS source_cqi,
       ROUND(a.cqi_rank, 2) AS anime_cqi, ROUND(a.cqi_rank - r.cqi_rank, 2) AS adapt_delta, a.studio
FROM reading r
JOIN anime a ON r.anime_mal_id = a.mal_id
WHERE r.anime_mal_id IS NOT NULL
ORDER BY (a.cqi_rank - r.cqi_rank) DESC
LIMIT 15;`,
    },
    {
      id: 'format_summary',
      labelRu: 'Сводка по форматам',
      labelEn: 'Format Breakdown',
      sql: `SELECT format_type, COUNT(*) AS n, ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(mal_score), 3) AS avg_mal, ROUND(AVG(retention_rate), 1) AS avg_ret
FROM anime
GROUP BY format_type
ORDER BY n DESC;`,
    },
    {
      id: 'sequel_vs_root_ip',
      labelRu: 'Сиквел vs S1 (IP)',
      labelEn: 'Sequel vs Own S1',
      sql: `SELECT r.title_en AS root_title, COUNT(*) AS sequels,
       ROUND(AVG(s.mal_score - r.mal_score), 3) AS avg_d_mal,
       ROUND(AVG(s.cqi_rank - r.cqi_rank), 3) AS avg_d_cqi
FROM anime s
JOIN anime r ON s.franchise_id = CAST(r.mal_id AS VARCHAR)
WHERE s.is_sequel = true AND s.mal_id != r.mal_id AND r.members >= 50000
GROUP BY r.title_en
HAVING COUNT(*) >= 2
ORDER BY avg_d_cqi ASC
LIMIT 15;`,
    },
    {
      id: 'sakuga_west_lift',
      labelRu: 'Сакуга и перевес Запада',
      labelEn: 'Sakuga West Lift',
      sql: `SELECT title_en, year, ROUND(absa_animation, 2) AS anim, ROUND(absa_plot, 2) AS plot,
       ROUND(z_east - z_west, 2) AS ew_gap, ROUND(cqi_rank - mal_score, 2) AS cqi_minus_mal
FROM anime
WHERE members >= 50000 AND absa_animation >= 8.5 AND z_east IS NOT NULL AND z_west IS NOT NULL
ORDER BY (z_east - z_west) ASC
LIMIT 15;`,
    },
    {
      id: 'missing_platform_ci',
      labelRu: 'ДИ и смещение по obs (2..5)',
      labelEn: 'Missing-Platform CI (obs 2..5)',
      sql: `SELECT (LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1) AS obs_count,
       COUNT(*) AS n, ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(delta_vs_mal), 3) AS avg_delta,
       ROUND(AVG(ci_95_high - ci_95_low), 4) AS avg_ci95_width
FROM anime
WHERE observed_platforms IS NOT NULL AND observed_platforms != ''
GROUP BY 1
ORDER BY 1 ASC;`,
    },
    {
      id: 'divisive_2020_2026',
      labelRu: 'Самые спорные 2020–2026',
      labelEn: 'Most Divisive 2020–2026',
      sql: `SELECT title_en, year, members, ROUND(z_east - z_west, 2) AS ew_gap,
       ROUND(absa_disagreement, 2) AS absa_mae, ROUND(delta_vs_mal, 2) AS delta
FROM anime
WHERE year >= 2020 AND members >= 25000 AND z_east IS NOT NULL AND z_west IS NOT NULL AND absa_disagreement IS NOT NULL
ORDER BY (ABS(z_east - z_west) * (1 + absa_disagreement)) DESC
LIMIT 15;`,
    },
    {
      id: 'pre2000_classic_gaps',
      labelRu: 'Классика <2000 без восточных платформ',
      labelEn: 'Pre-2000 Classics w/ Gaps',
      sql: `SELECT title_en, year, ROUND(cqi_rank, 3) AS cqi, ROUND(mal_score, 2) AS mal,
       observed_platforms
FROM anime
WHERE year < 2000 AND (LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1) < 5
ORDER BY cqi_rank DESC
LIMIT 20;`,
    },
    {
      id: 'studio_adaptation_pairs',
      labelRu: 'Лифт экранизаций по студиям',
      labelEn: 'Adaptation Lift by Studio',
      sql: `SELECT a.studio, COUNT(*) AS n_pairs,
       ROUND(AVG(r.cqi_rank), 3) AS avg_src_cqi,
       ROUND(AVG(a.cqi_rank), 3) AS avg_anime_cqi,
       ROUND(AVG(a.cqi_rank - r.cqi_rank), 3) AS avg_delta
FROM reading r
JOIN anime a ON CAST(r.anime_mal_id AS VARCHAR) = CAST(a.mal_id AS VARCHAR)
WHERE r.anime_mal_id IS NOT NULL AND a.studio != 'Unknown'
GROUP BY a.studio
HAVING COUNT(*) >= 4
ORDER BY avg_delta DESC
LIMIT 20;`,
    },
    {
      id: 'ew_flip_by_decade',
      labelRu: 'Переворот Восток−Запад по эпохам',
      labelEn: 'East−West Flip by Decade',
      sql: `SELECT (FLOOR(year / 10) * 10)::INT || 's' AS decade,
       COUNT(*) AS n,
       ROUND(AVG(z_east - z_west), 3) AS mean_ew,
       ROUND(AVG(CASE WHEN is_sequel = false THEN z_east - z_west END), 3) AS standalone_ew,
       ROUND(100.0 * AVG(CASE WHEN z_east > z_west THEN 1.0 ELSE 0.0 END), 1) AS east_higher_pct
FROM anime
WHERE year >= 1960 AND z_east IS NOT NULL AND z_west IS NOT NULL
GROUP BY 1
ORDER BY 1 ASC;`,
    },
    {
      id: 'genre_adaptation_delta',
      labelRu: 'Δ экранизаций по жанрам',
      labelEn: 'Adaptation Delta by Genre',
      sql: `SELECT a.primary_genre AS genre,
       COUNT(*) AS n_pairs,
       ROUND(AVG(r.cqi_rank), 3) AS avg_src_cqi,
       ROUND(AVG(a.cqi_rank), 3) AS avg_anime_cqi,
       ROUND(AVG(a.cqi_rank - r.cqi_rank), 3) AS mean_delta
FROM reading r
JOIN anime a ON CAST(r.anime_mal_id AS VARCHAR) = CAST(a.mal_id AS VARCHAR)
WHERE r.anime_mal_id IS NOT NULL AND a.primary_genre IS NOT NULL AND a.primary_genre != ''
GROUP BY 1
HAVING COUNT(*) >= 6
ORDER BY mean_delta DESC;`,
    },
    {
      id: 'ew_absa_era_compare',
      labelRu: 'ABSA 1990s vs 2020s (E−W)',
      labelEn: 'ABSA 1990s vs 2020s (E−W)',
      sql: `SELECT CASE WHEN year < 2000 THEN 'pre-2000' WHEN year >= 2020 THEN '2020s' ELSE '2000s-2010s' END AS era,
       COUNT(*) AS n,
       ROUND(AVG(z_east - z_west), 3) AS mean_ew,
       ROUND(AVG(absa_animation), 2) AS avg_anim,
       ROUND(AVG(absa_plot), 2) AS avg_plot,
       ROUND(AVG(absa_characters), 2) AS avg_chars
FROM anime
WHERE z_east IS NOT NULL AND z_west IS NOT NULL AND absa_animation IS NOT NULL
GROUP BY 1
ORDER BY 1 ASC;`,
    },
    {
      id: 'reading_status_bias',
      labelRu: 'Reading: статус vs CQI',
      labelEn: 'Reading: Status vs CQI',
      sql: `SELECT status,
       reading_category AS medium,
       COUNT(*) AS n,
       ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(east_z - west_z), 3) AS mean_ew
FROM reading
WHERE status IN ('FINISHED', 'RELEASING', 'CANCELLED')
GROUP BY 1, 2
HAVING COUNT(*) >= 5
ORDER BY medium ASC, status ASC;`,
    },
    {
      id: 'mnar_bounds',
      labelRu: 'MNAR: пропуски Востока',
      labelEn: 'MNAR: Missing East Bounds',
      sql: `SELECT (LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1) AS obs_count,
       COUNT(*) AS n,
       ROUND(AVG(cqi_rank), 3) AS mean_cqi,
       ROUND(AVG(cqi_rank) + 0.65 * (5 - AVG(LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1)) / 3.0 * -0.35, 3) AS mnar_minus_half_sd,
       ROUND(AVG(cqi_rank) + 0.65 * (5 - AVG(LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1)) / 3.0 * 0.35, 3) AS mnar_plus_half_sd
FROM anime
WHERE observed_platforms IS NOT NULL AND observed_platforms != ''
GROUP BY 1
ORDER BY 1 ASC;`,
    },
    {
      id: 'rev_adj_2020s_drag',
      labelRu: 'rev_adj просадки 2020-х',
      labelEn: 'rev_adj 2020s Drag vs East',
      sql: `SELECT title_en, year, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 3) AS cqi_on,
       ROUND(cqi_rank - rev_adj, 3) AS cqi_off, ROUND(rev_adj, 3) AS rev_adj,
       ROUND(z_east, 2) AS z_east
FROM anime
WHERE year >= 2020 AND rev_adj < -0.05 AND z_east IS NOT NULL
ORDER BY rev_adj ASC
LIMIT 15;`,
    },
  ];

  let status = $state('idle'); // 'idle' | 'loading' | 'ready' | 'error'
  let running = $state(false);
  let errorMsg = $state('');
  let queryText = $state(PRESETS[0].sql);
  let columns = $state([]);
  let resultRows = $state([]);
  let rowCount = $state(0);
  let elapsedMs = $state(0);
  let copied = $state(false);
  let copiedMd = $state(false);
  let copiedLink = $state(false);
  let copiedCite = $state(false);
  let engineNote = $state('');

  const DOI_CITATION = 'pechkurofff (2026). AnimeTop — Honest CQI Cross-Platform Audit Dataset (CC-BY-4.0). Zenodo. https://doi.org/10.5281/zenodo.25789759';

  async function copyCitation() {
    try {
      await navigator.clipboard.writeText(DOI_CITATION);
      copiedCite = true;
      setTimeout(() => { copiedCite = false; }, 1800);
    } catch {
      copiedCite = false;
    }
  }

  function encodeSqlHash(sql) {
    try {
      const bytes = new TextEncoder().encode(sql);
      let bin = '';
      for (const b of bytes) bin += String.fromCharCode(b);
      return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    } catch {
      return '';
    }
  }

  function decodeSqlHash(hashStr) {
    const m = String(hashStr || '').match(/(?:^|[#&])sql=([A-Za-z0-9\-_]+)/);
    if (!m) return null;
    try {
      const b64 = m[1].replace(/-/g, '+').replace(/_/g, '/');
      const pad = b64.length % 4 ? '='.repeat(4 - (b64.length % 4)) : '';
      const bin = atob(b64 + pad);
      const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
      return new TextDecoder().decode(bytes);
    } catch {
      return null;
    }
  }

  $effect(() => {
    if (typeof window === 'undefined') return;
    const restored = decodeSqlHash(window.location.hash);
    if (restored && restored.trim()) {
      queryText = restored;
    }
  });

  /** @type {any} */
  let dbInstance = null;
  /** @type {any} */
  let connInstance = null;

  async function initDuckDb() {
    if (status === 'ready' && connInstance) return true;
    status = 'loading';
    errorMsg = '';
    try {
      const cdnUrl = 'https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/+esm';
      const duckdb = await import(/* @vite-ignore */ cdnUrl);
      const bundles = duckdb.getJsDelivrBundles();
      const bundle = await duckdb.selectBundle(bundles);
      const workerScript = `importScripts("${bundle.mainWorker}");`;
      const workerUrl = URL.createObjectURL(new Blob([workerScript], { type: 'text/javascript' }));
      const worker = new Worker(workerUrl);
      const logger = new duckdb.ConsoleLogger(duckdb.LogLevel.WARNING);
      const db = new duckdb.AsyncDuckDB(logger, worker);
      await db.instantiate(bundle.mainModule, bundle.pthreadWorker);
      URL.revokeObjectURL(workerUrl);
      const conn = await db.connect();

      const catUrl = new URL(`${cleanBase}/api/v1/catalog.parquet`, window.location.origin).href;
      const readUrl = new URL(`${cleanBase}/api/v1/reading.parquet`, window.location.origin).href;
      const [catRes, readRes] = await Promise.all([fetch(catUrl), fetch(readUrl)]);
      if (!catRes.ok || !readRes.ok) {
        throw new Error(`Parquet HTTP ${catRes.status}/${readRes.status}`);
      }
      const [catBuf, readBuf] = await Promise.all([catRes.arrayBuffer(), readRes.arrayBuffer()]);
      await db.registerFileBuffer('catalog.parquet', new Uint8Array(catBuf));
      await db.registerFileBuffer('reading.parquet', new Uint8Array(readBuf));
      await conn.query("CREATE OR REPLACE VIEW anime AS SELECT * FROM read_parquet('catalog.parquet')");
      await conn.query("CREATE OR REPLACE VIEW reading AS SELECT * FROM read_parquet('reading.parquet')");

      dbInstance = db;
      connInstance = conn;
      status = 'ready';
      engineNote = isEn
        ? 'Loaded: anime (3,838 × 56) & reading (1,024 × 47)'
        : 'Загружено: anime (3 838 × 56) и reading (1 024 × 47)';
      await runQuery();
      return true;
    } catch (err) {
      status = 'error';
      const detail = err instanceof Error ? err.message : String(err);
      errorMsg = isEn
        ? `Could not load DuckDB-WASM (check internet/CDN access). You can still download catalog.parquet and reading.parquet directly below. (${detail})`
        : `Не удалось загрузить DuckDB-WASM (проверьте доступ к CDN/сети). Вы по-прежнему можете скачать catalog.parquet и reading.parquet ниже. (${detail})`;
      return false;
    }
  }

  /** @param {any} val */
  function formatCell(val) {
    if (val === null || val === undefined) return '—';
    if (typeof val === 'bigint') return val.toString();
    if (typeof val === 'number') return Number.isInteger(val) ? String(val) : String(Math.round(val * 1000) / 1000);
    return String(val);
  }

  async function runQuery() {
    if (!connInstance) {
      const ok = await initDuckDb();
      if (!ok) return;
      return;
    }
    running = true;
    errorMsg = '';
    const t0 = performance.now();
    try {
      const table = await connInstance.query(queryText);
      const cols = table.schema.fields.map((/** @type {any} */ f) => f.name);
      const arr = table.toArray();
      const total = arr.length;
      const capped = arr.slice(0, 100).map((/** @type {any} */ row) => cols.map((/** @type {string} */ c) => formatCell(row[c])));
      columns = cols;
      resultRows = capped;
      rowCount = total;
      elapsedMs = Math.round(performance.now() - t0);
    } catch (err) {
      errorMsg = err instanceof Error ? err.message : String(err);
      columns = [];
      resultRows = [];
      rowCount = 0;
    } finally {
      running = false;
    }
  }

  /** @param {string} sql */
  async function selectPreset(sql) {
    queryText = sql;
    if (status === 'ready') {
      await runQuery();
    }
  }

  function csvEscape(s) {
    const str = String(s ?? '');
    return /[",\n\r]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
  }

  async function copyCsv() {
    if (!columns.length) return;
    const lines = [columns.map(csvEscape).join(','), ...resultRows.map((r) => r.map(csvEscape).join(','))];
    try {
      await navigator.clipboard.writeText(lines.join('\n'));
      copied = true;
      setTimeout(() => { copied = false; }, 1600);
    } catch {
      copied = false;
    }
  }

  function mdEscape(s) {
    return String(s ?? '').replace(/\|/g, '\\|').replace(/[\r\n]+/g, ' ');
  }

  async function copyMarkdown() {
    if (!columns.length) return;
    const head = `| ${columns.map(mdEscape).join(' | ')} |`;
    const sep = `| ${columns.map(() => '---').join(' | ')} |`;
    const body = resultRows.map((r) => `| ${r.map(mdEscape).join(' | ')} |`);
    try {
      await navigator.clipboard.writeText([head, sep, ...body].join('\n'));
      copiedMd = true;
      setTimeout(() => { copiedMd = false; }, 1600);
    } catch {
      copiedMd = false;
    }
  }

  async function shareQueryLink() {
    const encoded = encodeSqlHash(queryText);
    if (!encoded || typeof window === 'undefined') return;
    const url = `${window.location.origin}${window.location.pathname}#sql=${encoded}`;
    try {
      history.replaceState(null, '', `#sql=${encoded}`);
      await navigator.clipboard.writeText(url);
      copiedLink = true;
      setTimeout(() => { copiedLink = false; }, 1800);
    } catch {
      copiedLink = false;
    }
  }

  $effect(() => {
    return () => {
      if (connInstance?.close) connInstance.close().catch(() => {});
      if (dbInstance?.terminate) dbInstance.terminate().catch(() => {});
    };
  });
</script>

<section id="duckdb-sandbox" class="rounded-2xl border border-cyan-500/35 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4">
  <div class="flex flex-wrap items-start justify-between gap-3">
    <div class="space-y-1">
      <span class="inline-flex items-center rounded-full border border-cyan-500/35 bg-cyan-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300">
        {isEn ? 'Browser-Only • Zero Initial Load' : 'Прямо в браузере • Ноль нагрузки при открытии'}
      </span>
      <h2 class="text-lg sm:text-xl font-black text-white">
        {isEn ? 'DuckDB-WASM SQL Sandbox (Parquet)' : 'SQL-песочница DuckDB-WASM (Parquet)'}
      </h2>
      <p class="text-xs text-slate-300 max-w-3xl">
        {isEn
          ? 'Run real SQL queries on catalog.parquet (anime view) and reading.parquet (reading view) locally via WebAssembly. The engine loads from CDN only when you click the button.'
          : 'Запускайте реальные SQL-запросы к catalog.parquet (таблица anime) и reading.parquet (таблица reading) локально через WebAssembly. Движок подгружается с CDN только по нажатию кнопки.'}
      </p>
    </div>
    {#if status !== 'ready'}
      <button
        type="button"
        disabled={status === 'loading'}
        onclick={initDuckDb}
        class="rounded-xl border border-cyan-400/60 bg-cyan-500/20 hover:bg-cyan-500/30 disabled:opacity-60 px-4 py-2 text-xs font-bold text-cyan-100 cursor-pointer transition shrink-0"
      >
        {#if status === 'loading'}
          {isEn ? 'Loading SQL engine…' : 'Загрузка SQL-движка…'}
        {:else}
          {isEn ? 'Load SQL Engine (CDN)' : 'Загрузить SQL-движок (CDN)'}
        {/if}
      </button>
    {:else}
      <span class="rounded-xl border border-emerald-500/40 bg-emerald-950/50 px-3 py-1.5 text-[11px] font-mono text-emerald-300">
        {engineNote}
      </span>
    {/if}
  </div>

  <div class="flex flex-wrap gap-1.5">
    {#each PRESETS as p (p.id)}
      <button
        type="button"
        onclick={() => selectPreset(p.sql)}
        class="rounded-lg border px-2.5 py-1.5 text-[11px] font-semibold cursor-pointer transition {queryText === p.sql ? 'border-cyan-400 bg-cyan-950/60 text-cyan-100' : 'border-slate-700 bg-slate-950/70 text-slate-300 hover:border-slate-500'}"
      >
        {isEn ? p.labelEn : p.labelRu}
      </button>
    {/each}
  </div>

  <div class="space-y-2">
    <label for="duckdb-sql-input" class="sr-only">{isEn ? 'SQL Query' : 'SQL-запрос'}</label>
    <textarea
      id="duckdb-sql-input"
      bind:value={queryText}
      rows="5"
      spellcheck="false"
      class="w-full rounded-xl border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-cyan-100 focus:border-cyan-400 focus:outline-none"
    ></textarea>
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          disabled={status === 'loading' || running}
          onclick={runQuery}
          class="rounded-xl border border-emerald-500/60 bg-emerald-600/20 hover:bg-emerald-600/30 disabled:opacity-60 px-4 py-1.5 text-xs font-bold text-emerald-200 cursor-pointer transition"
        >
          {running ? (isEn ? 'Running…' : 'Выполняется…') : (status === 'ready' ? (isEn ? 'Run SQL' : 'Выполнить SQL') : (isEn ? 'Load & Run' : 'Загрузить и выполнить'))}
        </button>
        <button
          type="button"
          onclick={shareQueryLink}
          class="rounded-xl border border-cyan-700/60 bg-cyan-950/40 hover:bg-cyan-900/50 px-3 py-1.5 text-xs font-semibold text-cyan-200 cursor-pointer transition"
        >
          {copiedLink ? (isEn ? 'Link copied!' : 'Ссылка скопирована!') : (isEn ? 'Share SQL' : 'Ссылка на SQL')}
        </button>
        <button
          type="button"
          onclick={copyCitation}
          class="rounded-xl border border-amber-700/60 bg-amber-950/35 hover:bg-amber-900/45 px-3 py-1.5 text-xs font-semibold text-amber-200 cursor-pointer transition"
        >
          {copiedCite ? (isEn ? 'DOI copied!' : 'DOI скопирован!') : (isEn ? 'Cite (DOI)' : 'Цитировать (DOI)')}
        </button>
        {#if columns.length > 0}
          <button
            type="button"
            onclick={copyCsv}
            class="rounded-xl border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 cursor-pointer transition"
          >
            {copied ? (isEn ? 'CSV copied!' : 'CSV скопирован!') : (isEn ? 'Copy CSV' : 'Копировать CSV')}
          </button>
          <button
            type="button"
            onclick={copyMarkdown}
            class="rounded-xl border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 cursor-pointer transition"
          >
            {copiedMd ? (isEn ? 'Markdown copied!' : 'Markdown скопирован!') : (isEn ? 'Copy Markdown' : 'Копировать Markdown')}
          </button>
        {/if}
      </div>
      {#if rowCount > 0}
        <span class="text-[11px] font-mono text-slate-400">
          {isEn ? `${rowCount} rows (showing ${resultRows.length}) • ${elapsedMs} ms` : `${rowCount} строк (показано ${resultRows.length}) • ${elapsedMs} мс`}
        </span>
      {/if}
    </div>
  </div>

  {#if errorMsg}
    <div role="alert" class="rounded-xl border border-rose-500/40 bg-rose-950/35 px-3.5 py-2.5 text-xs text-rose-200">
      {errorMsg}
    </div>
  {/if}

  {#if columns.length > 0}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div tabindex="0" role="region" aria-labelledby="duckdb-results-caption" class="duckdb-table-wrap rounded-xl border border-slate-800 bg-slate-950/80">
      <table class="w-full text-xs text-left font-mono">
        <caption id="duckdb-results-caption" class="sr-only">
          {isEn ? 'SQL query results' : 'Результаты SQL-запроса'}
        </caption>
        <thead>
          <tr>
            {#each columns as col (col)}
              <th scope="col" class="px-3 py-2 text-[10px] uppercase tracking-wider text-slate-300 border-b border-slate-800 whitespace-nowrap">
                {col}
              </th>
            {/each}
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/70">
          {#each resultRows as row, ri (ri)}
            <tr class="hover:bg-slate-800/40">
              {#each row as cell, ci (ci)}
                {#if ci === 0}
                  <th scope="row" class="px-3 py-1.5 font-semibold text-white whitespace-nowrap">{cell}</th>
                {:else}
                  <td class="px-3 py-1.5 text-slate-200 whitespace-nowrap">{cell}</td>
                {/if}
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
</section>

<style>
  .duckdb-table-wrap {
    overflow: auto;
    max-inline-size: 100%;
    max-block-size: min(420px, 70vh);
    container-type: inline-size;
  }
  .duckdb-table-wrap table {
    border-collapse: separate;
    border-spacing: 0;
  }
  .duckdb-table-wrap thead {
    position: sticky;
    inset-block-start: 0;
    z-index: 2;
    background: rgb(15 23 42);
  }
  .duckdb-table-wrap tbody th {
    position: sticky;
    inset-inline-start: 0;
    z-index: 1;
    background: rgb(2 6 23);
  }
</style>
