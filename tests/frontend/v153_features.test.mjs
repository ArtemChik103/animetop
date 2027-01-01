import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.53.0: Ext v2.18.0 ZH +0.555, CI workflow sync, reading-bangumi-impact API mirror, animeDetailData refactor', () => {
  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf-8'));
  assert.match(mf.version, /^2\.(1[89]|[2-9]\d)\.\d+$/);

  const extJs = fs.readFileSync('extension/content.js', 'utf-8');
  assert.match(extJs, /ZH \+0\.555/);
  assert.match(extJs, /KW p=0\.714/);

  const popup = fs.readFileSync('extension/popup/popup.html', 'utf-8');
  assert.match(popup, /v2\.(1[89]|[2-9]\d)/);
  assert.match(popup, /YEAR_2026_SUMMARY\.md/);

  const wf = fs.readFileSync('.github/workflows/refresh-data.yml', 'utf-8');
  assert.match(wf, /merge_reading_bangumi_scores\.py/);
  assert.match(wf, /freeze_retro_2026_final\.py/);
  assert.match(wf, /build_year_2026_summary\.py/);

  const astroCfg = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  assert.match(astroCfg, /reading-bangumi-impact\.json/);

  const adp = fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf-8');
  assert.match(adp, /animeDetailData/);
  assert.ok(fs.existsSync('src/utils/animeDetailData.ts'));
});
