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
  assert.match(og, /"tpl":\s*[2-9]/);
});

test('v1.31.0 ships /methodology/ RU+EN, Reading hover tooltip v2.9.0, and fresh README/developers docs', () => {
  for (const rel of ['src/pages/methodology.astro', 'src/pages/ru/methodology.astro']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /MethodologyPage/);
  }
  const mp = fs.readFileSync(path.join(ROOT, 'src/components/MethodologyPage.astro'), 'utf-8');
  assert.match(mp, /malSortBias/);
  assert.match(mp, /reactionWeights/);
  assert.match(mp, /bombing/);
  const sitemapSrc = fs.readFileSync(path.join(ROOT, 'src/pages/sitemap.xml.ts'), 'utf-8');
  assert.match(sitemapSrc, /\/methodology\//);
  assert.match(sitemapSrc, /\/ru\/methodology\//);

  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    assert.match(fs.readFileSync(path.join(ROOT, rel), 'utf-8'), /buildReadingTooltip(?:Html|Into)/);
  }
  assert.match(fs.readFileSync(path.join(ROOT, 'README.md'), 'utf-8') + '\n' + fs.readFileSync(path.join(ROOT, 'docs/ARCHIVE_RELEASES.md'), 'utf-8'), /v1\.31/);
  const dp = fs.readFileSync(path.join(ROOT, 'src/components/DevelopersPage.astro'), 'utf-8');
  assert.match(dp, /mal[-_]sort[-_]bias/);
  assert.match(dp, /reading[-_]absa[-_]calibration/);

  const zips = fs.readdirSync(ROOT).filter((n) => n.endsWith('.zip')).sort();
  if (zips.length > 0) {
    const ver = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension', 'manifest.json'), 'utf-8')).version;
    assert.deepEqual(zips, [`animetop-extension-firefox-v${ver}.zip`, `animetop-extension-v${ver}.zip`]);
  }
});
