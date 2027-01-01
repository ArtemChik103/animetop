import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { mergeModalDetailWithPreset, resolveCollectionUrls } from '../../src/utils/appStateHelpers.js';

const ROOT = path.resolve('.');

test('v1.57.0: appStateHelpers merges modal detail preserving collection rank and resolves URLs', () => {
  const base = { id: 820, rank: 2, kemeny_rank: 1, cqi: 9.1, cultural: { west_share: 0.35, east_share: 0.65 } };
  const detail = { id: 820, rank: 4, kemeny_rank: 3, mal_score: 9.02, preset_scores: { critics: { cqi: 9.25, west_share: 0.3 } } };
  const mergedDefault = mergeModalDetailWithPreset(base, detail, 'curator');
  assert.equal(mergedDefault.rank, 2);
  assert.equal(mergedDefault.kemeny_rank, 1);
  assert.equal(mergedDefault._detailHydrated, true);

  const mergedCritics = mergeModalDetailWithPreset(base, detail, 'critics');
  assert.equal(mergedCritics.cqi, 9.25);
  assert.equal(mergedCritics.cultural.west_share, 0.3);
  assert.equal(mergedCritics.cultural.east_share, 0.65);

  const urls = resolveCollectionUrls([{ id: 'all-time', url: '/data/collections/all-time.json' }], 'all-time', '/animetop');
  assert.equal(urls.liteUrl, '/animetop/data/collections_lite/all-time.json');
  assert.equal(urls.fullUrl, '/animetop/data/collections/all-time.json');
});

test('v1.57.0: insights panels, DuckDB DOI/recipes, Movers SHA badges, and API mirrors wired', () => {
  const panels = fs.readFileSync(path.join(ROOT, 'src/components/V155SciencePanels.svelte'), 'utf-8');
  assert.equal((panels.match(/id="within-franchise-sequel-decay"/g) || []).length, 1);
  assert.equal((panels.match(/id="absa-impact-decomposition"/g) || []).length, 1);

  const duckdb = fs.readFileSync(path.join(ROOT, 'src/components/DuckDbSandbox.svelte'), 'utf-8') + '\n' + fs.readFileSync(path.join(ROOT, 'src/utils/duckDbPresets.js'), 'utf-8');
  assert.match(duckdb, /sequel_vs_root_ip/);
  assert.match(duckdb, /sakuga_west_lift/);
  assert.match(duckdb, /10\.5281\/zenodo\.25789759/);

  const movers = fs.readFileSync(path.join(ROOT, 'src/components/MoversPage.astro'), 'utf-8');
  assert.match(movers, /t0 sha256:/);

  const astroCfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8') + '\n' + fs.readFileSync(path.join(ROOT, 'scripts/api_v1_manifest.mjs'), 'utf-8');
  for (const ep of ['franchise-sequel-decay.json', 'absa-impact.json', 'cron-health-digest.json']) {
    assert.ok(astroCfg.includes(ep), `Missing ${ep} in astro.config.mjs`);
  }
});

test('v1.57.0: extension v2.19.0 has zero innerHTML sinks and exposes SQL/Sequel/Polarization signals', () => {
  const mf = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension/manifest.json'), 'utf-8'));
  const content = fs.readFileSync(path.join(ROOT, 'extension/content.js'), 'utf-8');
  const us = fs.readFileSync(path.join(ROOT, 'extension/animetop-honest-cqi.user.js'), 'utf-8');
  const popup = fs.readFileSync(path.join(ROOT, 'extension/popup/popup.js'), 'utf-8');
  assert.match(mf.version, /^2\.(19|[2-9]\d)\.\d+$/);
  assert.equal(/\.(innerHTML|outerHTML|insertAdjacentHTML)\b|document\.write\(/.test(content), false);
  assert.equal(/\.(innerHTML|outerHTML|insertAdjacentHTML)\b|document\.write\(/.test(popup), false);
  assert.match(content, /East Cult/);
  assert.match(content, /Sequel S/);
  assert.match(content, /#sql=/);
  assert.match(us, /@version\s+2\.(19|[2-9]\d)\.\d+/);
});
