/** Deterministic unit tests for v1.17.0 helpers: 2D EB-Shrink preset, modular App/WatchlistDrawer utils, and new routes. */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.17.0 new pages and modular utilities exist', () => {
  for (const rel of [
    'src/utils/leaderboardFilter.js',
    'src/utils/watchlistActions.js',
    'src/components/Winter2027Tracker.svelte',
    'src/components/AnimeDnaHub.svelte',
    'src/components/ReadingCatalogView.svelte',
    'src/pages/winter-2027.astro',
    'src/pages/en/winter-2027.astro',
    'src/pages/dna.astro',
    'src/pages/en/dna.astro',
    'src/pages/reading.astro',
    'src/pages/en/reading.astro',
    'src/animetop/core/reading_cqi.py',
    'scripts/fetch_reading_catalog.py',
  ]) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
});

test('2D East-blind EB-Shrink shrinks thin titles strongly and keeps high-evidence titles near full rev_adj', async () => {
  const { computeEbLogMembersWeight, computePresetRankedList } = await import('../../src/utils/leaderboardFilter.js');
  const thin = { id: 1, members: 20_000, n_revs: 2, rev_adj: 0.25, cqi: 8.25, cqi_rank: 8.2, mal_score: 8.0 };
  const rich = { id: 2, members: 600_000, n_revs: 120, rev_adj: 0.25, cqi: 8.25, cqi_rank: 8.2, mal_score: 8.0 };
  const wThin = computeEbLogMembersWeight(thin);
  const wRich = computeEbLogMembersWeight(rich);
  assert.ok(wThin < 0.05, `Expected thin weight < 0.05, got ${wThin}`);
  assert.ok(wRich > 0.85, `Expected rich weight > 0.85, got ${wRich}`);

  const ranked = computePresetRankedList([thin, rich], 'curator_eb', null, false);
  assert.equal(ranked[0].id, 2);
  assert.ok(ranked[0].cqi_rank > ranked[1].cqi_rank);
});

test('watchlistActions computes taste extra and backlog prioritization cleanly', async () => {
  const { computeTasteExtra, computeBacklogAdvice } = await import('../../src/utils/watchlistActions.js');
  const pool = [
    { mal_id: 1, en: 'A', genres: ['Drama', 'Sci-Fi'], studio: 'MADHOUSE', mal_score: 8.0, cqi_rank: 8.8 },
    { mal_id: 2, en: 'B', genres: ['Drama'], studio: 'MADHOUSE', mal_score: 8.2, cqi_rank: 8.6 },
    { mal_id: 3, en: 'C', genres: ['Action'], studio: 'Bones', mal_score: 7.9, cqi_rank: 8.4, genre_z: 1.5 },
    { mal_id: 4, en: 'D', genres: ['Comedy'], studio: 'KyoAni', mal_score: 7.5, cqi_rank: 7.8, genre_z: -0.2 },
  ];
  const entries = {
    1: { status: 'Completed', score: 9 },
    2: { status: 'Completed', score: 9 },
    3: { status: 'Plan to Watch', score: 0 },
    4: { status: 'Plan to Watch', score: 0 },
  };
  const extra = computeTasteExtra(pool, entries, 'en');
  assert.equal(extra.favoriteStudio, 'MADHOUSE');
  assert.equal(extra.topGenres[0][0], 'Drama');
  const advice = computeBacklogAdvice(pool, entries, [{ mal_id: 3, matchPct: 90 }]);
  assert.equal(advice[0].mal_id, 3);
});
