/** Deterministic tests for v1.30.0 audits, modal EN parity, slim catalog_lite, reading_lookup v2, and Ext v2.8.0. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { hydrateLiteRow, mergeCatalogText } from '../../src/utils/catalogLite.js';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.30.0 hydrates primary_genre, ru fallback, and lazy similar_to from catalog_text', () => {
  const row = hydrateLiteRow({ id: 1, mal_id: 1, en: 'Alpha', genres: ['Sci-Fi', 'Drama'], ct: 'h', ft: 'tv' });
  assert.equal(row.primary_genre, 'Sci-Fi');
  assert.equal(row.ru, 'Alpha');
  mergeCatalogText([row], { '1': { w: 'ru', we: 'en', m: ['Beta', 'Gamma'] } });
  assert.deepEqual(row.similar_to, ['Beta', 'Gamma']);
});

test('v1.30.0 ships Reading affine CV, MAL sort bias audit, Reading health matrix, and live EB k_sweep', () => {
  const rAff = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_absa_calibration_report.json'), 'utf-8'));
  assert.ok(rAff.n_paired_titles >= 400);
  assert.ok(rAff.oof_mae.raw > 0 && rAff.oof_mae.affine > 0);

  const mBias = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/mal_sort_bias_report.json'), 'utf-8'));
  assert.ok(mBias.n_paired_capped_titles >= 800);
  assert.ok(mBias.std_reduction_pct < 0);
  assert.ok(mBias.spotlight_examples.length >= 3);

  const hm = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/data_health_matrix.json'), 'utf-8'));
  assert.equal(hm.reading_rows.length, 5);

  const eb = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/eb_diff_explorer.json'), 'utf-8'));
  assert.ok(Array.isArray(eb.k_sweep) && eb.k_sweep.length >= 7);

  const rl = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_lookup.json'), 'utf-8'));
  assert.equal(rl.v, 2);
  assert.ok(Array.isArray(rl.items) && rl.items.length >= 900);
  assert.ok(rl.items.some((x) => x.rx && x.rx.o > 0));
  assert.equal(typeof Object.values(rl.mal)[0], 'number');
});

test('v1.30.0 modal tabs accept lang prop, qwen-only flag exists, and Ext v2.8.0 renders Reading RX', () => {
  for (const rel of [
    'src/components/modal/ModalAspectsTab.svelte',
    'src/components/modal/ModalMetrologyTab.svelte',
    'src/components/modal/ModalConsensusTab.svelte',
    'src/components/modal/ModalCulturalTab.svelte',
  ]) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /\blang\s*=\s*'(?:en|ru)'/);
  }
  const rAbsa = fs.readFileSync(path.join(ROOT, 'scripts/build_reading_absa_cache.py'), 'utf-8');
  assert.match(rAbsa, /--qwen-only/);
  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /resolveReadingRow/);
    assert.match(txt, /row\.rx/);
  }
  const zips = fs.readdirSync(ROOT).filter((n) => n.endsWith('.zip')).sort();
  if (zips.length > 0) {
    const ver = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension', 'manifest.json'), 'utf-8')).version;
    assert.deepEqual(zips, [`animetop-extension-firefox-v${ver}.zip`, `animetop-extension-v${ver}.zip`]);
  }
});
