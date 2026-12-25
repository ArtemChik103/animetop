/** Deterministic tests for v1.23.0 features, slim payloads, and extension v2.2.0 parity. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.23.0 components, scripts, and slim anime_to_reading dataset exist', () => {
  const required = [
    'scripts/build_adaptation_paradox_report.py',
    'src/components/AdaptationParadoxPanel.svelte',
    'src/components/ApiExplorer.svelte',
    'src/components/VersusSharedPanel.svelte',
    'public/data/anime_to_reading.json',
    'public/data/adaptation_paradox_report.json',
  ];
  for (const rel of required) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
  const slimBytes = fs.statSync(path.join(ROOT, 'public/data/anime_to_reading.json')).size;
  assert.ok(slimBytes > 5000 && slimBytes < 80_000, `Expected slim anime_to_reading.json (<80KB), got ${slimBytes}`);
  const lb = fs.readFileSync(path.join(ROOT, 'src/components/LeaderboardTable.svelte'), 'utf-8');
  assert.match(lb, /anime_to_reading\.json/);
  assert.doesNotMatch(lb, /fetch\([^)]*reading_lookup\.json/);
});

test('extension v2.2.0 and userscript share Era Percentile (e.cqi + y) and Compare with Source', () => {
  const astroCfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8');
  assert.match(astroCfg, /y:\s*it\.year\s*\|\|\s*null/);
  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /Number\(e\.cqi \|\| 0\)/, `${rel} must read e.cqi for decade percentile`);
    assert.match(txt, /Number\(entry\?\.cqi \|\| 0\)/, `${rel} must read entry.cqi for decade percentile`);
    assert.match(txt, /Compare with Source/, `${rel} must link Compare with Source`);
  }
});

test('Winter 2027 countdown, API Explorer, Adaptation Paradox, and EB CI SVG are wired', () => {
  const w27 = fs.readFileSync(path.join(ROOT, 'src/components/Winter2027Tracker.svelte'), 'utf-8');
  assert.match(w27, /2027-01-15/);
  const lab = fs.readFileSync(path.join(ROOT, 'src/components/LabInsightsPanels.svelte'), 'utf-8');
  assert.match(lab, /95%/);
  assert.match(lab, /<svg/);
  const devsRu = fs.readFileSync(path.join(ROOT, 'src/pages/developers.astro'), 'utf-8');
  const devsEn = fs.readFileSync(path.join(ROOT, 'src/pages/en/developers.astro'), 'utf-8');
  assert.match(devsRu, /ApiExplorer/);
  assert.match(devsEn, /ApiExplorer/);
  const readRu = fs.readFileSync(path.join(ROOT, 'src/pages/reading.astro'), 'utf-8');
  const readEn = fs.readFileSync(path.join(ROOT, 'src/pages/en/reading.astro'), 'utf-8');
  assert.match(readRu, /AdaptationParadoxPanel/);
  assert.match(readEn, /AdaptationParadoxPanel/);
  const va = fs.readFileSync(path.join(ROOT, 'src/components/VersusArena.svelte'), 'utf-8');
  assert.match(va, /VersusSharedPanel/);
});
