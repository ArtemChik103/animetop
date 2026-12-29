import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('v1.43.0 slims /reading/ via shared readingLiteLoader and extracts AppHeroBanner', () => {
  const rp = readFileSync('src/components/ReadingPage.astro', 'utf8');
  assert.ok(!rp.includes('items={readingLite}'), 'ReadingPage.astro must not inline readingLite 4x into island props');
  const loader = readFileSync('src/utils/readingLiteLoader.js', 'utf8');
  assert.ok(loader.includes('reading_lite.json') && loader.includes('_cache'));
  for (const comp of [
    'src/components/ReadingRouletteWidget.svelte',
    'src/components/SourceVsAnimeHub.svelte',
    'src/components/SourceVsAnimeScatter.svelte',
    'src/components/ReadingComparePanel.svelte',
  ]) {
    assert.ok(readFileSync(comp, 'utf8').includes('loadReadingLite'), `${comp} should use loadReadingLite`);
  }
  const app = readFileSync('src/components/App.svelte', 'utf8');
  assert.ok(app.includes('AppHeroBanner'));
  assert.ok(readFileSync('src/components/AppHeroBanner.svelte', 'utf8').includes('weeklyMovers'));
});

test('v1.43.0 wires OOF routing audit, Winter/Spring readiness cards, and Ext v2.14.0 quick search', () => {
  const oof = JSON.parse(readFileSync('public/data/absa_arbitration_routing_oof.json', 'utf8'));
  assert.ok(oof.cross_target_hybrid_on_east_z && oof.splits.length === 4);
  assert.ok(readFileSync('src/components/ArbitrationExplorer.svelte', 'utf8').includes('routingOof'));
  assert.ok(readFileSync('src/components/Winter2027Page.astro', 'utf8').includes('winter-2027-readiness'));

  const popupHtml = readFileSync('extension/popup/popup.html', 'utf8');
  const popupJs = readFileSync('extension/popup/popup.js', 'utf8');
  const contentJs = readFileSync('extension/content.js', 'utf8');
  assert.ok(popupHtml.includes('quickSearch') && popupJs.includes('renderQuickSearch'));
  assert.ok(contentJs.includes('#guess-who-agreed') && contentJs.includes('3M Arb →'));
});
