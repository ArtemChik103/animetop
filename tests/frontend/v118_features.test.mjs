import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

test('v1.18 Winter 2027 v2_t0 frozen baseline and paired evaluator exist', () => {
  const v2t0Path = path.join(ROOT, 'data', 'winter_2027_predictions_v2_t0.json');
  assert.ok(fs.existsSync(v2t0Path), 'Missing frozen winter_2027_predictions_v2_t0.json');
  const v2t0 = JSON.parse(fs.readFileSync(v2t0Path, 'utf-8'));
  assert.ok(v2t0.sha256 && v2t0.sha256.length === 64);
  assert.ok(v2t0.predicted_titles >= 35);
});

test('v1.18 Reading Edition validation & EB vs Curator reports exist', () => {
  const rv = JSON.parse(fs.readFileSync(path.join(ROOT, 'public', 'data', 'reading_validation_report.json'), 'utf-8'));
  assert.ok(rv.total_titles >= 400);
  assert.ok(rv.adaptation_gap?.n_linked >= 100);
  const eb = JSON.parse(fs.readFileSync(path.join(ROOT, 'public', 'data', 'eb_vs_curator_report.json'), 'utf-8'));
  assert.ok(eb.overall_holdout?.n >= 1500);
  assert.equal(typeof eb.recommend_promote_v2, 'boolean');
});

test('v1.18 reading_lookup.json and extension v1.9.0 Reading card exist', () => {
  const rl = JSON.parse(fs.readFileSync(path.join(ROOT, 'public', 'data', 'reading_lookup.json'), 'utf-8'));
  assert.ok(Object.keys(rl.mal || {}).length >= 200);
  const contentJs = fs.readFileSync(path.join(ROOT, 'extension', 'content.js'), 'utf-8');
  assert.match(contentJs, /renderReadingCard/);
});
