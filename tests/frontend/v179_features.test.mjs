import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { getEasternCombo } from '../../src/utils/easternCombo.js';

test('v1.79.0: easternCombo helper, /lab/#v179-audits, DuckDB presets, refactors & Ext v2.28.0', () => {
  const fz = getEasternCombo({ mal_id: '11741', cultural: { observed_platforms: ['mal', 'anilist'] } });
  assert.equal(fz.isVerifiedMerged, true);
  assert.equal(fz.isWestOnly, true);
  assert.equal(fz.combo, 'WEST_ONLY');

  const full = getEasternCombo({ mal_id: '9253', cultural: { observed_platforms: ['mal', 'anilist', 'bangumi', 'filmarks', 'anidb'] } });
  assert.equal(full.combo, 'BGM+FM+ADB');
  assert.equal(full.hasBangumi, true);

  const lab = fs.readFileSync('src/components/LabPage.astro', 'utf8');
  assert.match(lab, /V179SciencePanel/);
  assert.match(lab, /id="v179-audits"/);

  const detail = fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf8');
  assert.match(detail, /getEasternCombo/);

  const presets = fs.readFileSync('src/utils/duckDbPresets.js', 'utf8');
  for (const id of ['platform_composition', 'studio_olm_vs_tms', 'v2_shadow_top_movers']) {
    assert.ok(presets.includes(`id: '${id}'`), `Missing DuckDB preset ${id}`);
  }

  const exp = fs.readFileSync('src/utils/exportCard.js', 'utf8');
  assert.match(exp, /exportListCards\.js/);

  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf8'));
  const parts = mf.version.split('.').map(Number);
  assert.ok(parts[0] > 2 || (parts[0] === 2 && parts[1] >= 28), `Expected ext >= 2.28.0, got ${mf.version}`);
  const ext = fs.readFileSync('extension/content.js', 'utf8');
  assert.match(ext, /Merged BGM/);
  assert.doesNotMatch(ext, /innerHTML|outerHTML|insertAdjacentHTML/);
});
