/** Deterministic tests for v1.16.0 utilities: profileBackup, Anime DNA, and new audit/build scripts. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.16.0 modular scripts and components exist', () => {
  const required = [
    'scripts/collections_builder/specs.py',
    'scripts/collections_builder/io_utils.py',
    'scripts/collections_builder/index_builder.py',
    'scripts/run_shrinkage_audit.py',
    'scripts/run_absa_disagreement_audit.py',
    'scripts/build_data_health_matrix.py',
    'scripts/build_winter_2027_v2.py',
    'scripts/generate_pr_summary.py',
    'src/utils/profileBackup.js',
    'src/components/AnimeDnaPanel.svelte',
    'src/components/GemRouletteWidget.svelte',
    'src/components/GlobalCatalogGrid.svelte',
    'src/components/VersusStudioPanel.svelte',
    'src/components/VersusQuizPanel.svelte',
    'src/components/LabInsightsPanels.svelte',
    'tests/test_filmarks_invariants.py',
  ];
  for (const rel of required) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
});

test('computeAnimeDna aggregates East/West balance, gems ratio, and completed franchises', async () => {
  const { computeAnimeDna } = await import('../../src/utils/profileBackup.js');
  const pool = [
    { mal_id: 1, year: 2012, studio: 'MADHOUSE', genres: ['Action', 'Drama'], mal_score: 8.0, is_hidden_gem: true, east_z: 1.5, west_z: 0.4, sequel_info: { franchise_id: 'f1' } },
    { mal_id: 2, year: 2014, studio: 'MADHOUSE', genres: ['Drama'], mal_score: 8.2, is_hidden_gem: false, east_z: 1.3, west_z: 0.2, sequel_info: { franchise_id: 'f1' } },
    { mal_id: 3, year: 2015, studio: 'Bones', genres: ['Sci-Fi'], mal_score: 7.5, is_hidden_gem: true, east_z: 1.1, west_z: 0.0, sequel_info: {} },
  ];
  const entries = {
    1: { status: 'Completed', score: 9 },
    2: { status: 'Completed', score: 9 },
    3: { status: 'Completed', score: 8 },
  };
  const dna = computeAnimeDna(pool, entries);
  assert.equal(dna.watchedCount, 3);
  assert.equal(dna.ratedCount, 3);
  assert.equal(dna.gemsCount, 2);
  assert.equal(dna.completedFranchises, 1);
  assert.equal(dna.topStudio, 'MADHOUSE');
  assert.equal(dna.hasEastSignal, true);
  assert.ok(dna.eastPct > 50, `Expected eastPct > 50, got ${dna.eastPct}`);
});

test('extension manifest and userscript version stay aligned (v2.18+)', () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension', 'manifest.json'), 'utf-8'));
  const userJs = fs.readFileSync(path.join(ROOT, 'extension', 'animetop-honest-cqi.user.js'), 'utf-8');
  assert.match(manifest.version, /^2\.(1[89]|[2-9]\d)\.\d+$/);
  assert.match(userJs, new RegExp(`@version\\s+${manifest.version.replaceAll('.', '\\.')}`));
  assert.match(userJs, /\+ Backlog/);
  assert.match(userJs, /mangadex\.org/);
  assert.match(userJs, /novelupdates\.com/);
  assert.match(userJs, /ranobedb\.org/);
});
