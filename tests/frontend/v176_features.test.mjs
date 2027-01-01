import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { DUCKDB_PRESETS } from '../../src/utils/duckDbPresets.js';
import { computeMalShelfAudit } from '../../src/utils/malShelfAudit.js';
import { computeEraEquivalent } from '../../src/utils/eraEquivalent.js';

test('v1.76.0: duckDbPresets, malShelfAudit, eraEquivalent helpers work accurately', () => {
  assert.ok(DUCKDB_PRESETS.length >= 20);
  const sandbox = fs.readFileSync('src/components/DuckDbSandbox.svelte', 'utf-8');
  assert.match(sandbox, /duckDbPresets\.js/);
  assert.ok(sandbox.split('\n').length < 430);

  const catalog = [
    { id: 1, mal_id: 1, en: 'Classic A', year: 1998, genres: ['Sci-Fi'], cqi_rank: 8.8, rev_adj: 0.12, cultural: { z_east: 0.8, z_west: 0.2 }, is_hidden_gem: false },
    { id: 2, mal_id: 2, en: 'Modern B', year: 2024, genres: ['Sci-Fi'], cqi_rank: 7.9, rev_adj: -0.25, cultural: { z_east: 0.1, z_west: 0.4 }, is_hidden_gem: false },
    { id: 3, mal_id: 3, en: 'Gem C', year: 2005, genres: ['Sci-Fi'], cqi_rank: 8.5, rev_adj: 0.05, cultural: { z_east: 0.7, z_west: 0.1 }, is_hidden_gem: true },
  ];
  const entries = {
    '1': { status: 'Completed', score: 9 },
    '2': { status: 'Completed', score: 7 },
    '3': { status: 'Plan to Watch', score: 0 },
  };
  const audit = computeMalShelfAudit(catalog, entries, 5);
  assert.ok(audit);
  assert.equal(audit.watchedCount, 2);
  assert.equal(audit.leanKey, 'east');
  assert.equal(audit.revImpacts[0].mal_id, '2');
  assert.equal(audit.unwatchedGems[0].mal_id, 3);

  const eqModern = computeEraEquivalent(8.0, 2024);
  assert.ok(eqModern);
  assert.equal(eqModern.sourceDecade, '2020s');
  assert.equal(eqModern.targetDecade, '1990s');
  assert.ok(eqModern.equivalentMal < 8.0);
});

test('v1.76.0: UI wiring for Versus/Compare rev_adj, Winter v3_shadow, Lab panel & no-undef guard', () => {
  assert.match(fs.readFileSync('src/components/VersusArena.svelte', 'utf-8'), /rev_adj: OFF/);
  assert.match(fs.readFileSync('src/components/CompareModal.svelte', 'utf-8'), /rev_adj: OFF/);
  assert.match(fs.readFileSync('src/components/WatchlistDrawer.svelte', 'utf-8'), /computeMalShelfAudit/);
  assert.match(fs.readFileSync('src/components/Winter2027Page.astro', 'utf-8'), /adaptation_2027_predictions_v3_shadow\.json/);
  assert.match(fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf-8'), /computeEraEquivalent/);
  assert.match(fs.readFileSync('src/components/LabPage.astro', 'utf-8'), /V176SciencePanel/);
  assert.match(fs.readFileSync('package.json', 'utf-8'), /check_svelte_undefs\.mjs/);
});