/** Deterministic tests for v1.32.0: Reading Qwen<->Gemini MAE badge, /methodology/ SVG charts & global nav, /api/v1/ mirrors, notebook v1.32, and MangaDex backfill script. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.32.0 exposes per-title absa_disagreement on Reading Edition and renders MAE badge', () => {
  const cat = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_catalog.json'), 'utf-8'));
  const items = Array.isArray(cat) ? cat : (cat.items || []);
  const withMae = items.filter((it) => typeof it.absa_disagreement === 'number');
  assert.ok(withMae.length >= 400, `Expected >=400 Reading items with absa_disagreement, got ${withMae.length}`);

  for (const rel of ['src/pages/reading/[id].astro', 'src/pages/en/reading/[id].astro']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /absa_disagreement/);
    assert.match(txt, /Qwen↔Gemini MAE/);
  }
});

test('v1.32.0 wires /methodology/ globally, fixes /en/developers/, and ships inline SVG charts', () => {
  const navbar = fs.readFileSync(path.join(ROOT, 'src/components/Navbar.svelte'), 'utf-8');
  assert.match(navbar, /\/methodology\//);
  assert.match(navbar, /lang === 'en' \? '\/en' : ''\}\/developers\//);

  for (const rel of [
    'src/pages/reading.astro',
    'src/pages/en/reading.astro',
    'src/pages/winter-2027.astro',
    'src/pages/en/winter-2027.astro',
  ]) {
    assert.match(fs.readFileSync(path.join(ROOT, rel), 'utf-8'), /\/methodology\//, `Missing /methodology/ link in ${rel}`);
  }

  for (const rel of ['src/pages/methodology.astro', 'src/pages/en/methodology.astro']) {
    assert.match(fs.readFileSync(path.join(ROOT, rel), 'utf-8'), /MethodologyPage/);
  }
  const mp = fs.readFileSync(path.join(ROOT, 'src/components/MethodologyPage.astro'), 'utf-8');
  const svgCount = (mp.match(/<svg\b/g) || []).length;
  assert.ok(svgCount >= 2, `Expected >=2 inline SVG charts in MethodologyPage.astro, got ${svgCount}`);
  assert.match(mp, /sort=suggested/);
  assert.match(mp, /Student-t/);
  assert.match(mp, /Median/);
});

test('v1.32.0 mirrors bias & calibration reports in /api/v1/, updates notebook, and adds MangaDex search backfill', () => {
  const astroCfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8');
  assert.match(astroCfg, /mal-sort-bias\.json/);
  assert.match(astroCfg, /reading-absa-calibration\.json/);

  const nbRaw = fs.readFileSync(path.join(ROOT, 'notebooks/reproduce_honest_cqi.ipynb'), 'utf-8');
  const nb = JSON.parse(nbRaw);
  assert.match(nbRaw, /eb_log_members/);
  assert.match(nbRaw, /mal_sort_bias/);
  assert.match(nbRaw, /reading_absa_calibration/);
  const codeCells = nb.cells.filter((c) => c.cell_type === 'code');
  assert.ok(codeCells.length >= 8, `Expected >=8 code cells, got ${codeCells.length}`);
  for (const [i, c] of codeCells.entries()) {
    assert.ok((c.outputs || []).length > 0, `Code cell ${i} has no executed outputs`);
  }

  assert.ok(fs.existsSync(path.join(ROOT, 'scripts/backfill_reading_mangadex_search.py')));
});
