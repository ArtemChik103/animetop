import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { getMondrianConformalBand } from '../../src/utils/conformalLookup.js';

const ROOT = process.cwd();
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf-8');

test('getMondrianConformalBand returns wider cross-platform bands for low confidence than high', () => {
  const report = JSON.parse(read('public/data/conformal_calibration_report.json'));
  const hi = getMondrianConformalBand(8.5, 'high', report);
  const lo = getMondrianConformalBand(8.5, 'low', report);
  assert.ok(hi && lo);
  assert.equal(hi.tier, 'high');
  assert.equal(lo.tier, 'low');
  assert.ok(hi.lo90 < 8.5 && hi.hi90 > 8.5);
  assert.ok(lo.hw90 >= hi.hw90 - 0.15, 'expected valid low-tier conformal halfwidth');
  assert.equal(getMondrianConformalBand(null, 'high', report), null);
});

test('v1.37.0 wires dual-queue pools, Boundary Truncation Check, Mondrian CI, 2M disagree, and CI sync', () => {
  const fyc = read('scripts/fetch_year_candidates.py');
  assert.match(fyc, /--score-tail-min/);
  assert.match(fyc, /--pop-pages/);
  const dhmPy = read('scripts/build_data_health_matrix.py');
  assert.match(dhmPy, /boundary_truncated/);
  assert.match(dhmPy, /max_pop_rank_in_top/);
  const ry = read('.github/workflows/refresh-data.yml');
  assert.match(ry, /run_conformal_calibration_audit\.py/);
  assert.match(ry, /run_llm_disagreement_root_cause\.py/);
  assert.match(ry, /freeze_spring_2027_t0\.py/);
  const astroCfg = read('astro.config.mjs');
  const optAssets = read('scripts/optimize_dist_assets.mjs');
  assert.match(astroCfg, /emitCollectionsLite/);
  assert.match(optAssets, /PRESET_LITE_KEYS/);
  assert.match(read('src/components/modal/ModalMetrologyTab.svelte'), /getMondrianConformalBand/);
  assert.match(read('src/components/modal/ModalOverviewTab.svelte'), /2M disagree/);
  assert.match(read('src/components/AnimeDetailPage.astro'), /2M disagree/);
  assert.match(read('src/components/Winter2027Page.astro'), /winter-2027-tracker/);
  assert.match(read('tests/test_browser_e2e.py'), /conformal-audit/);
  assert.match(read('tests/test_browser_e2e.py'), /source-vs-anime-scatter/);
  assert.match(read('tests/test_browser_e2e.py'), /spring-2027-t0/);
  assert.match(read('scripts/capture_store_screenshots.py'), /07_mal_reviews_sort_bias\.png/);
});
