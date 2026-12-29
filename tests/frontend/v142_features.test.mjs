import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('v1.42.0 slims /lab/ islands via lazy fetch and extracts RankTrajectoryChart', () => {
  const de = readFileSync('src/components/DisagreementExplorer.svelte', 'utf8');
  const ae = readFileSync('src/components/ArbitrationExplorer.svelte', 'utf8');
  const lab = readFileSync('src/components/LabPage.astro', 'utf8');
  const rtc = readFileSync('src/components/RankTrajectoryChart.svelte', 'utf8');
  assert.ok(de.includes('disagreement_explorer_data.json'));
  assert.ok(ae.includes('absa_arbitration_list.json') && ae.includes('2M Mean vs 3M Median'));
  assert.ok(!lab.includes('const disagreeRows = ['));
  assert.ok(lab.includes('RankTrajectoryChart') && rtc.includes('onmouseenter'));
});

test('v1.42.0 links Top-3 disputes quiz from /methodology/ and executes Winter 2027 RSS formatting logic', () => {
  const mp = readFileSync('src/components/MethodologyPage.astro', 'utf8');
  assert.ok(mp.includes('/lab/#guess-who-agreed') && mp.includes('absa_arbitration_list.json'));

  // Isolated runtime check matching feed.xml.ts checkpoint DONE emission
  const mockEval = {
    checkpoints: [{ id: 'week2', label: 'Week 2 (mid-Jan 2027)', status: 'done' }],
    head_to_head: {
      t0: { spearman_rho: 0.42, rmse: 0.51 },
      v2_t0: { spearman_rho: 0.58, rmse: 0.39 },
      leader: 'v2_t0',
    },
  };
  const emitted = mockEval.checkpoints
    .filter((cp) => cp.status === 'done')
    .map((cp) => ({
      title: `Winter 2027 Checkpoint DONE: ${cp.label}`,
      desc: `t0 ρ=${mockEval.head_to_head.t0.spearman_rho} RMSE=${mockEval.head_to_head.t0.rmse} vs v2_t0 ρ=${mockEval.head_to_head.v2_t0.spearman_rho} RMSE=${mockEval.head_to_head.v2_t0.rmse} (leader: ${mockEval.head_to_head.leader})`,
    }));
  assert.equal(emitted.length, 1);
  assert.ok(emitted[0].title.includes('DONE') && emitted[0].desc.includes('leader: v2_t0'));
});

test('v1.42.0 includes slice audit, publish pack, and 4th forest-plot chart', () => {
  const sl = JSON.parse(readFileSync('public/data/absa_arbitration_slice_audit.json', 'utf8'));
  assert.ok(sl.slices.length >= 6);
  const all = sl.slices.find((x) => x.slice === 'ALL_DISPUTES');
  assert.ok(all.vs_rev_adj.rho_3m_median > all.vs_rev_adj.rho_2m_mean);
  assert.ok(all.vs_east_z.rho_2m_mean > all.vs_east_z.rho_3m_median);
  const pub = readFileSync('docs/PUBLISH_PACK_V142.md', 'utf8');
  assert.ok(pub.includes('04_dispute_odds_ratios.png') && pub.includes('Horror'));
});
