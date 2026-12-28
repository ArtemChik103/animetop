import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('v1.40.0 ships interactive 3M ArbitrationExplorer and RankingSensitivityPanel on /lab/', () => {
  const arbList = JSON.parse(readFileSync('public/data/absa_arbitration_list.json', 'utf8'));
  const sens = JSON.parse(readFileSync('public/data/ranking_sensitivity_matrix.json', 'utf8'));
  assert.ok(arbList.length >= 300, 'Expected >=300 rows in absa_arbitration_list.json');
  assert.ok(sens.lenses.length === 6 && sens.matrix.length === 6);
  assert.ok(sens.lcb_most_penalized.length >= 5 && sens.lcb_most_promoted.length >= 5);

  const lab = readFileSync('src/components/LabPage.astro', 'utf8');
  assert.ok(lab.includes('ArbitrationExplorer') && lab.includes('RankingSensitivityPanel'));
  const arbComp = readFileSync('src/components/ArbitrationExplorer.svelte', 'utf8');
  assert.ok(arbComp.includes('arbitration-explorer') && arbComp.includes("winner !== 'all'"));
  const sensComp = readFileSync('src/components/RankingSensitivityPanel.svelte', 'utf8');
  assert.ok(sensComp.includes('ranking-sensitivity') && sensComp.includes('Spearman ρ'));
});

test('v1.40.0 adds 2026 Recap PNG, Winter 2027 RSS alerts, compact CSS classes, and Node 24 upload-artifact', () => {
  const exp = readFileSync('src/utils/exportCard.js', 'utf8');
  const dna = readFileSync('src/components/AnimeDnaPanel.svelte', 'utf8');
  const feed = readFileSync('src/pages/feed.xml.ts', 'utf8');
  const css = readFileSync('src/styles/global.css', 'utf8');
  const det = readFileSync('src/components/AnimeDetailPage.astro', 'utf8');
  const relWf = readFileSync('.github/workflows/release-extension.yml', 'utf8');
  assert.ok(exp.includes('downloadYearRecapPng'));
  assert.ok(dna.includes('2026 Recap PNG'));
  assert.ok(feed.includes('Winter 2027 Checkpoint DONE') && feed.includes('Winter 2027 Live Pulse'));
  assert.ok(css.includes('.ad-sim') && css.includes('.ad-plat') && det.includes('class="ad-sec"'));
  assert.ok(relWf.includes('actions/upload-artifact@v7'));
});
