/** Deterministic tests for v1.27.0 catalog_text split, Friend DNA 2.0, panels, and reports. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { hydrateCatalogLite, mergeCatalogText } from '../../src/utils/catalogLite.js';
import {
  encodeDnaShareCode,
  decodeDnaShareCode,
  compareFriendDna,
} from '../../src/utils/profileBackup.js';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('mergeCatalogText expands prose and packed timelines into lite rows', () => {
  const rows = hydrateCatalogLite([{ id: 820, mal_id: 820, ct: 'h' }]);
  mergeCatalogText(rows, {
    820: { w: 'Эпос.', we: 'Epic.', tl: [2018, [8.9, 9.1]], tl_c: [5, 7] },
  });
  assert.equal(rows[0].why_loved, 'Эпос.');
  assert.equal(rows[0].why_loved_en, 'Epic.');
  assert.deepEqual(rows[0].tl, [[2018, 8.9], [2019, 9.1]]);
  assert.deepEqual(rows[0].tl_c, [5, 7]);
});

test('DNA v2 share code round-trip and compareFriendDna overlap', () => {
  const dna = { eastPct: 68, gemsPct: 40, topEra: '2010–16', topStudio: 'MADHOUSE' };
  const rDna = { topFormat: 'manga', avgAdaptDelta: -0.25 };
  const code = encodeDnaShareCode(dna, rDna, ['820', '1', '9253'], ['30002', '30001']);
  assert.ok(code.startsWith('AT2:'));
  const decoded = decodeDnaShareCode(code);
  assert.equal(decoded.ep, 68);
  const pool = [
    { mal_id: 820, en: 'LoGH', cqi_rank: 9.3, is_hidden_gem: true, east_z: 1.6, west_z: 0.7 },
    { mal_id: 1, en: 'Bebop', cqi_rank: 8.9, delta: 0.3, east_z: 0.8, west_z: 1.1 },
  ];
  const cmp = compareFriendDna(
    pool,
    new Set(['820', '1', '999']),
    new Set(['30002']),
    { eastPct: 55 },
    decoded
  );
  assert.equal(cmp.sharedCount, 2);
  assert.equal(cmp.sharedReadingCount, 1);
  assert.equal(cmp.overlapPct, 50);
  assert.equal(cmp.eastDiff, 13);
  assert.equal(cmp.sharedGems[0].en, 'LoGH');
  assert.ok(cmp.eastDisputes.length >= 1);
});

test('v1.27.0 science panels, Spring 2027 radar, and rehearsal test exist', () => {
  for (const rel of [
    'src/components/V127ScienceLab.svelte',
    'src/components/CohortAgingPanel.svelte',
    'src/components/ReadingAdaptationCohorts.svelte',
    'src/components/Spring2027RadarPanel.svelte',
    'scripts/build_v127_science_reports.py',
    'scripts/fetch_spring_2027_radar.py',
    'tests/test_winter_2027_rehearsal.py',
    'public/data/eb_diff_explorer.json',
    'public/data/review_bombing_stress.json',
    'public/data/cohort_aging_report.json',
    'public/data/reading_adaptation_cohorts.json',
    'public/data/spring_2027_radar.json',
  ]) {
    assert.ok(fs.existsSync(path.join(ROOT, rel)), `Missing ${rel}`);
  }
});
