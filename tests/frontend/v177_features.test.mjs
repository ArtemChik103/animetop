import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

test('v1.77 extracted helpers, Story age curve, Remake explorer, /dna/ MAL audit & Ext v2.27.0', () => {
  const pkgExport = fs.readFileSync('src/utils/exportCard.js', 'utf8');
  assert.match(pkgExport, /downloadPlanToWatchXml/);
  assert.match(pkgExport, /downloadShelfAuditCardPng/);
  assert.ok(fs.existsSync('src/utils/malXmlExport.js'));
  assert.ok(fs.existsSync('src/utils/shelfAuditCard.js'));
  assert.ok(fs.existsSync('src/utils/clientActionHelpers.js'));

  const story = fs.readFileSync('src/components/StoryPage.astro', 'utf8');
  assert.match(story, /RevAdjAgeCurveChart/);
  assert.ok(fs.existsSync('src/components/RevAdjAgeCurveChart.svelte'));

  const v176 = fs.readFileSync('src/components/V176SciencePanel.astro', 'utf8');
  assert.match(v176, /RemakeSequelExplorer/);
  assert.ok(fs.existsSync('src/components/RemakeSequelExplorer.svelte'));

  const lab = fs.readFileSync('src/components/LabPage.astro', 'utf8');
  assert.match(lab, /V177SciencePanel/);
  assert.match(lab, /id="v177-audits"/);

  const dnaHub = fs.readFileSync('src/components/AnimeDnaHub.svelte', 'utf8');
  assert.match(dnaHub, /MalShelfAuditCard/);
  assert.ok(fs.existsSync('src/components/MalShelfAuditCard.svelte'));

  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf8'));
  const parts = mf.version.split('.').map(Number);
  assert.ok(parts[0] > 2 || (parts[0] === 2 && parts[1] >= 27), `Expected ext >= 2.27.0, got ${mf.version}`);
  const extContent = fs.readFileSync('extension/content.js', 'utf8');
  assert.match(extContent, /REMAKE_INDEX/);
  assert.match(extContent, /DEC_MEANS/);
  assert.doesNotMatch(extContent, /innerHTML|outerHTML|insertAdjacentHTML/);
});
