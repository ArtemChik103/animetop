/** Deterministic tests for v1.34.0: Reading newest reactions + rev_adj ablation, CSV/Parquet, universe_capped, unified RU/EN detail/hub templates, Ext v2.10.0, and E2E coverage. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.34.0 unifies DevelopersPage, InsightsPage, ReadingDetailPage, and AnimeDetailPage', () => {
  for (const [page, comp] of [
    ['src/pages/developers.astro', 'DevelopersPage'],
    ['src/pages/ru/developers.astro', 'DevelopersPage'],
    ['src/pages/insights.astro', 'InsightsPage'],
    ['src/pages/ru/insights.astro', 'InsightsPage'],
    ['src/pages/reading/[id].astro', 'ReadingDetailPage'],
    ['src/pages/ru/reading/[id].astro', 'ReadingDetailPage'],
    ['src/pages/anime/[id].astro', 'AnimeDetailPage'],
    ['src/pages/ru/anime/[id].astro', 'AnimeDetailPage'],
  ]) {
    assert.match(fs.readFileSync(path.join(ROOT, page), 'utf-8'), new RegExp(comp), `${page} should wrap ${comp}`);
  }
  const mp = fs.readFileSync(path.join(ROOT, 'src/components/MethodologyPage.astro'), 'utf-8');
  assert.match(mp, /readingBias/);
  assert.match(mp, /largest_bias_corrections/);
});

test('v1.34.0 exports Reading CSV/Parquet, rev_adj ablation, universe_capped flag, and wires Ext v2.10.0', () => {
  assert.ok(fs.existsSync(path.join(ROOT, 'public/data/reading.csv')));
  assert.ok(fs.existsSync(path.join(ROOT, 'public/data/reading.parquet')));
  const abl = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_rev_ablation_report.json'), 'utf-8'));
  assert.ok(['PROMOTE_TO_READING_CQI', 'KEEP_DIAGNOSTIC_ONLY'].includes(abl.decision));
  const dhm = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/data_health_matrix.json'), 'utf-8'));
  assert.equal(typeof dhm.modern_under_3x_count, 'number');
  assert.equal(typeof dhm.universe_capped_count, 'number');

  const gap = fs.readFileSync(path.join(ROOT, 'scripts/run_reading_absa_gap_audit.py'), 'utf-8');
  assert.match(gap, /reading_mal_reviews_newest/);

  const lookup = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_lookup.json'), 'utf-8'));
  assert.ok(lookup.items.some((r) => typeof r.am === 'number'), 'reading_lookup items should include am');
  assert.ok(lookup.items.some((r) => typeof r.mae === 'number'), 'reading_lookup items should include mae');

  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /ABSA \$\{mLbl\}/);
    assert.match(txt, /sort=newest/);
  }

  const pyproj = fs.readFileSync(path.join(ROOT, 'pyproject.toml'), 'utf-8');
  assert.doesNotMatch(pyproj, /asyncio_default_fixture_loop_scope/);
  const e2e = fs.readFileSync(path.join(ROOT, 'tests/test_browser_e2e.py'), 'utf-8');
  for (const rt of ['ru/movers/', 'ru/winter-2027/', 'ru/reading/', 'ru/reading/30002/', 'ru/dna/']) {
    assert.ok(e2e.includes(rt), `Missing E2E route ${rt}`);
  }
});
