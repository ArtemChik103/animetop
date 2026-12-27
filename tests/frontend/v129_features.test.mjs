/** Deterministic tests for v1.29.0 parity, CI hygiene, 5-Year Survival transparency, and Extension v2.7.0. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.29.0 modal & Reading pages render MAL reactions, EB w_rev, and Qwen↔Gemini agreement', () => {
  const modal = fs.readFileSync(path.join(ROOT, 'src/components/AnimeModal.svelte'), 'utf-8');
  assert.match(modal, /rev_shrink_w/);
  assert.match(modal, /absa_disagreement/);

  const overview = fs.readFileSync(path.join(ROOT, 'src/components/modal/ModalOverviewTab.svelte'), 'utf-8');
  assert.match(overview, /absa_disagreement/);

  const metrology = fs.readFileSync(path.join(ROOT, 'src/components/modal/ModalMetrologyTab.svelte'), 'utf-8');
  assert.match(metrology, /mal_reactions/);

  for (const rel of ['src/pages/reading/[id].astro', 'src/pages/en/reading/[id].astro']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /mal_reactions/);
    assert.match(txt, /absa_models \|\| \[\]\)\.length >= 2/);
  }
});

test('v1.29.0 CI hygiene, PR Winter 2027 summary, strategy-proof reaction parity, and clean zip root', () => {
  const reqs = fs.readFileSync(path.join(ROOT, 'requirements.txt'), 'utf-8');
  assert.match(reqs, /requests>=/);

  const refresh = fs.readFileSync(path.join(ROOT, '.github/workflows/refresh-data.yml'), 'utf-8');
  assert.match(refresh, /fetch_mal_manga_reviews_direct\.py/);

  const prSum = fs.readFileSync(path.join(ROOT, 'scripts/generate_pr_summary.py'), 'utf-8');
  assert.match(prSum, /Winter 2027 Pre-Registered Tracker/);

  const spa = fs.readFileSync(path.join(ROOT, 'src/animetop/core/strategy_proof_aggregation.py'), 'utf-8');
  assert.match(spa, /effective_reaction_helpful_count/);

  const zips = fs.readdirSync(ROOT).filter((n) => n.endsWith('.zip')).sort();
  if (zips.length > 0) {
    assert.deepEqual(zips, ['animetop-extension-firefox-v2.9.0.zip', 'animetop-extension-v2.9.0.zip']);
  }
});

test('v1.29.0 extension & userscript surface EB w_rev and compact MAL reactions', () => {
  for (const rel of ['extension/content.js', 'extension/animetop-honest-cqi.user.js']) {
    const txt = fs.readFileSync(path.join(ROOT, rel), 'utf-8');
    assert.match(txt, /rev_shrink_w/);
    assert.match(txt, /mal_reactions/);
    assert.match(txt, /RX \$\{ovTxt\}/);
  }
});
