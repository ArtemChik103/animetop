import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.51.0: Release Open Dataset workflow, Kruskal-Wallis in Lab UI, retro-2026-final API mirror', () => {
  const wf = fs.readFileSync('.github/workflows/release-dataset.yml', 'utf-8');
  assert.match(wf, /animetop-dataset-\$\{REL_TAG\}\.tar\.gz/);
  assert.match(wf, /gh release upload/);

  const lab = fs.readFileSync('src/components/ReadingValidationLab.svelte', 'utf-8');
  assert.match(lab, /kruskal_wallis_by_category/);
  assert.match(lab, /Kruskal–Wallis/);

  const astroCfg = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  assert.match(astroCfg, /retro-2026-final\.json/);

  const bundle = fs.readFileSync('scripts/build_open_dataset_bundle.py', 'utf-8');
  assert.match(bundle, /retro_2026_final_snapshot\.json/);
});
