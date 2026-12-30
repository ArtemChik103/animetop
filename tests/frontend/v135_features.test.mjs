/** Deterministic tests for v1.35.0: pyproject sync, ApiExplorer v1.35 datasets, SpotTheBiasQuiz, Top Unadapted Reading showcase, and unified RU/EN hub templates. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.35.0 syncs pyproject version, updates ApiExplorer, and adds SpotTheBiasQuiz + Top Unadapted', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf-8'));
  const pyproj = fs.readFileSync(path.join(ROOT, 'pyproject.toml'), 'utf-8');
  assert.match(pyproj, new RegExp(`version = "${pkg.version.replace(/\./g, '\\.')}"`));

  const explorer = fs.readFileSync(path.join(ROOT, 'src/components/ApiExplorer.svelte'), 'utf-8');
  for (const ep of ['reading.parquet', 'reading.csv', 'mal-sort-bias.json', 'reading-mal-sort-bias.json', 'reading-reaction-weights.json', 'reading-rev-ablation.json']) {
    assert.ok(explorer.includes(ep), `ApiExplorer.svelte missing ${ep}`);
  }

  const mp = fs.readFileSync(path.join(ROOT, 'src/components/MethodologyPage.astro'), 'utf-8');
  assert.match(mp, /SpotTheBiasQuiz/);
  assert.ok(fs.existsSync(path.join(ROOT, 'src/components/SpotTheBiasQuiz.svelte')));

  const rcv = fs.readFileSync(path.join(ROOT, 'src/components/ReadingCatalogView.svelte'), 'utf-8');
  assert.match(rcv, /reading-unadapted-showcase-btn/);
});

test('v1.35.0 unifies remaining 11 RU/EN hub page pairs', () => {
  const pairs = [
    ['creators.astro', 'CreatorsPage'],
    ['franchises.astro', 'FranchisesPage'],
    ['catalog.astro', 'CatalogPage'],
    ['reading.astro', 'ReadingPage'],
    ['winter-2027.astro', 'Winter2027Page'],
    ['privacy.astro', 'PrivacyPage'],
    ['dna.astro', 'DnaPage'],
    ['versus.astro', 'VersusPage'],
    ['tierlist.astro', 'TierlistPage'],
    ['explore.astro', 'ExplorePage'],
    ['reading/creators.astro', 'ReadingCreatorsPage'],
  ];
  for (const [rel, comp] of pairs) {
    assert.match(fs.readFileSync(path.join(ROOT, 'src/pages', rel), 'utf-8'), new RegExp(comp), `EN ${rel}`);
    assert.match(fs.readFileSync(path.join(ROOT, 'src/pages/ru', rel), 'utf-8'), new RegExp(comp), `RU ${rel}`);
  }
});
