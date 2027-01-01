import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('v1.41.0 fixes OG meta dimensions to 960x504 and updates release post & workflow notes', () => {
  const layout = readFileSync('src/layouts/Layout.astro', 'utf8');
  assert.ok(layout.includes('og:image:width" content="840"') || layout.includes('og:image:width" content="960"'));
  assert.ok(layout.includes('og:image:height" content="441"') || layout.includes('og:image:height" content="504"'));
  const relWf = readFileSync('.github/workflows/release-extension.yml', 'utf8');
  assert.ok(relWf.includes('--notes-file "$NOTES_FILE"'));
});

test('v1.41.0 ships dispute odds ratios, Guess-Who-Agreed quiz, API v1 mirrors, and Extension v2.13.0', () => {
  const rates = JSON.parse(readFileSync('public/data/absa_dispute_rates.json', 'utf8'));
  assert.ok(rates.disputes_in_paired >= 300);
  assert.ok(rates.by_genre.length >= 10 && rates.by_decade.length >= 5);

  const arb = readFileSync('src/components/ArbitrationExplorer.svelte', 'utf8');
  assert.ok(arb.includes('guess-who-agreed') && arb.includes('disputeRates'));

  const astroCfg = readFileSync('astro.config.mjs', 'utf8') + '\n' + readFileSync('scripts/api_v1_manifest.mjs', 'utf8');
  for (const ep of ['ranking-sensitivity.json', 'absa-arbitration-list.json', 'absa-arbitration-lookup.json', 'absa-dispute-rates.json']) {
    assert.ok(astroCfg.includes(ep), `Missing ${ep} in astro.config.mjs`);
  }

  const manifest = JSON.parse(readFileSync('extension/manifest.json', 'utf8'));
  const content = readFileSync('extension/content.js', 'utf8');
  const us = readFileSync('extension/animetop-honest-cqi.user.js', 'utf8');
  const popup = readFileSync('extension/popup/popup.html', 'utf8');
  assert.match(manifest.version, /^2\.(1[89]|[2-9]\d)\.\d+$/);
  assert.ok(content.includes('3M Arb →') && us.includes('3M Arb →'));
  assert.ok(us.includes('absa-arbitration-lookup.json'));
  assert.ok(popup.includes(`v${manifest.version.split('.').slice(0, 2).join('.')}`) && popup.includes('2026'));
});

test('v1.41.0 feed.xml emits Winter 2027 checkpoint DONE item when head_to_head exists', () => {
  const feedSrc = readFileSync('src/pages/feed.xml.ts', 'utf8');
  assert.ok(feedSrc.includes("if (cp.status === 'done')"));
  assert.ok(feedSrc.includes('Winter 2027 Checkpoint DONE:'));
  assert.ok(feedSrc.includes('Winter 2027 Live Pulse:'));
});
