import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.52.0: surfaces Frozen 2026 Snapshot, releases/latest dataset link, 1,024 Reading count, and MethodologyCharts extraction', () => {
  const retro = fs.readFileSync('src/components/Retro2026Page.astro', 'utf-8');
  assert.match(retro, /retro_2026_final_snapshot\.json/);
  assert.match(retro, /retro-2026-final\.json/);
  assert.match(retro, /Frozen Final Snapshot/);

  const devs = fs.readFileSync('src/components/DevelopersPage.astro', 'utf-8');
  assert.match(devs, /1,024 Reading/);
  assert.match(devs, /1,024 rows/);
  assert.match(devs, /releases\/latest/);
  assert.match(devs, /reading-bangumi-within-title\.json/);
  assert.match(devs, /retro-2026-final\.json/);

  const mp = fs.readFileSync('src/components/MethodologyPage.astro', 'utf-8');
  const mc = fs.readFileSync('src/components/MethodologyCharts.astro', 'utf-8');
  assert.match(mp, /MethodologyCharts/);
  assert.match(mc, /id="sort-bias"/);
  assert.match(mc, /id="bombing"/);

  const backfill = fs.readFileSync('scripts/backfill_reading_bangumi_search.py', 'utf-8');
  assert.match(backfill, /--all-missing-bgm/);
});
