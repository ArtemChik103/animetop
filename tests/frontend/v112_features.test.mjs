import test from 'node:test';
import assert from 'node:assert/strict';

import {
  getAspectScore,
  buildFiveDimProfile,
  cosine5D,
  computeSharedPicksFromLists,
} from '../../src/utils/sharedPicks.js';
import { isMvOrPromoShort, filterMoodPool } from '../../src/utils/moodFilter.js';
import {
  hasCustomWeights,
  computeCustomPresetScore,
} from '../../src/utils/customPreset.js';

test('sharedPicks: computes 5D taste overlap, disputes, and unwatched recommendations', () => {
  const catalog = [
    {
      mal_id: 1,
      en: 'Masterpiece Drama',
      cqi_rank: 9.2,
      aspects: { plot: 9.5, animation: 8.0, sound: 9.0, characters: 9.2, pacing: 8.5 },
    },
    {
      mal_id: 2,
      en: 'Controversial Show',
      cqi_rank: 7.4,
      aspects: { plot: 6.5, animation: 9.5, sound: 7.0, characters: 6.0, pacing: 7.2 },
    },
    {
      mal_id: 3,
      en: 'Unwatched Gem',
      cqi_rank: 8.9,
      aspects: { plot: 9.4, animation: 8.2, sound: 8.8, characters: 9.0, pacing: 8.4 },
    },
    {
      mal_id: 4,
      en: 'Unwatched Action Sakuga',
      cqi_rank: 7.5,
      aspects: { plot: 6.0, animation: 9.6, sound: 7.2, characters: 5.8, pacing: 8.8 },
    },
  ];

  const w1 = {
    entries: {
      1: { status: 'Completed', score: 10 },
      2: { status: 'Completed', score: 9 },
      3: { status: 'Plan to Watch', score: 0 },
    },
  };
  const w2 = {
    entries: {
      1: { status: 'Completed', score: 9 },
      2: { status: 'Completed', score: 4 },
    },
  };

  assert.equal(getAspectScore(catalog[0], 'plot'), 9.5);
  assert.equal(getAspectScore({ aspects: { plot: { score: 8.3 } } }, 'plot'), 8.3);

  const prof1 = buildFiveDimProfile(catalog, w1.entries);
  assert.equal(prof1.length, 5);
  assert.ok(cosine5D(prof1, catalog[2]) > 0.5);

  const res = computeSharedPicksFromLists(catalog, w1, w2, 5);
  assert.equal(res.overlapCount, 2);
  assert.equal(res.sharedFavs.length, 1);
  assert.equal(res.sharedFavs[0].it.mal_id, 1);
  assert.equal(res.disputes.length, 1);
  assert.equal(res.disputes[0].it.mal_id, 2);
  assert.equal(res.picks.length, 2);
  assert.equal(res.picks[0].it.mal_id, 3);
});

test('moodFilter: flags MVs/trailers/promo shorts while keeping real feature films', () => {
  assert.equal(isMvOrPromoShort({ mal_id: 55016, en: 'Idol', format_type: 'tv_series', episodes: 1 }), true);
  assert.equal(isMvOrPromoShort({ mal_id: 42984, en: 'GOTCHA!', format_type: 'music', episodes: 1 }), true);
  assert.equal(isMvOrPromoShort({ mal_id: 99999, en: 'Cool Game Official Trailer', format_type: 'tv_series', episodes: 1 }), true);
  assert.equal(isMvOrPromoShort({ mal_id: 99998, en: 'Heaven Official Blessing Short Film', format_type: 'special', episodes: 1 }), true);
  assert.equal(isMvOrPromoShort({ mal_id: 99997, en: 'Honkai: Star Rail Special', format_type: 'ona', episodes: 1 }), true);
  assert.equal(isMvOrPromoShort({ mal_id: 99996, en: 'Pure Song', format_type: 'tv_series', episodes: 1, genres: ['Music'] }), true);

  // Must NEVER flag genuine full-length films or normal series
  assert.equal(isMvOrPromoShort({ mal_id: 199, en: 'Spirited Away', format_type: 'movie', episodes: 1, genres: ['Adventure', 'Supernatural'] }), false);
  assert.equal(isMvOrPromoShort({ mal_id: 32, en: 'Neon Genesis Evangelion: The End of Evangelion', format_type: 'movie', episodes: 1 }), false);
  assert.equal(isMvOrPromoShort({ mal_id: 40664, en: 'Revue Starlight: The Movie', format_type: 'tv_series', episodes: 1, genres: ['Drama', 'Music'] }), false);
  assert.equal(isMvOrPromoShort({ mal_id: 820, en: 'Legend of the Galactic Heroes', format_type: 'ova', episodes: 110 }), false);

  const pool = [
    { mal_id: 199, en: 'Spirited Away', format_type: 'movie', year: 2001, cqi_rank: 9.0, tropes: ['coming_of_age'] },
    { mal_id: 55016, en: 'Idol', format_type: 'tv_series', episodes: 1, year: 2023, cqi_rank: 8.5, tropes: [] },
    { mal_id: 52991, en: 'Frieren', format_type: 'tv_series', episodes: 28, year: 2023, cqi_rank: 9.1, tropes: ['iyashikei_comfort'] },
  ];
  const filtered = filterMoodPool(pool, { hideMvShorts: true, minCqi: true });
  assert.deepEqual(filtered.map((x) => x.mal_id), [199, 52991]);
  const classicOnly = filterMoodPool(pool, { era: 'classic', format: 'movie' });
  assert.deepEqual(classicOnly.map((x) => x.mal_id), [199]);
});

test('customPreset: detects non-default weights and shifts scores without mutating baseline', () => {
  assert.equal(hasCustomWeights(null), false);
  assert.equal(hasCustomWeights({ wRev: 1, wCur: 1, wSeq: 1 }), false);
  assert.equal(hasCustomWeights({ wRev: 1.5, wCur: 1, wSeq: 1 }), true);

  const item = {
    cqi: 8.2,
    cqi_rank: 8.15,
    mal_score: 7.9,
    rev_adj: 0.25,
    curatorial_adj: 0.15,
    sequel_info: { discount: 0.1 },
  };
  const same = computeCustomPresetScore(item, { wRev: 1, wCur: 1, wSeq: 1 }, 'curator');
  assert.equal(same.cqi, 8.2);
  assert.equal(same.cqi_rank, 8.15);

  const boosted = computeCustomPresetScore(item, { wRev: 2.0, wCur: 1.0, wSeq: 0.0 }, 'curator');
  assert.ok(boosted.cqi > item.cqi + 0.3);
  assert.ok(boosted.cqi_rank > item.cqi_rank + 0.3);

  const hof = computeCustomPresetScore(item, { wRev: 1.0, wCur: 1.5, wSeq: 1.0 }, 'hall_of_fame');
  assert.equal(hof.cqi, 8.05); // curAdj removed in HoF cap=0
});
