import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { FORMULA_SPECS_EN, FORMULA_TABS, MODULE_GRID_TABS_EN } from '../../src/data/formulaSpecs.js';

test('v1.44.0 provides full EN FormulaModal specs and removes Russian-only notice', () => {
  for (const tab of FORMULA_TABS) {
    assert.ok(tab.labelEn, `Missing labelEn on tab ${tab.id}`);
    const hasEn = Boolean(FORMULA_SPECS_EN[tab.id]) !== Boolean(MODULE_GRID_TABS_EN[tab.id]);
    assert.ok(hasEn, `Tab ${tab.id} must map cleanly to FORMULA_SPECS_EN or MODULE_GRID_TABS_EN`);
  }
  const fm = readFileSync('src/components/FormulaModal.svelte', 'utf8');
  assert.ok(!fm.includes('currently in Russian'));
  assert.ok(fm.includes('FORMULA_SPECS_EN'));
});

test('v1.44.0 wires pros_en/cons_en in ModalOverviewTab and ships llms.txt + publish pack', () => {
  const ov = readFileSync('src/components/modal/ModalOverviewTab.svelte', 'utf8');
  assert.ok(ov.includes('pros_en') && ov.includes('cons_en'));
  const pub = readFileSync('docs/PUBLISH_PACK_V144.md', 'utf8');
  assert.ok(pub.includes('05_oof_routing_tradeoff.png') && pub.includes('06_decade_inflation.png'));
  const llmsTs = readFileSync('src/pages/llms.txt.ts', 'utf8');
  assert.ok(llmsTs.includes('api/v1/summary.json') && llmsTs.includes('Zero synthetic'));
});
