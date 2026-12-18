import test from 'node:test';
import assert from 'node:assert/strict';
import { parseMalXmlExport, parseQuickIds, computePresetAlignment } from '../../src/utils/watchlist.js';

test('parseMalXmlExport extracts anime entries cleanly without browser DOMParser', () => {
  const sample = `<?xml version="1.0" encoding="UTF-8" ?>
  <myanimelist>
    <anime>
      <series_animedb_id>5114</series_animedb_id>
      <series_title><![CDATA[Fullmetal Alchemist: Brotherhood]]></series_title>
      <my_score>9</my_score>
      <my_status>Completed</my_status>
    </anime>
    <anime>
      <series_animedb_id>820</series_animedb_id>
      <series_title>Legend of the Galactic Heroes</series_title>
      <my_score>10</my_score>
      <my_status>Completed</my_status>
    </anime>
    <anime>
      <series_animedb_id>9253</series_animedb_id>
      <series_title>Steins;Gate</series_title>
      <my_score>0</my_score>
      <my_status>Plan to Watch</my_status>
    </anime>
  </myanimelist>`;
  const parsed = parseMalXmlExport(sample);
  assert.equal(parsed.count, 3);
  assert.equal(parsed.entries['5114'].score, 9);
  assert.equal(parsed.entries['820'].score, 10);
  assert.equal(parsed.entries['9253'].status, 'Plan to Watch');
});

test('parseQuickIds handles comma-separated and JSON lists', () => {
  assert.equal(parseQuickIds('5114, 9253 820').count, 3);
  assert.equal(parseQuickIds('[5114, {"mal_id": 820, "score": 10}]').entries['820'].score, 10);
});

test('computePresetAlignment ranks matching preset first', () => {
  const list = [
    { id: 1, mal_id: 1, mal_score: 7.0, cqi_rank: 9.0, preset_scores: { curator: { cqi_rank: 9.0 }, critics: { cqi_rank: 9.2 }, hall_of_fame: { cqi_rank: 7.1 } } },
    { id: 2, mal_id: 2, mal_score: 8.5, cqi_rank: 8.0, preset_scores: { curator: { cqi_rank: 8.0 }, critics: { cqi_rank: 7.8 }, hall_of_fame: { cqi_rank: 8.4 } } },
    { id: 3, mal_id: 3, mal_score: 9.2, cqi_rank: 7.0, preset_scores: { curator: { cqi_rank: 7.0 }, critics: { cqi_rank: 6.8 }, hall_of_fame: { cqi_rank: 9.1 } } },
  ];
  const entries = {
    '1': { status: 'Completed', score: 10 },
    '2': { status: 'Completed', score: 8 },
    '3': { status: 'Completed', score: 6 },
  };
  const res = computePresetAlignment(list, entries);
  assert.equal(res.matchedRated, 3);
  assert.equal(res.matchedWatched, 3);
  assert.ok(res.alignments[0].corr > 0.99);
});
