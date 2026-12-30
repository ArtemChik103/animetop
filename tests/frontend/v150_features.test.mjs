import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { hydrateLiteRow } from '../../src/utils/catalogLite.js';

test('v1.50.0: catalogLite reconstructs default poster, Extension v2.17 shows ZH +0.584, ReadingDetailPage shows aligned tooltip', () => {
  const row = hydrateLiteRow({ id: 820, mal_id: 820, en: 'LoGH' });
  assert.equal(row.poster, '/posters/820.webp');

  const customRow = hydrateLiteRow({ id: 99, mal_id: 99, poster: '/posters/99.jpg' });
  assert.equal(customRow.poster, '/posters/99.jpg');

  const extJs = fs.readFileSync('extension/content.js', 'utf-8');
  assert.match(extJs, /row\.ars === 'bgm'/);
  assert.match(extJs, /ZH \+0\.5(55|84)/);

  const rd = fs.readFileSync('src/components/ReadingDetailPage.astro', 'utf-8');
  assert.match(rd, /bangumi_shift_applied/);

  const lab = fs.readFileSync('src/components/ReadingValidationLab.svelte', 'utf-8');
  assert.match(lab, /bangumiAlignment/);
  assert.match(lab, /aspects_aligned/);

  assert.ok(fs.existsSync('docs/ZENODO_HF_CHECKLIST.md'));
});
