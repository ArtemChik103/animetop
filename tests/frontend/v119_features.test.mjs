import test from 'node:test';
import assert from 'node:assert/strict';
import { recommendReadingFromAnimeDna } from '../../src/utils/readingRecommender.js';

test('readingRecommender personalizes Reading picks from Anime DNA and filters unadapted', () => {
  const animePool = [
    { mal_id: '1', genres: ['Mystery', 'Psychological'], tags_top: ['Time Travel', 'Philosophy'] },
    { mal_id: '2', genres: ['Mystery', 'Sci-Fi'], tags_top: ['Time Travel'] },
    { mal_id: '3', genres: ['Psychological', 'Thriller'], tags_top: ['Mind Games'] },
  ];
  const watchlist = {
    1: { status: 'Completed', score: 9 },
    2: { status: 'Completed', score: 10 },
    3: { status: 'Completed', score: 8 },
  };
  const reading = [
    { id: 'r1', en: 'Action Fluff', reading_category: 'manga', genres: ['Action'], tags_top: ['Shounen'], cqi_rank: 8.6, anime_adaptation: null },
    { id: 'r2', en: 'Deep Mind Thriller', reading_category: 'web_novel', genres: ['Mystery', 'Psychological'], tags_top: ['Time Travel'], cqi_rank: 8.4, anime_adaptation: null },
    { id: 'r3', en: 'Adapted Mystery', reading_category: 'light_novel', genres: ['Mystery', 'Psychological'], tags_top: ['Time Travel'], cqi_rank: 8.7, anime_adaptation: { mal_id: '2', cqi_rank: 9.0 } },
  ];
  const all = recommendReadingFromAnimeDna(animePool, watchlist, reading, { unadaptedOnly: false, limit: 3 });
  assert.equal(all.personalized, true);
  assert.equal(all.matchedAnime, 3);
  assert.equal(all.items[0].id, 'r3');
  assert.equal(all.items[0]._watchedAdaptation, true);

  const unadapted = recommendReadingFromAnimeDna(animePool, watchlist, reading, { unadaptedOnly: true, limit: 3 });
  assert.equal(unadapted.items[0].id, 'r2');
  assert.ok(unadapted.items.every((x) => !x.anime_adaptation));
});
