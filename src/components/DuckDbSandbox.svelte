<script>
  import { DUCKDB_PRESETS as PRESETS } from '../utils/duckDbPresets.js';

  let { lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  const cleanBase = $derived((basePrefix || '').replace(/\/+$/, ''));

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
