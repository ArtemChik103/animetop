/** Deterministic tests for v1.21.0 UI wiring, Pareto sweep, Ctrl+K reading search & specs_data. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.21.0 modular specs_data, Pareto report, and reading_search exist', () => {
  for (const rel of [
    'scripts/collections_builder/specs_data.py',
    'scripts/run_absa_weight_sweep.py',
    'public/data/absa_weight_sweep_report.json',
    'public/data/reading_search.json',
  ]) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
  const rs = JSON.parse(fs.readFileSync(path.join(ROOT, 'public', 'data', 'reading_search.json'), 'utf-8'));
  assert.ok(Array.isArray(rs) && rs.length >= 500, 'Expected >=500 titles in reading_search.json');
  const rl = JSON.parse(fs.readFileSync(path.join(ROOT, 'public', 'data', 'reading_lookup.json'), 'utf-8'));
  assert.ok(rl.by_anime && Object.keys(rl.by_anime).length >= 100, 'Expected by_anime map in reading_lookup.json');
});

test('v1.21.0 Reading ABSA UI, Lab Pareto curves, Ctrl+K Reading search, and anime What-to-Read are wired', () => {
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'ReadingCatalogView.svelte'), 'utf-8'), /Has ABSA/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'SourceVsAnimeHub.svelte'), 'utf-8'), /relative_vs_corpus_shift/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'ReadingComparePanel.svelte'), 'utf-8'), /worldbuilding/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'LabInsightsPanels.svelte'), 'utf-8'), /absaSweep/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'layouts', 'Layout.astro'), 'utf-8'), /reading_search\.json/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'pages', 'anime', '[id].astro'), 'utf-8'), /readNextPicks/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'pages', 'en', 'anime', '[id].astro'), 'utf-8'), /readNextPicks/);
});
