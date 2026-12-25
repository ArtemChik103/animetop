import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { compile } from 'svelte/compiler';

import { FORMULA_SPECS, FORMULA_TABS, MODULE_GRID_TABS } from '../../src/data/formulaSpecs.js';
import { getInitials, getPosterPlaceholder, handleImageError } from '../../src/utils/imageFallback.js';
import { cleanBadgeText, formatAspectLabel, formatMembers, formatReleaseType, pluralizeTitles, rebuildShapWaterfall } from '../../src/utils/formatters.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..', '..');

test('imageFallback extracts initials and escapes SVG XML safely', () => {
  assert.equal(getInitials(''), 'AT');
  assert.equal(getInitials('Frieren'), 'FRI');
  assert.equal(getInitials('Steel Ball Run'), 'SBR');

  const uri = getPosterPlaceholder('Show <script>&alert', 'Sci-Fi', 'A&B <Studio>');
  assert.ok(uri.startsWith('data:image/svg+xml;charset=utf-8,'));
  const decoded = decodeURIComponent(uri);
  assert.ok(!decoded.includes('<script>'));
  assert.ok(decoded.includes('&lt;script&gt;&amp;alert'));

  /** @type {{ currentTarget: any }} */
  const evt = { currentTarget: { onerror: () => {}, src: 'broken.jpg' } };
  handleImageError(evt, 'Re:ZERO', 'Drama', 'White Fox');
  assert.equal(evt.currentTarget.onerror, null);
  assert.ok(evt.currentTarget.src.startsWith('data:image/svg+xml'));
});

test('formulaSpecs covers every FormulaModal tab without broken mappings', () => {
  const seen = new Set();
  for (const tab of FORMULA_TABS) {
    assert.ok(!seen.has(tab.id), `Duplicate formula tab id: ${tab.id}`);
    seen.add(tab.id);
    const hasSpec = Boolean(/** @type {Record<string, unknown>} */ (FORMULA_SPECS)[tab.id]);
    const hasGrid = Boolean(/** @type {Record<string, unknown>} */ (MODULE_GRID_TABS)[tab.id]);
    assert.ok(hasSpec !== hasGrid, `Tab ${tab.id} must resolve cleanly to either FORMULA_SPECS or MODULE_GRID_TABS`);
  }
  assert.equal(FORMULA_TABS[0].id, 'core');
});

test('frontend public JSON artifacts exclude bloated internal fields and uphold Honest CQI schema', () => {
  const manifestPath = path.join(ROOT_DIR, 'public', 'data', 'collections_manifest.json');
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
  assert.equal(manifest.length, 63);

  const pkg = JSON.parse(fs.readFileSync(path.join(ROOT_DIR, 'package.json'), 'utf-8'));
  assert.equal(
    String(pkg.scripts?.build || '').includes('main.py enrich'),
    false,
    'package.json build script must not run legacy single-season src/main.py enrich',
  );

  const enrichedPath = path.join(ROOT_DIR, 'public', 'data', 'collections', 'season_2026_summer.json');
  const items = JSON.parse(fs.readFileSync(enrichedPath, 'utf-8'));
  assert.equal(items.length, 50);

  for (const [idx, item] of items.entries()) {
    assert.equal('reviews' in item, false, `Raw reviews leaked at index ${idx}`);
    assert.equal('cross_platform_reviews' in item, false, `Unused cross_platform_reviews leaked at index ${idx}`);
    assert.equal('bayesian_core' in item, false, `Unused bayesian_core leaked at index ${idx}`);
    assert.equal('season_kemeny' in item, false, `Unused season_kemeny leaked at index ${idx}`);
    assert.equal('bocpd_changepoint' in item, false, `Removed bocpd_changepoint leaked at index ${idx}`);
    assert.equal('narrative_tda' in item, false, `Removed narrative_tda leaked at index ${idx}`);
    assert.equal('aspect_copula' in item, false, `Removed aspect_copula leaked at index ${idx}`);
    assert.equal(typeof item.cross_platform_estimated, 'boolean');
    assert.ok(Array.isArray(item.cultural?.observed_platforms) && item.cultural.observed_platforms.includes('mal'));
    assert.ok(Array.isArray(item.ci_95) && item.ci_95.length === 2);
    assert.equal(typeof item.cqi_rank, 'number');
    assert.equal(typeof item.cqi, 'number');
  }
});

test('all Svelte 5 components compile cleanly with zero compiler or a11y warnings', () => {
  /** @param {string} dir @returns {string[]} */
  function walk(dir) {
    /** @type {string[]} */
    let out = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) out = out.concat(walk(full));
      else if (full.endsWith('.svelte')) out.push(full);
    }
    return out;
  }

  const componentsDir = path.join(ROOT_DIR, 'src', 'components');
  const files = walk(componentsDir);
  assert.ok(files.length >= 20, `Expected at least 20 Svelte components, found ${files.length}`);

  /** @type {string[]} */
  const allWarnings = [];
  for (const file of files) {
    const source = fs.readFileSync(file, 'utf-8');
    const result = compile(source, { filename: file, generate: 'client' });
    for (const w of result.warnings) {
      allWarnings.push(`${path.relative(ROOT_DIR, file)}:${w.start?.line ?? '?'}: [${w.code}] ${w.message}`);
    }
  }
  assert.deepEqual(allWarnings, []);
});

test('formatters pluralize Russian titles, format audience counts, and clean badge text', () => {
  assert.equal(pluralizeTitles(1), 'тайтл');
  assert.equal(pluralizeTitles(2), 'тайтла');
  assert.equal(pluralizeTitles(3), 'тайтла');
  assert.equal(pluralizeTitles(5), 'тайтлов');
  assert.equal(pluralizeTitles(11), 'тайтлов');
  assert.equal(pluralizeTitles(21), 'тайтл');
  assert.equal(pluralizeTitles(50), 'тайтлов');

  assert.equal(formatMembers(null), '—');
  assert.equal(formatMembers(336000), '336K');
  assert.equal(formatMembers(1250000), '1.25M');

  assert.equal(cleanBadgeText('Лучше залпом (Binge 🚀)'), 'Лучше залпом (Binge)');
  assert.equal(formatAspectLabel('plot'), 'Сюжет');
  assert.equal(formatAspectLabel('pacing'), 'Темп');
  assert.equal(formatReleaseType('long_running'), 'Долгострой');
  assert.equal(formatReleaseType('ona_series'), 'ONA');
  assert.equal(formatReleaseType('movie_special'), 'Фильм / Спешл');
});

test('rebuildShapWaterfall reconciles preset score exactly and no legacy CQI 14.0 labels remain', () => {
  const item = {
    mal_score: 9.02,
    n_revs: 106,
    age_months: 300,
    retention: { retention_rate: 78.8 },
    cultural: { observed_platforms: ['mal', 'anilist', 'bangumi', 'anidb'] },
    sequel_info: { discount: 0.0, retention_ratio: 1.0 },
  };
  const ps = {
    cqi: 8.937,
    cqi_rank: 8.937,
    calibrated_base: 8.95,
    rev_adj: 0.012,
    ret_adj: -0.025,
    passion_adj: 0.0,
    peak_adj: 0.0,
    niche_adj: 0.0,
    curatorial_compression: 0.0,
    b_seq: 0.0,
    cooling_drift: 0.0,
  };
  const wf = rebuildShapWaterfall(item, ps);
  assert.equal(wf.final_cqi, 8.937);
  const lastStep = wf.waterfall_steps[wf.waterfall_steps.length - 1];
  assert.equal(lastStep.running_total, 8.937);

  const imgFallback = fs.readFileSync(path.join(ROOT_DIR, 'src', 'utils', 'imageFallback.js'), 'utf-8');
  const bingeModal = fs.readFileSync(path.join(ROOT_DIR, 'src', 'components', 'BingeWeeklyAdvisorModal.svelte'), 'utf-8');
  assert.ok(!imgFallback.includes('CQI 14.0'));
  assert.ok(!bingeModal.includes('CQI 14.0'));
});

test('computeFiveDimRecommendations ranks matching unwatched titles by 5D cosine similarity', async () => {
  const { computeFiveDimRecommendations } = await import('../../src/utils/watchlist.js');
  const pool = [
    { id: 1, mal_id: 1, en: 'Fav Plot', cqi_rank: 9.0, aspects: { plot: 9.8, animation: 7.0, sound: 8.2, characters: 9.5, pacing: 8.0 } },
    { id: 2, mal_id: 2, en: 'Fav Plot 2', cqi_rank: 8.8, aspects: { plot: 9.4, animation: 7.2, sound: 8.0, characters: 9.2, pacing: 8.1 } },
    { id: 3, mal_id: 3, en: 'Unwatched Plot Gem', cqi_rank: 8.6, aspects: { plot: 9.5, animation: 7.0, sound: 8.1, characters: 9.1, pacing: 7.9 } },
    { id: 4, mal_id: 4, en: 'Unwatched Action Sakuga', cqi_rank: 8.6, aspects: { plot: 6.5, animation: 9.9, sound: 8.5, characters: 6.8, pacing: 9.2 } },
  ];
  const entries = {
    '1': { status: 'Completed', score: 10, title: 'Fav Plot' },
    '2': { status: 'Completed', score: 9, title: 'Fav Plot 2' },
  };
  const { favCount, recs, profile } = computeFiveDimRecommendations(pool, entries, 4);
  assert.equal(favCount, 2);
  assert.ok(profile && profile.plot > profile.animation);
  assert.equal(recs.length, 2);
  assert.equal(recs[0].en, 'Unwatched Plot Gem');
  assert.ok(recs[0].matchPct > recs[1].matchPct);
});

test('computeSimilarTitles and parseShikimoriRatesJson work accurately', async () => {
  const { computeSimilarTitles, parseShikimoriRatesJson } = await import('../../src/utils/watchlist.js');
  const pool = [
    { id: 10, mal_id: 10, en: 'Target Drama', genres: ['Drama', 'Sci-Fi'], cqi_rank: 9.0, similar_to: ['Match B'], aspects: { plot: 9.6, animation: 7.0, sound: 8.5, characters: 9.5, pacing: 8.0 } },
    { id: 11, mal_id: 11, en: 'Match B', genres: ['Drama', 'Sci-Fi'], cqi_rank: 8.9, aspects: { plot: 9.4, animation: 7.2, sound: 8.4, characters: 9.2, pacing: 8.1 } },
    { id: 12, mal_id: 12, en: 'Unrelated Comedy', genres: ['Comedy'], cqi_rank: 7.5, aspects: { plot: 6.5, animation: 9.5, sound: 7.0, characters: 6.8, pacing: 9.3 } },
  ];
  const sims = computeSimilarTitles(pool[0], pool, 2);
  assert.equal(sims[0].en, 'Match B');
  assert.ok(sims[0].matchPct >= 75);

  const parsed = parseShikimoriRatesJson(JSON.stringify([
    { target_id: 820, status: 'completed', score: 10, anime: { name: 'LoGH' } },
    { target_id: 5114, status: 'planned', score: 0, anime: { russian: 'Стальной алхимик' } },
  ]));
  assert.equal(parsed.count, 2);
  assert.equal(parsed.entries['820'].status, 'Completed');
  assert.equal(parsed.entries['820'].score, 10);
  assert.equal(parsed.entries['5114'].status, 'Plan to Watch');
});
