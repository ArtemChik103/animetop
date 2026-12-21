/**
 * Shareable Taste Compatibility Link encoder/decoder.
 * Encodes a user's top rated anime (`mal_id:score` pairs, up to 25) into a compact URL hash
 * `#taste=820:10,4181:9,...` so two friends can compare tastes with zero backend.
 */

/**
 * @param {Record<string, { score?: number }>} entries
 * @returns {string}
 */
export function encodeTasteHash(entries) {
  if (!entries || typeof entries !== 'object') return '';
  const scored = Object.entries(entries)
    .filter(([k, v]) => /^\d+$/.test(k) && v && Number(v.score) >= 1 && Number(v.score) <= 10)
    .sort((a, b) => Number(b[1].score) - Number(a[1].score))
    .slice(0, 25);
  if (scored.length === 0) return '';
  return 'taste=' + scored.map(([id, v]) => `${id}:${Math.round(Number(v.score))}`).join(',');
}

/**
 * @param {string} hashStr
 * @returns {Array<{ malId: string, score: number }>}
 */
export function decodeTasteHash(hashStr) {
  if (!hashStr || typeof hashStr !== 'string') return [];
  const clean = hashStr.replace(/^#/, '');
  const m = clean.match(/(?:^|&)taste=([0-9:,]+)/);
  if (!m) return [];
  const out = [];
  for (const pair of m[1].split(',')) {
    const [id, sc] = pair.split(':');
    const score = Number(sc);
    if (id && /^\d+$/.test(id) && Number.isFinite(score) && score >= 1 && score <= 10) {
      out.push({ malId: id, score });
    }
  }
  return out;
}

/**
 * Compute compatibility % and shared gems / disputes between two rating maps.
 * @param {Array<{ malId: string, score: number }>} mine
 * @param {Array<{ malId: string, score: number }>} friend
 * @param {Array<any>} catalog
 */
export function computeTasteCompatibility(mine, friend, catalog = []) {
  const byId = new Map();
  for (const it of catalog) {
    if (it.mal_id) byId.set(String(it.mal_id), it);
    if (it.id) byId.set(String(it.id), it);
  }
  const fMap = new Map(friend.map((x) => [String(x.malId), Number(x.score)]));
  const overlap = [];
  for (const m of mine) {
    const fs = fMap.get(String(m.malId));
    if (fs != null) {
      const diff = Math.abs(m.score - fs);
      const item = byId.get(String(m.malId));
      overlap.push({
        malId: m.malId,
        en: item?.en || `MAL #${m.malId}`,
        myScore: m.score,
        friendScore: fs,
        diff,
        cqi: item?.cqi_rank ?? item?.cqi ?? null,
      });
    }
  }
  if (overlap.length === 0) {
    return { pct: null, overlapCount: 0, sharedGems: [], disputes: [] };
  }
  const avgDiff = overlap.reduce((a, b) => a + b.diff, 0) / overlap.length;
  const pct = Math.max(0, Math.min(100, Math.round((1 - avgDiff / 6) * 100)));
  const sharedGems = [...overlap]
    .filter((o) => o.myScore >= 8 && o.friendScore >= 8)
    .sort((a, b) => (b.myScore + b.friendScore) - (a.myScore + a.friendScore))
    .slice(0, 5);
  const disputes = [...overlap]
    .filter((o) => o.diff >= 2)
    .sort((a, b) => b.diff - a.diff)
    .slice(0, 5);
  return { pct, overlapCount: overlap.length, sharedGems, disputes };
}
