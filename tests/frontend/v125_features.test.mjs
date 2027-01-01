/** Deterministic tests for v1.25.0 features: Reading Era chart, Unadapted Roulette, Lab sliders, Winter diff, OpenAPI, wizard refactor. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.25.0 components, scripts, and reports exist', () => {
  const required = [
    'scripts/build_reading_era_evolution.py',
    'public/data/reading_era_evolution_report.json',
    'src/components/ReadingEraChart.svelte',
    'src/components/ReadingRouletteWidget.svelte',
    'src/components/LabInteractiveSliders.svelte',
    'src/components/GlobalCatalogWizard.svelte',
  ];
  for (const rel of required) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
  const rep = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_era_evolution_report.json'), 'utf-8'));
  assert.ok(Array.isArray(rep.eras) && rep.eras.length >= 6);
  assert.ok(rep.peaks?.anime && rep.peaks?.manga);
});

test('v1.25.0 UI wiring, OpenAPI endpoints, and PR Winter 2027 summary', () => {
  const rp = fs.readFileSync(path.join(ROOT, 'src/components/ReadingPage.astro'), 'utf-8');
  assert.match(rp, /ReadingEraChart/);
  assert.match(rp, /ReadingRouletteWidget/);
  const lab = fs.readFileSync(path.join(ROOT, 'src/components/LabInsightsPanels.svelte'), 'utf-8');
  assert.match(lab, /LabInteractiveSliders/);
  const w27 = fs.readFileSync(path.join(ROOT, 'src/components/Winter2027Tracker.svelte'), 'utf-8');
  assert.match(w27, /Naive t0 Expectation/);
  const api = fs.readFileSync(path.join(ROOT, 'src/components/ApiExplorer.svelte'), 'utf-8');
  assert.match(api, /adaptation-paradox\.json/);
  assert.match(api, /reading-lite\.json/);
  const cfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8') + '\n' + fs.readFileSync(path.join(ROOT, 'scripts/api_v1_manifest.mjs'), 'utf-8');
  assert.match(cfg, /\/api\/v1\/reading-lite\.json/);
  assert.match(cfg, /\/api\/v1\/adaptation-paradox\.json/);
  const pr = fs.readFileSync(path.join(ROOT, 'scripts/generate_pr_summary.py'), 'utf-8');
  assert.match(pr, /winter_2027_live_snapshot\.json/);
});
