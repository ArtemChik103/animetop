import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.46.0: 2-4Y decay & Studio Adaptation wired in detail/modal/ext, sitemap + tag E2E', () => {
  const ad =
    fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf-8') +
    '\n' +
    fs.readFileSync('src/utils/animeDetailData.ts', 'utf-8');
  assert.match(ad, /rating_decay_report\.json/);
  assert.match(ad, /studio_adaptation_index\.json/);

  const mo = fs.readFileSync('src/components/modal/ModalOverviewTab.svelte', 'utf-8');
  const astroCfg = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  assert.match(mo, /decay_2_4y/);
  assert.match(mo, /studio_adapt/);
  assert.match(astroCfg, /rating_decay_report\.json/);
  assert.match(astroCfg, /studio_adaptation_index\.json/);

  const ext = fs.readFileSync('extension/content.js', 'utf-8');
  assert.match(ext, /cachedDecayLookup/);
  assert.match(ext, /main_complaint_en/);

  const e2eWf = fs.readFileSync('.github/workflows/e2e.yml', 'utf-8');
  assert.match(e2eWf, /tags:/);
  assert.match(e2eWf, /v\*/);

  const a11y = fs.readFileSync('scripts/audit_a11y.py', 'utf-8');
  assert.match(a11y, /\/retro-2026\//);
  assert.match(a11y, /\/ru\/retro-2026\//);

  const retro = fs.readFileSync('src/components/Retro2026Page.astro', 'utf-8');
  assert.match(retro, /\/og\/retro-2026\.jpg/);
});
