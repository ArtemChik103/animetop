import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('v1.39.0 ships 3M arbitration lookup and UI integration in modal & Lab', () => {
  const lookup = JSON.parse(readFileSync('public/data/absa_arbitration_lookup.json', 'utf8'));
  assert.ok(Object.keys(lookup).length >= 300, 'Expected >=300 arbitrated anime entries');
  const first = Object.values(lookup)[0];
  for (const key of ['q', 'g', 'a', 'm', 'v']) {
    assert.ok(key in first, `Missing key ${key} in absa_arbitration_lookup entry`);
  }
  const modal = readFileSync('src/components/modal/ModalOverviewTab.svelte', 'utf8');
  const astroCfg = readFileSync('astro.config.mjs', 'utf8') + '\n' + readFileSync('scripts/api_v1_manifest.mjs', 'utf8');
  const panel = readFileSync('src/components/ConformalReliabilityPanel.svelte', 'utf8');
  const lab = readFileSync('src/components/LabPage.astro', 'utf8');
  assert.ok(astroCfg.includes('absa_arbitration_lookup.json'));
  assert.ok(modal.includes('arb_3m'));
  assert.ok(modal.includes('3M Arbitration:'));
  assert.ok(lab.includes('absa_arbitration_report.json'));
  assert.ok(panel.includes('selectedNominal'));
  assert.ok(panel.includes('3-Model Blind Arbitration'));
});

test('v1.39.0 surfaces Z-aligned scatter, Spring 2027 audit overrides, review-backed pills, conf90/LCB, and Winter Live Pulse', () => {
  const scatter = readFileSync('src/components/SourceVsAnimeScatter.svelte', 'utf8');
  const spring = readFileSync('src/components/Spring2027RadarPanel.svelte', 'utf8');
  const readingCat = readFileSync('src/components/ReadingCatalogView.svelte', 'utf8');
  const readingDet = readFileSync('src/components/ReadingDetailPage.astro', 'utf8');
  const animeDet = readFileSync('src/components/AnimeDetailPage.astro', 'utf8');
  const winterPage = readFileSync('src/components/Winter2027Page.astro', 'utf8');
  assert.ok(scatter.includes('Z-aligned'));
  assert.ok(spring.includes('springAudit'));
  assert.ok(readingCat.includes('Reviewed') || readingCat.includes('review-backed'));
  assert.ok(readingDet.includes('review-backed') && readingDet.includes('rating-only'));
  assert.ok(animeDet.includes('conf90 ±') && animeDet.includes('LCB'));
  assert.ok(winterPage.includes('Live Pulse') && winterPage.includes('springAudit'));
});

test('v1.39.0 bumps service worker cache, slims OG/poster build scripts, and adds release post draft', () => {
  const sw = readFileSync('public/sw.js', 'utf8');
  const og = readFileSync('scripts/generate_og_cards.py', 'utf8');
  const opt = readFileSync('scripts/optimize_dist_posters.py', 'utf8');
  const post = readFileSync('docs/RELEASE_POST_V140.md', 'utf8');
  assert.ok(/animetop-v1\.\d+\.\d+/.test(sw) && sw.includes('./winter-2027.ics'));
  assert.ok((og.includes('(840, 441)') && og.includes('quality=48')) || (og.includes('(960, 504)') && og.includes('quality=52')));
  assert.ok(opt.includes('w320q72') && opt.includes('320'));
  assert.ok(post.includes('−17.8%') && post.includes('−32.2%') && post.includes('KEEP_BALANCED_50_50'));
});
