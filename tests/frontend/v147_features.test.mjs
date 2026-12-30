import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.47.0: ModalOverviewTab drops static heavy JSON imports, Retro share PNG, Reading->Studio link, README.en.md, Ext v2.16.0', () => {
  const modal = fs.readFileSync('src/components/modal/ModalOverviewTab.svelte', 'utf-8');
  for (const heavy of ['pros_cons_en_cache.json', 'studio_adaptation_index.json', 'rating_decay_report.json', 'absa_arbitration_lookup.json']) {
    assert.ok(!modal.includes(heavy), `ModalOverviewTab must not statically import ${heavy}`);
  }
  assert.match(modal, /anime\.pros_en/);
  assert.match(modal, /anime\?\.decay_2_4y/);
  assert.match(modal, /anime\?\.studio_adapt/);
  assert.match(modal, /anime\?\.arb_3m/);

  const retro = fs.readFileSync('src/components/Retro2026Page.astro', 'utf-8');
  assert.match(retro, /Retro2026ShareBar/);
  assert.ok(fs.existsSync('src/components/Retro2026ShareBar.svelte'));

  const rd = fs.readFileSync('src/components/ReadingDetailPage.astro', 'utf-8');
  assert.match(rd, /#studio-adaptation-index/);

  assert.ok(fs.existsSync('README.en.md'));
  const ruReadme = fs.readFileSync('README.md', 'utf-8');
  assert.match(ruReadme, /README\.en\.md/);

  const lab = fs.readFileSync('src/components/LabPage.astro', 'utf-8');
  assert.match(lab, /LabResearchAccordions/);
  assert.ok(fs.existsSync('src/components/LabResearchAccordions.astro'));

  const ext = fs.readFileSync('extension/content.js', 'utf-8');
  const us = fs.readFileSync('extension/animetop-honest-cqi.user.js', 'utf-8');
  assert.match(ext, /row\.mc_en/);
  assert.match(us, /row\.mc_en/);
  assert.match(us, /@version\s+2\.(1[89]|[2-9]\d)\.\d+/);
});
