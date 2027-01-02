import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { filterAndSortGlobalCatalog } from '../../src/utils/globalCatalogFilter.js';

test('v1.81.0: v2-shadow catalog preview, AnimeDetail badge, Ext v2.29.0, and checkpoint chart script', () => {
  const sample = [
    { mal_id: '52299', en: 'Recent Hit', year: 2024, cqi_rank: 8.0, mal_score: 8.1, rev_adj: -0.2, genres: [] },
    { mal_id: '820', en: 'Classic', year: 1988, cqi_rank: 9.0, mal_score: 9.0, rev_adj: -0.2, genres: [] },
  ];
  const v1 = filterAndSortGlobalCatalog(sample, { v2ShadowMode: false });
  const v2 = filterAndSortGlobalCatalog(sample, { v2ShadowMode: true });
  const r1 = v1.find((x) => x.mal_id === '52299');
  const r2 = v2.find((x) => x.mal_id === '52299');
  const c2 = v2.find((x) => x.mal_id === '820');
  assert.equal(r1._cqiRank ?? r1.cqi_rank, 8.0);
  assert.equal(r2._cqiRank, 8.1);
  assert.equal(c2._cqiRank, 9.0);

  const gcv = fs.readFileSync('src/components/GlobalCatalogView.svelte', 'utf8') + '\n' + fs.readFileSync('src/components/GlobalCatalogFilterBar.svelte', 'utf8');
  assert.match(gcv, /v2-shadow: ON/);

  const adp = fs.readFileSync('src/components/AnimeDetailPage.astro', 'utf8');
  assert.match(adp, /showV2ShadowBadge/);

  const mf = JSON.parse(fs.readFileSync('extension/manifest.json', 'utf8'));
  const parts = mf.version.split('.').map(Number);
  assert.ok(parts[0] > 2 || (parts[0] === 2 && parts[1] >= 29), `Expected ext >= 2.29.0, got ${mf.version}`);
  const ext = fs.readFileSync('extension/content.js', 'utf8');
  assert.match(ext, /v2-shadow /);
  assert.doesNotMatch(ext, /innerHTML|outerHTML|insertAdjacentHTML/);

  assert.ok(fs.existsSync('scripts/build_winter_2027_checkpoint_chart.py'));
  assert.ok(fs.existsSync('scripts/fetch_mal_suggested_audit.py'));
});
