import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

test('v1.82.0: Story Ch.06, V2PromotionGateScorecard, GlobalCatalogFilterBar, and Ext v2.30.0', () => {
  const story = fs.readFileSync('src/components/StoryPage.astro', 'utf8');
  assert.match(story, /id="review-sort-mechanics"/);
  assert.match(story, /review_sort_mechanics_v182\.json/);

  const gate = fs.readFileSync('src/components/V2PromotionGateScorecard.astro', 'utf8');
  assert.match(gate, /id="v2-promotion-gate"/);
  assert.match(fs.readFileSync('src/components/Winter2027Page.astro', 'utf8'), /V2PromotionGateScorecard/);
  assert.match(fs.readFileSync('src/components/LabPage.astro', 'utf8'), /V2PromotionGateScorecard/);

  assert.ok(fs.existsSync('src/components/GlobalCatalogFilterBar.svelte'));
  const gcv = fs.readFileSync('src/components/GlobalCatalogView.svelte', 'utf8');
  assert.match(gcv, /GlobalCatalogFilterBar/);
  assert.ok(gcv.split(/\r?\n/).length < 520, 'GlobalCatalogView.svelte should remain cleanly split');

  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf8'));
  const parts = mf.version.split('.').map(Number);
  assert.ok(parts[0] > 2 || (parts[0] === 2 && parts[1] >= 30), `Expected ext >= 2.30.0, got ${mf.version}`);
  const ext = fs.readFileSync('extension/content.js', 'utf8');
  assert.doesNotMatch(ext, /innerHTML|outerHTML|insertAdjacentHTML/);
});
