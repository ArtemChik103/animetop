/** Deterministic tests for v1.24.0 features: reading_lite, directors Paradox, unified DNA v2, Winter 2027 live, ext v2.3.0. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.24.0 scripts, refactored panels, and 1960s collection specs exist', () => {
  const required = [
    'scripts/fetch_winter_2027_live.py',
    'src/components/GlobalCatalogRadar.svelte',
    'src/components/AppStatusBanners.svelte',
  ];
  for (const rel of required) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
  const specs = fs.readFileSync(path.join(ROOT, 'scripts/collections_builder/specs.py'), 'utf-8');
  assert.match(specs, /range\(2026,\s*1959,\s*-1\)/);
  assert.match(specs, /1960–1999/);
  const specsData = fs.readFileSync(path.join(ROOT, 'scripts/collections_builder/specs_data.py'), 'utf-8');
  assert.match(specsData, /1963:/);
  assert.match(specsData, /1960:/);
});

test('computeReadingDna summarizes formats and mean adaptation delta', async () => {
  const { computeReadingDna } = await import('../../src/utils/profileBackup.js');
  const res = computeReadingDna(
    {
      31706: { id: 31706, category: 'manga', status: 'Completed' },
      1: { id: 1, category: 'manga', status: 'Reading' },
      2: { id: 2, category: 'light_novel', status: 'Plan to Read' },
    },
    {
      61469: { id: 31706, d: -0.5 },
      999: { id: 1, d: 0.3 },
    }
  );
  assert.equal(res.trackedCount, 3);
  assert.equal(res.activeCount, 2);
  assert.equal(res.topFormat, 'manga');
  assert.ok(Math.abs(res.avgAdaptDelta - (-0.1)) < 1e-6);
});

test('extension v2.3.0 and userscript include inline R-CQI chips and Copy MD Badge', () => {
  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /R-CQI/);
    assert.match(txt, /animetop-rcqi-chip/);
    assert.match(txt, /Copy MD Badge/);
  }
  const paradox = fs.readFileSync(path.join(ROOT, 'src/components/AdaptationParadoxPanel.svelte'), 'utf-8');
  assert.match(paradox, /best_directors/);
  const rc = fs.readFileSync(path.join(ROOT, 'src/components/ReadingCatalogView.svelte'), 'utf-8');
  assert.match(rc, /reading_lite\.json/);
});
