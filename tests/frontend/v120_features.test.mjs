/** Deterministic tests for v1.20.0 utilities, routes, and extension v2.0.0. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.20.0 scripts, components, and EN embed route exist', () => {
  const required = [
    'src/pages/en/embed/[id].astro',
    'src/components/AppModals.svelte',
    'src/animetop/core/validation_stats.py',
    'scripts/fix_unknown_studios.py',
    'scripts/fetch_reading_reviews_anilist.py',
    'scripts/build_reading_absa_cache.py',
    'scripts/run_reading_absa_gap_audit.py',
    'scripts/backfill_reading_gaps.py',
    'scripts/run_affine_absa_cv.py',
  ];
  for (const rel of required) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
});

test('Reading Edition pages use per-title OG cards and ?action=plan hook', () => {
  const txt = fs.readFileSync(path.join(ROOT, 'src/components/ReadingDetailPage.astro'), 'utf-8');
  assert.match(txt, /\/og\/reading\/\$\{item\.id\}\.(jpg|webp)/);
  assert.match(txt, /get\('action'\)\s*===\s*'plan'/);
  const occurrences = txt.split("get('action') === 'plan'").length - 1;
  assert.equal(occurrences, 1, 'ReadingDetailPage.astro must handle ?action=plan exactly once');
});

test('extension v2.13.0 supports MangaDex, RanobeDB, NovelUpdates, DNA Sync, inline R-CQI chips, Reading Hover, Winter 2027, Copy MD Badge, EB w_rev, MAL reactions, Reading RX, ABSA MAE, Sort Bias pill, 2M disagree, conf90, and + Reading List', () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension', 'manifest.json'), 'utf-8'));
  const contentJs = fs.readFileSync(path.join(ROOT, 'extension', 'content.js'), 'utf-8');
  const swJs = fs.readFileSync(path.join(ROOT, 'extension', 'service-worker.js'), 'utf-8');
  assert.match(manifest.version, /^2\.(1[89]|[2-9]\d)\.\d+$/);
  assert.match(contentJs, /resolveReadingRow/);
  assert.match(contentJs, /rev_shrink_w/);
  assert.match(contentJs, /mal_reactions/);
  assert.ok(manifest.host_permissions.includes('https://mangadex.org/*'));
  assert.ok(manifest.host_permissions.includes('https://ranobedb.org/*'));
  assert.ok(manifest.host_permissions.includes('https://www.novelupdates.com/*'));
  assert.match(contentJs, /mangadex\.org/);
  assert.match(contentJs, /ranobedb\.org/);
  assert.match(contentJs, /novelupdates\.com/);
  assert.match(contentJs, /cachedReadingLookup\?\.mangadex/);
  assert.match(contentJs, /cachedReadingLookup\?\.by_slug/);
  assert.match(contentJs, /cachedReadingLookup\?\.by_anime/);
  assert.match(contentJs, /cachedWinterLookup/);
  assert.match(contentJs, /\/dna\/\?sync=/);
  assert.match(swJs, /SCHEMA_VERSION\s*=\s*1[5-9]/);
  assert.ok(fs.existsSync(path.join(ROOT, 'scripts', 'package_extension.py')));
});

test('Winter 2027 tracker displays Kendall tau, calibration curve, and done checkpoint status', () => {
  const txt = fs.readFileSync(path.join(ROOT, 'src', 'components', 'Winter2027Tracker.svelte'), 'utf-8');
  assert.match(txt, /kendall_tau/);
  assert.match(txt, /calibration_bins/);
  assert.match(txt, /cp\.status === 'done'/);
});
