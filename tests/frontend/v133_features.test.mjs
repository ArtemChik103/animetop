/** Deterministic tests for v1.33.0: unified RU/EN templates, DisagreementExplorer, /movers/ digest, Reading reaction weights & sort bias, honest absa_active_models, and CI sync. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.33.0 unifies RU/EN Methodology and Lab templates with anchors and DisagreementExplorer', () => {
  for (const [page, comp] of [
    ['src/pages/methodology.astro', 'MethodologyPage'],
    ['src/pages/ru/methodology.astro', 'MethodologyPage'],
    ['src/pages/lab.astro', 'LabPage'],
    ['src/pages/ru/lab.astro', 'LabPage'],
    ['src/pages/movers.astro', 'MoversPage'],
    ['src/pages/ru/movers.astro', 'MoversPage'],
  ]) {
    assert.match(fs.readFileSync(path.join(ROOT, page), 'utf-8'), new RegExp(comp), `${page} should wrap ${comp}`);
  }

  const mp =
    fs.readFileSync(path.join(ROOT, 'src/components/MethodologyPage.astro'), 'utf-8') +
    '\n' +
    fs.readFileSync(path.join(ROOT, 'src/components/MethodologyCharts.astro'), 'utf-8');
  for (const anchor of ['id="sort-bias"', 'id="bombing"', 'id="reactions"', 'id="funnel"', 'id="eb-survival"']) {
    assert.ok(mp.includes(anchor), `Missing ${anchor} in MethodologyPage/Charts`);
  }

  const lp = fs.readFileSync(path.join(ROOT, 'src/components/LabPage.astro'), 'utf-8');
  assert.match(lp, /DisagreementExplorer/);
  assert.match(lp, /reading_reaction_weights_report\.json/);
  assert.match(lp, /id="rank-trajectory"/);
  assert.match(lp, /RankTrajectoryChart/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src/components/RankTrajectoryChart.svelte'), 'utf-8'), /Rank Trajectory/);

  const modal = fs.readFileSync(path.join(ROOT, 'src/components/AnimeModal.svelte'), 'utf-8');
  assert.match(modal, /\/methodology\/#eb-survival/);
  assert.match(modal, /\/methodology\/#sort-bias/);
});

test('v1.33.0 adds /movers/ digest, API v1 mirrors, honest absa_active_models, and syncs refresh-data.yml', () => {
  assert.match(fs.readFileSync(path.join(ROOT, 'src/components/Navbar.svelte'), 'utf-8'), /\/movers\//);
  const sitemapSrc = fs.readFileSync(path.join(ROOT, 'src/pages/sitemap.xml.ts'), 'utf-8');
  assert.match(sitemapSrc, /\/movers\//);
  const astroCfg = fs.readFileSync(path.join(ROOT, 'astro.config.mjs'), 'utf-8') + '\n' + fs.readFileSync(path.join(ROOT, 'scripts/api_v1_manifest.mjs'), 'utf-8');
  assert.match(astroCfg, /reading-reaction-weights\.json/);
  assert.match(astroCfg, /reading-mal-sort-bias\.json/);

  const wf = fs.readFileSync(path.join(ROOT, '.github/workflows/refresh-data.yml'), 'utf-8');
  for (const sc of [
    'backfill_reading_mangadex_search.py',
    'build_reading_era_evolution.py',
    'audit_reading_reactions_and_bias.py',
  ]) {
    assert.ok(wf.includes(sc), `Missing ${sc} in refresh-data.yml`);
  }

  const gapAudit = fs.readFileSync(path.join(ROOT, 'scripts/run_reading_absa_gap_audit.py'), 'utf-8');
  assert.match(gapAudit, /absa_active_models/);
  assert.match(fs.readFileSync(path.join(ROOT, 'src/components/ReadingDetailPage.astro'), 'utf-8'), /absa_active_models/);

  const rxReport = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/reading_reaction_weights_report.json'), 'utf-8'));
  assert.ok(rxReport.n_titles_evaluated >= 300, `Expected >=300 Reading titles in reaction weights audit, got ${rxReport.n_titles_evaluated}`);
});
