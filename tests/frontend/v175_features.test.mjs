import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { filterAndSortGlobalCatalog } from '../../src/utils/globalCatalogFilter.js';
import { ERA_BUCKETS, TROPE_LABELS, TROPE_LABELS_EN, buildCatalogBackupPayload, restoreCatalogBackup } from '../../src/utils/catalogHelpers.js';

test('globalCatalogFilter includeRevAdj toggles rev_adj cleanly without mutating rows', () => {
  const rows = [
    { id: 1, mal_id: 1, en: 'Show A', year: 2024, cqi_rank: 7.706, cqi: 7.706, mal_score: 8.12, delta: -0.414, rev_adj: -0.291, genres: ['Action'] },
    { id: 2, mal_id: 2, en: 'Show B', year: 2024, cqi_rank: 7.85, cqi: 7.85, mal_score: 7.9, delta: -0.05, rev_adj: 0.1, genres: ['Drama'] },
  ];
  const on = filterAndSortGlobalCatalog(rows, { includeRevAdj: true });
  assert.equal(on[0].mal_id, 2);
  assert.equal(on[0].cqi_rank, 7.85);

  const off = filterAndSortGlobalCatalog(rows, { includeRevAdj: false });
  assert.equal(off[0].mal_id, 1, 'Removing -0.291 rev_adj should lift Show A above Show B');
  assert.equal(off[0]._cqiRank, 7.997);
  assert.equal(off[0]._delta, -0.123);
  assert.equal(rows[0].cqi_rank, 7.706, 'Original row must stay immutable');
});

test('catalogHelpers exports constants and round-trips backup JSON', () => {
  assert.ok(ERA_BUCKETS.length >= 6);
  assert.ok(TROPE_LABELS.time_loop && TROPE_LABELS_EN.time_loop);
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => store.get(k) ?? null,
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
    clear: () => store.clear(),
    key: () => null,
    length: 0,
  };
  store.set('animetop_watchlist', JSON.stringify({ entries: { '1': { status: 'Completed', score: 9 }, '2': { status: 'Plan to Watch', score: 0 } } }));
  store.set('animetop_bookmarks', JSON.stringify(['1']));
  const payload = buildCatalogBackupPayload('en');
  assert.equal(payload.app, 'animetop');
  store.clear();
  const res = restoreCatalogBackup(JSON.stringify(payload));
  assert.equal(res.ok, true);
  if (res.ok) {
    assert.equal(res.watchedSet.has('1'), true);
    assert.equal(res.watchedSet.has('2'), false);
  }
  assert.equal(restoreCatalogBackup('{"foo":1}').ok, false);
  assert.equal(restoreCatalogBackup('not-json').ok, false);
});

test('story page, controlled audits panel, and slim AnimeShareButton exist', () => {
  const story = fs.readFileSync('src/components/StoryPage.astro', 'utf-8');
  assert.match(story, /animation-timeline:\s*view\(\)/);
  assert.match(story, /prefers-reduced-motion:\s*no-preference/);
  const share = fs.readFileSync('src/components/AnimeShareButton.svelte', 'utf-8');
  assert.match(share, /\/api\/v1\/anime\//);
  const detail = fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf-8');
  assert.match(detail, /no-poster\.svg/);
  assert.ok(!detail.includes('data:image/svg+xml;utf8'));
});

test('main dashboard rev_adj toggle, EraScoreTranslator, DuckDB presets, and ext v2.26.0', async () => {
  const { computePresetRankedList } = await import('../../src/utils/leaderboardFilter.js');
  const rows = [
    { id: 1, mal_id: 1, en: 'A', cqi: 7.70, cqi_rank: 7.70, mal_score: 8.10, delta: -0.40, rev_adj: -0.30 },
    { id: 2, mal_id: 2, en: 'B', cqi: 7.85, cqi_rank: 7.85, mal_score: 7.90, delta: -0.05, rev_adj: 0.05 },
  ];
  const off = computePresetRankedList(rows, 'curator', null, false, 16.0, false);
  assert.equal(off[0].mal_id, 1);
  assert.equal(off[0].cqi_rank, 8.0);
  assert.equal(rows[0].cqi_rank, 7.70);

  const tb = fs.readFileSync('src/components/SmartToolbar.svelte', 'utf-8');
  assert.match(tb, /includeRevAdj/);
  assert.match(tb, /rev_adj: OFF/);

  const appSrc = fs.readFileSync('src/components/App.svelte', 'utf-8');
  assert.match(appSrc, /import\s*\{[^}]*saveCustomWeights[^}]*\}\s*from\s*'\.\.\/utils\/customPreset\.js'/);
  const urlSrc = fs.readFileSync('src/utils/urlState.js', 'utf-8');
  assert.match(urlSrc, /p\.get\('rev'\) === '0'/);
  assert.match(urlSrc, /p\.set\('rev', '0'\)/);

  const tr = fs.readFileSync('src/components/EraScoreTranslator.svelte', 'utf-8');
  assert.match(tr, /type="range"/);
  assert.match(tr, /<output/);
  assert.match(tr, /@supports not \(opacity: progress/);

  const story = fs.readFileSync('src/components/StoryPage.astro', 'utf-8');
  assert.match(story, /EraScoreTranslator/);

  const duck = fs.readFileSync('src/components/DuckDbSandbox.svelte', 'utf-8') + '\n' + fs.readFileSync('src/utils/duckDbPresets.js', 'utf-8');
  assert.match(duck, /id: 'mnar_bounds'/);
  assert.match(duck, /id: 'rev_adj_2020s_drag'/);

  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf-8'));
  const content = fs.readFileSync('extension/content.js', 'utf-8');
  const us = fs.readFileSync('extension/animetop-honest-cqi.user.js', 'utf-8');
  assert.ok(us.includes(`@version      ${mf.version}`));
  assert.match(content, /2020s drift/);
  assert.ok(!content.includes('innerHTML'));
});
