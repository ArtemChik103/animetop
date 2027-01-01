import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.55.0: DuckDB-WASM sandbox, V155SciencePanels, API v1 mirrors, charts 11-12, and CI hooks', () => {
  const duck = fs.readFileSync('src/components/DuckDbSandbox.svelte', 'utf-8');
  assert.match(duck, /duckdb-wasm/);
  assert.match(duck, /registerFileBuffer/);
  assert.match(duck, /catalog\.parquet/);
  assert.match(duck, /reading\.parquet/);
  assert.match(duck, /tabindex="0" role="region"/);
  assert.doesNotMatch(duck, /<script[^>]*>\s*await import/);

  const dev = fs.readFileSync('src/components/DevelopersPage.astro', 'utf-8');
  assert.match(dev, /DuckDbSandbox/);
  assert.match(dev, /\/api\/v1\/reading-vs-anime-inflation\.json/);
  assert.match(dev, /\/api\/v1\/studio-genre-specialization\.json/);
  assert.match(dev, /\/api\/v1\/most-divisive\.json/);

  const panels = fs.readFileSync('src/components/V155SciencePanels.svelte', 'utf-8');
  assert.match(panels, /reading-vs-anime-inflation/);
  assert.match(panels, /studio-genre-specialization/);
  assert.match(panels, /most-divisive/);

  const ins = fs.readFileSync('src/components/InsightsPage.astro', 'utf-8');
  assert.match(ins, /V155SciencePanels/);
  assert.match(ins, /reading_vs_anime_inflation_report\.json/);

  const astro = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  assert.match(astro, /reading-vs-anime-inflation\.json/);
  assert.match(astro, /studio-genre-specialization\.json/);
  assert.match(astro, /most-divisive\.json/);

  const wf = fs.readFileSync('.github/workflows/refresh-data.yml', 'utf-8');
  assert.match(wf, /build_reading_vs_anime_inflation\.py/);
  assert.match(wf, /build_studio_genre_specialization\.py/);
  assert.match(wf, /build_most_divisive_report\.py/);

  assert.ok(fs.existsSync('docs/release_v140/11_studio_genre_specialization.png'));
  assert.ok(fs.existsSync('docs/release_v140/12_most_divisive_1960_2026.png'));
});
