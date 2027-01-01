import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.48.0: ReadingDetailPage shows Bangumi ZH badge, API mirrors v1.48 reports, Zenodo + HF card + refreshed shots', () => {
  const rd = fs.readFileSync('src/components/ReadingDetailPage.astro', 'utf-8');
  assert.match(rd, /absa_review_source/);
  assert.match(rd, /Bangumi comments/);

  const astroCfg = fs.readFileSync('astro.config.mjs', 'utf-8') + '\n' + fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf-8');
  assert.match(astroCfg, /adaptation-2027-eval\.json/);
  assert.match(astroCfg, /reading-bangumi-absa-audit\.json/);

  const wf = fs.readFileSync('.github/workflows/refresh-data.yml', 'utf-8');
  assert.match(wf, /evaluate_adaptation_2027_predictions\.py/);

  assert.ok(fs.existsSync('.zenodo.json'));
  const bundleScript = fs.readFileSync('scripts/build_open_dataset_bundle.py', 'utf-8');
  assert.match(bundleScript, /configs:/);
  assert.match(bundleScript, /reading\.parquet/);

  const manifest = JSON.parse(fs.readFileSync('docs/store/manifest.json', 'utf-8'));
  assert.ok(manifest.screenshots.includes('05_tierlist_maker.png'));
  assert.ok(manifest.screenshots.includes('06_5d_similarity_graph.png'));
});
