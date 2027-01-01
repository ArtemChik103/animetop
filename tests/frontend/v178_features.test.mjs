import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

test('v1.78.0: v2.0 RFC panel, V2ShadowDiffExplorer, synced ext markers & DEC/REMAKE match live JSON', () => {
  const lab = fs.readFileSync('src/components/LabPage.astro', 'utf8');
  assert.match(lab, /V178SciencePanel/);
  assert.match(lab, /id="v2-rfc"/);
  assert.ok(fs.existsSync('src/components/V2ShadowDiffExplorer.svelte'));
  assert.ok(fs.existsSync('docs/V2_SPEC_RFC.md'));

  const ext = fs.readFileSync('extension/content.js', 'utf8');
  assert.match(ext, /BEGIN_SYNCED_DEC_MEANS/);
  assert.match(ext, /BEGIN_SYNCED_REMAKE_INDEX/);
  assert.doesNotMatch(ext, /innerHTML|outerHTML|insertAdjacentHTML/);

  const dec = JSON.parse(fs.readFileSync('public/data/decade_inflation_report.json', 'utf8'));
  for (const r of dec.rows) {
    const yr = String(r.decade).replace('s', '');
    assert.ok(ext.includes(`${yr}: ${Number(r.mal_mean).toFixed(3)}`), `Missing synced DEC_MEANS ${yr}`);
  }
  const rm = JSON.parse(fs.readFileSync('public/data/remake_comparison_audit.json', 'utf8'));
  for (const p of rm.pairs) {
    assert.ok(ext.includes(`'${p.orig_id}': ['${p.remake_id}'`), `Missing synced REMAKE_INDEX pair ${p.orig_id}->${p.remake_id}`);
  }
});
