import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { encodeTasteHash, decodeTasteHash, computeTasteCompatibility } from '../../src/utils/tasteShare.js';
import { tr, I18N } from '../../src/utils/i18n.js';

test('tasteShare encodes, decodes, and computes compatibility cleanly', () => {
  const hash = encodeTasteHash({
    '820': { score: 10 },
    '4181': { score: 9 },
    '9253': { score: 7 },
    'invalid': { score: 10 },
  });
  assert.ok(hash.startsWith('taste='));
  const decoded = decodeTasteHash(`#${hash}`);
  assert.equal(decoded.length, 3);
  assert.equal(decoded[0].malId, '820');
  assert.equal(decoded[0].score, 10);

  const match = computeTasteCompatibility(
    decoded,
    [
      { malId: '820', score: 10 },
      { malId: '4181', score: 9 },
      { malId: '9253', score: 10 },
    ],
    [
      { mal_id: 820, en: 'LoGH' },
      { mal_id: 4181, en: 'Clannad: AS' },
      { mal_id: 9253, en: 'Steins;Gate' },
    ]
  );
  assert.equal(match.overlapCount, 3);
  assert.equal(match.pct, 83);
  assert.equal(match.sharedGems.length, 2);
  assert.equal(match.disputes.length, 1);
  assert.equal(match.disputes[0].malId, '9253');
});

test('i18n dictionary covers identical keys for RU and EN', () => {
  const ruKeys = Object.keys(I18N.ru).sort();
  const enKeys = Object.keys(I18N.en).sort();
  assert.deepEqual(enKeys, ruKeys);
  assert.equal(tr('en', 'franchises'), 'Franchises');
  assert.equal(tr('ru', 'franchises'), 'Франшизы');
});

test('MV3 browser extension manifest is valid and all referenced files exist', () => {
  const extDir = path.resolve('extension');
  const manifest = JSON.parse(fs.readFileSync(path.join(extDir, 'manifest.json'), 'utf-8'));
  assert.equal(manifest.manifest_version, 3);
  assert.ok(manifest.background?.service_worker);
  assert.ok(fs.existsSync(path.join(extDir, manifest.background.service_worker)));
  assert.ok(fs.existsSync(path.join(extDir, manifest.action.default_popup)));
  for (const iconRel of Object.values(manifest.icons || {})) {
    assert.ok(fs.existsSync(path.join(extDir, String(iconRel))), `Missing icon: ${iconRel}`);
  }
  for (const cs of manifest.content_scripts || []) {
    for (const jsRel of cs.js || []) {
      assert.ok(fs.existsSync(path.join(extDir, jsRel)), `Missing content script: ${jsRel}`);
    }
  }
  // Never request <all_urls>
  assert.ok(!(manifest.host_permissions || []).includes('<all_urls>'));
});
