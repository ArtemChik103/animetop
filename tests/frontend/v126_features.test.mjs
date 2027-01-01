/** Deterministic tests for v1.26.0 features, reports, and extension v2.4.0. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {
  buildAnimeSearchIndex,
  buildHofRankMap,
  buildMalRankMap,
  filterSeasonalLongRunning,
} from '../../src/utils/appRankHelpers.js';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('appRankHelpers builds search index, MAL/HoF rank maps, and seasonal carryovers', () => {
  const items = [
    { id: '1', en: 'Alpha', mal_score: 8.1, rank: 2, format_type: 'tv', preset_scores: { hall_of_fame: { cqi_rank: 9.0 } } },
    { id: '2', en: 'Beta', mal_score: 9.2, rank: 1, format_type: 'long_running', preset_scores: { hall_of_fame: { cqi_rank: 8.0 } } },
  ];
  assert.match(buildAnimeSearchIndex(items).get('1'), /alpha/);
  assert.equal(buildMalRankMap(items).get('2'), 1);
  assert.equal(buildHofRankMap(items).get('1'), 1);
  assert.equal(filterSeasonalLongRunning(items, true, true).length, 1);
  assert.equal(filterSeasonalLongRunning(items, false, true).length, 0);
});

test('v1.26.0 scripts, components, routes, and EB paradox/retro reports exist', () => {
  for (const rel of [
    'scripts/build_2026_retro_report.py',
    'scripts/fetch_reading_authors_anilist.py',
    'src/components/Retro2026Panel.svelte',
    'src/components/ReadingCreatorsHub.svelte',
    'src/pages/reading/creators.astro',
    'src/pages/en/reading/creators.astro',
    'src/pages/reading/embed/[id].astro',
    'src/pages/en/reading/embed/[id].astro',
    'public/data/retro_2026_report.json',
    'public/data/adaptation_paradox_report.json',
  ]) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
  const ap = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/adaptation_paradox_report.json'), 'utf-8'));
  assert.ok(ap.regression_to_mean && Array.isArray(ap.regression_to_mean.tiers));
  assert.ok(ap.best_adapters.every((s) => typeof s.eb_delta === 'number'));
});

test('v1.26.0 fixes reading badge interpolation, wires Top Movers, dist slim, and Ext v2.4.0', () => {
  const rd = fs.readFileSync(path.join(ROOT, 'src/components/ReadingDetailPage.astro'), 'utf-8');
  assert.ok(!rd.includes('px-2.5 py-0.5 {item.confidence_tier'), 'Uninterpolated class in ReadingDetailPage.astro');
  const astroCfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8') + '\n' + fs.readFileSync(path.join(ROOT, 'scripts/api_v1_manifest.mjs'), 'utf-8');
  assert.match(astroCfg, /retro-2026\.json/);
  assert.match(astroCfg, /winter-2027-lookup\.json/);
  assert.match(astroCfg, /reading-creators\.json/);
  assert.match(astroCfg, /unlinkSync\(distCatIdx\)/);
  const wTracker = fs.readFileSync(path.join(ROOT, 'src/components/Winter2027Tracker.svelte'), 'utf-8');
  assert.match(wTracker, /winter-top-movers/);
  const rCompare = fs.readFileSync(path.join(ROOT, 'src/components/ReadingComparePanel.svelte'), 'utf-8');
  assert.match(rCompare, /copyCompareLink/);
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension/manifest.json'), 'utf-8'));
  const majMin = manifest.version.split('.').slice(0, 2).join('.');
  const popup = fs.readFileSync(path.join(ROOT, 'extension/popup/popup.html'), 'utf-8');
  assert.ok(popup.includes(`v${majMin}`));
  const userJs = fs.readFileSync(path.join(ROOT, 'extension/animetop-honest-cqi.user.js'), 'utf-8');
  assert.match(userJs, /cachedWinterLookup/);
  assert.match(userJs, new RegExp(`@version\\s+${manifest.version.replaceAll('.', '\\.')}`));
});
