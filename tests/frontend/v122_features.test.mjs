/** Deterministic tests for v1.22.0 compact catalog_lite, EraEvolutionChart, z-scored Reading ABSA, and release workflow. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

import { hydrateCatalogLite } from '../../src/utils/catalogLite.js';
import { filterAndSortGlobalCatalog } from '../../src/utils/globalCatalogFilter.js';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('hydrateCatalogLite expands compact wire keys cleanly and idempotently', () => {
  const sample = [
    {
      id: 820,
      mal_id: 820,
      en: 'Legend of the Galactic Heroes',
      ct: 'h',
      ft: 'tv',
      ps: { critics: [9.376, 0.358, 9.378], hall_of_fame: [9.25, 0.23] },
      pv: { b: 3004, a: 3822, f: 787 },
      cultural_lite: { b: 8.8, zs: { m: 1.803, b: 1.851 } },
      tl: [2010, [8.5, 8.9, 9.1]],
    },
  ];
  const out = hydrateCatalogLite(sample);
  assert.equal(out[0].confidence_tier, 'high');
  assert.equal(out[0].format_type, 'tv_series');
  assert.equal(out[0].preset_scores.critics.cqi_rank, 9.376);
  assert.equal(out[0].preset_scores.critics.cqi, 9.378);
  assert.equal(out[0].platform_votes.bangumi, 3004);
  assert.equal(out[0].cultural_lite.zs.mal, 1.803);
  assert.deepEqual(out[0].tl, [[2010, 8.5], [2011, 8.9], [2012, 9.1]]);
  // Idempotent second call
  hydrateCatalogLite(out);
  assert.equal(out[0].preset_scores.critics.cqi_rank, 9.376);
  assert.deepEqual(out[0].tl[0], [2010, 8.5]);
});

test('filterAndSortGlobalCatalog filters and ranks extracted logic accurately', () => {
  const pool = [
    { mal_id: 1, en: 'A', year: 1979, genres: ['Sci-Fi'], confidence_tier: 'high', cqi_rank: 8.5, delta: 0.2 },
    { mal_id: 2, en: 'B', year: 2024, genres: ['Drama'], confidence_tier: 'low', cqi_rank: 9.1, delta: 0.5 },
  ];
  const res = filterAndSortGlobalCatalog(pool, { confFilter: 'no_low', selectedGenre: 'Sci-Fi' });
  assert.equal(res.length, 1);
  assert.equal(res[0].mal_id, 1);
});

test('v1.22.0 components, reports, and release-extension workflow exist', () => {
  for (const rel of [
    '.github/workflows/release-extension.yml',
    'scripts/build_era_evolution_report.py',
    'public/data/era_evolution_report.json',
    'src/components/EraEvolutionChart.svelte',
    'src/utils/catalogLite.js',
    'src/utils/globalCatalogFilter.js',
  ]) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'LeaderboardTable.svelte'), 'utf-8'), /anime_to_reading\.json/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'ReadingComparePanel.svelte'), 'utf-8'), /exportReadingComparePng/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src', 'components', 'SourceVsAnimeHub.svelte'), 'utf-8'), /mean_z_anime_minus_source/);
  assert.match(fs.readFileSync(path.join(ROOT, '.github', 'workflows', 'refresh-data.yml'), 'utf-8'), /run_jikan/);
});
