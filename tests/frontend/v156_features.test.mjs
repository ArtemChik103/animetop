import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.56.0: Length & Format panel, Reading-vs-Anime SVG, DuckDB share/Markdown, astro-island externalizer, charts 13-14', () => {
  const duck = fs.readFileSync('src/components/DuckDbSandbox.svelte', 'utf-8') + '\n' + fs.readFileSync('src/utils/duckDbPresets.js', 'utf-8');
  assert.match(duck, /encodeSqlHash/);
  assert.match(duck, /copyMarkdown/);
  assert.match(duck, /hype_drops_2026/);
  assert.match(duck, /top_adapted_pairs/);
  assert.match(duck, /format_summary/);

  const panels = fs.readFileSync('src/components/V155SciencePanels.svelte', 'utf-8');
  assert.match(panels, /length-format-effect/);
  assert.match(panels, /animeBgmPts/);
  assert.match(panels, /readBgmPts/);

  const astro = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  const optAssets = fs.readFileSync('scripts/optimize_dist_assets.mjs', 'utf-8');
  assert.match(astro, /length-format\.json/);
  assert.match(astro, /externalizeAstroIslandRuntime/);
  assert.match(optAssets, /astro-island-rt\.js/);

  const wf = fs.readFileSync('.github/workflows/refresh-data.yml', 'utf-8');
  assert.match(wf, /build_length_format_report\.py/);

  assert.ok(fs.existsSync('docs/release_v140/13_reading_vs_anime_trends.png'));
  assert.ok(fs.existsSync('docs/release_v140/14_length_and_format_effect.png'));
});
