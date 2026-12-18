import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { compile } from 'svelte/compiler';

import { FORMULA_SPECS, FORMULA_TABS, MODULE_GRID_TABS } from '../../src/data/formulaSpecs.js';
import { getInitials, getPosterPlaceholder, handleImageError } from '../../src/utils/imageFallback.js';
import { cleanBadgeText, formatAspectLabel, formatMembers, pluralizeTitles } from '../../src/utils/formatters.js';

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
  assert.equal(manifest.length, 12);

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
});
