/** Deterministic tests for v1.31.0: synced weekly CI, OG cache fix, /methodology/, Ext v2.9.0 Reading hover, and docs. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.31.0 syncs refresh-data.yml with all v1.27-v1.30 scripts', () => {
  const wf = fs.readFileSync(path.join(ROOT, '.github/workflows/refresh-data.yml'), 'utf-8');
  for (const sc of [
    'backfill_reading_ru_mangadex.py',
    'run_reading_absa_gap_audit.py',
    'run_reading_absa_affine_audit.py',
    'build_mal_sort_bias_report.py',
    'build_v127_science_reports.py',
    'generate_svg_badges.py',
  ]) {
    assert.ok(wf.includes(sc), `Missing ${sc} in refresh-data.yml`);
  }
});

test('v1.31.0 keeps OG card cache keys independent of patch version bumps', () => {
  const og = fs.readFileSync(path.join(ROOT, 'scripts/generate_og_cards.py'), 'utf-8');
  assert.doesNotMatch(og, /"v":\s*pkg_ver/);
  assert.match(og, /"tpl":\s*2/);
});

test('v1.31.0 ships /methodology/ RU+EN, Reading hover tooltip v2.9.0, and fresh README/developers docs', () => {
  for (const rel of ['src/pages/methodology.astro', 'src/pages/en/methodology.astro']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /MethodologyPage/);
  }
  const mp = fs.readFileSync(path.join(ROOT, 'src/components/MethodologyPage.astro'), 'utf-8');
  assert.match(mp, /malSortBias/);
  assert.match(mp, /reactionWeights/);
  assert.match(mp, /bombing/);
  const astroCfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8');
  assert.match(astroCfg, /\/methodology\//);
  assert.match(astroCfg, /\/en\/methodology\//);

  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    assert.match(fs.readFileSync(path.join(ROOT, rel), 'utf-8'), /buildReadingTooltipHtml/);
  }
  assert.match(fs.readFileSync(path.join(ROOT, 'README.md'), 'utf-8'), /v1\.31/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src/pages/developers.astro'), 'utf-8'), /mal[-_]sort[-_]bias/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src/pages/en/developers.astro'), 'utf-8'), /reading[-_]absa[-_]calibration/);

  const zips = fs.readdirSync(ROOT).filter((n) => n.endsWith('.zip')).sort();
  if (zips.length > 0) {
    assert.deepEqual(zips, ['animetop-extension-firefox-v2.9.0.zip', 'animetop-extension-v2.9.0.zip']);
  }
});
