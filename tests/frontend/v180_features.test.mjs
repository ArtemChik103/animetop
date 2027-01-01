import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

test('v1.80.0: api_v1_manifest extraction, Story Chapter 05, async loader, and readiness guards', () => {
  const astroCfg = fs.readFileSync('astro.config.mjs', 'utf8');
  assert.ok(astroCfg.split('\n').length < 260, `Expected compact astro.config.mjs (<260 lines), got ${astroCfg.split('\n').length}`);
  assert.match(astroCfg, /buildApiV1Manifest/);

  const manifest = fs.readFileSync('scripts/api_v1_manifest.mjs', 'utf8');
  assert.match(manifest, /v180-audit-impact\.json/);
  assert.match(manifest, /export function buildApiV1Manifest/);

  const loader = fs.readFileSync('src/utils/appCollectionLoader.js', 'utf8');
  assert.match(loader, /export async function fetchLiteOrFullCollection/);
  assert.match(loader, /export async function fetchAnimeDetailJson/);

  const story = fs.readFileSync('src/components/StoryPage.astro', 'utf8');
  assert.match(story, /id="arc-summary"/);
  assert.match(story, /V2_SPEC_RFC\.md/);
  assert.match(story, /#v179-audits/);

  const v179Panel = fs.readFileSync('src/components/V179SciencePanel.astro', 'utf8');
  assert.match(v179Panel, /bt\.missing_bangumi_total/);

  const ready = fs.readFileSync('scripts/verify_winter_2027_readiness.py', 'utf8');
  assert.match(ready, /verify_repo_guards/);
  assert.match(ready, /sync_ext_offline_tables\.py/);
});
