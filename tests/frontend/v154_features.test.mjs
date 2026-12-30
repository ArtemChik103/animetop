import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.54.0: Lab Bangumi +271 Impact panel, chart 10, gzipped Reading AniList reviews, enricher_post refactor, Winter 2027 runbook', () => {
  const lab = fs.readFileSync('src/components/ReadingValidationLab.svelte', 'utf-8');
  assert.match(lab, /bangumi-plus271-impact/);
  assert.match(lab, /reading-bangumi-impact\.json/);

  const lp = fs.readFileSync('src/components/LabPage.astro', 'utf-8');
  assert.match(lp, /reading_bangumi_impact_report\.json/);
  assert.match(lp, /\{bangumiImpact\}/);

  assert.ok(fs.existsSync('docs/release_v140/10_bangumi_plus271_impact.png'));
  assert.ok(fs.existsSync('docs/WINTER_2027_LAUNCH_RUNBOOK.md'));
  assert.ok(fs.existsSync('src/animetop/core/enricher_post.py'));
  assert.ok(fs.existsSync('data/reading_reviews_anilist.json.gz'));
  assert.ok(!fs.existsSync('data/reading_reviews_anilist.json'));
});
