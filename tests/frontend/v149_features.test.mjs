import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { mergeReadingText } from '../../src/utils/readingLiteLoader.js';

test('v1.49.0: reading_text sidecar merge, ZH chip, Lab within-title card, API mirror, CI hooks, AnimeDetailSections refactor', () => {
  const merged = mergeReadingText(
    [{ id: '30002', en: 'Berserk' }],
    { 30002: { w: 'Культовый эпос.', we: 'Cult dark fantasy epic.' } }
  );
  assert.equal(merged[0].why_loved, 'Культовый эпос.');
  assert.equal(merged[0].why_loved_en, 'Cult dark fantasy epic.');

  const rcv = fs.readFileSync('src/components/ReadingCatalogView.svelte', 'utf-8');
  assert.match(rcv, /loadReadingText/);
  assert.match(rcv, /ars === 'bgm'/);
  assert.match(rcv, />ZH</);

  const lab = fs.readFileSync('src/components/ReadingValidationLab.svelte', 'utf-8');
  assert.match(lab, /bangumi-zh-audit/);
  assert.match(lab, /within_title_shift_bgm_minus_mal_al/);

  const astroCfg = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  assert.match(astroCfg, /reading-bangumi-within-title\.json/);

  const wf = fs.readFileSync('.github/workflows/refresh-data.yml', 'utf-8');
  assert.match(wf, /run_reading_bangumi_absa\.py --audit-only/);
  assert.match(wf, /build_open_dataset_bundle\.py/);

  assert.ok(fs.existsSync('src/components/AnimeDetailSections.astro'));
  const adp = fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf-8');
  assert.match(adp, /AnimeDetailSections/);
});
