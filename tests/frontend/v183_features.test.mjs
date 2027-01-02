import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { describeRevSource } from '../../src/utils/revSource.js';

test('v1.83.0: revSource helper, ReviewSortExplorer, BibTeX/APA, confound box & Ext v2.31.0', () => {
  assert.equal(describeRevSource('S', 'en').short, 'Rev: Jikan');
  assert.equal(describeRevSource('B', 'en').short, 'Rev: Mixed');
  assert.equal(describeRevSource('N', 'en').short, 'Rev: Newest');
  assert.equal(describeRevSource('', 'ru').code, '0');

  assert.ok(fs.existsSync('src/components/ReviewSortExplorer.svelte'));
  assert.match(fs.readFileSync('src/components/StoryPage.astro', 'utf8'), /ReviewSortExplorer/);
  assert.match(fs.readFileSync('src/components/LabPage.astro', 'utf8'), /ReviewSortExplorer/);
  assert.match(fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf8'), /describeRevSource/);
  assert.match(fs.readFileSync('src/components/DevelopersPage.astro', 'utf8'), /dev-code-bibtex/);
  assert.match(fs.readFileSync('src/components/MethodologyPage.astro', 'utf8'), /id="jikan-confound"/);

  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf8'));
  const parts = mf.version.split('.').map(Number);
  assert.ok(parts[0] > 2 || (parts[0] === 2 && parts[1] >= 31), `Expected ext >= 2.31.0, got ${mf.version}`);
  const ext = fs.readFileSync('extension/content.js', 'utf8');
  assert.match(ext, /rev-source-map\.json/);
  assert.doesNotMatch(ext, /innerHTML|outerHTML|insertAdjacentHTML/);
});
