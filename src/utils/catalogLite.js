/**
 * Backward-compatible hydrator for compact catalog_lite.json rows (v1.22.0).
 * Expands short wire keys (ps, pv, ct, ft, cultural_lite.zs, tl) back to the
 * canonical shape expected by Svelte components and utility helpers.
 */

/** @type {Record<string, string>} */
const TIER_MAP = { h: 'high', m: 'medium', l: 'low' };
/** @type {Record<string, string>} */
const Z_MAP = { m: 'mal', al: 'anilist', b: 'bangumi', a: 'anidb', f: 'filmarks' };
/** @type {Record<string, string>} */
const PV_MAP = { b: 'bangumi', a: 'anidb', f: 'filmarks' };
/** @type {Record<string, string>} */
const FMT_MAP = {
  tv: 'tv_series',
  mv: 'movie_special',
  ov: 'ova',
  on: 'ona',
  sp: 'special',
};

/** @param {any} row */
export function hydrateLiteRow(row) {
  if (!row || typeof row !== 'object') return row;
  if (row.ps && !row.preset_scores) {
    /** @type {Record<string, any>} */
    const ps = {};
    for (const [k, arr] of Object.entries(row.ps)) {
      if (Array.isArray(arr)) {
        /** @type {Record<string, any>} */
        const ent = { cqi_rank: arr[0], delta: arr[1] };
        if (arr.length >= 3 && arr[2] !== null && arr[2] !== undefined) ent.cqi = arr[2];
        ps[k] = ent;
      } else {
        ps[k] = arr;
      }
    }
    row.preset_scores = ps;
  }
  if (row.ct && !row.confidence_tier) {
    row.confidence_tier = TIER_MAP[row.ct] || row.ct;
  }
  if (row.ft && !row.format_type) {
    row.format_type = FMT_MAP[row.ft] || row.ft;
  }
  if (!row.primary_genre && Array.isArray(row.genres) && row.genres.length > 0) {
    row.primary_genre = row.genres[0];
  }
  if (!row.ru && row.en) {
    row.ru = row.en;
  }
  if (!row.poster && (row.mal_id || row.id)) {
    row.poster = `/posters/${row.mal_id || row.id}.webp`;
  }
  if (row.pv && !row.platform_votes) {
    /** @type {Record<string, number>} */
    const pv = {};
    for (const [k, v] of Object.entries(row.pv)) {
      pv[PV_MAP[k] || k] = Number(v);
    }
    row.platform_votes = pv;
  }
  if (row.cultural_lite && row.cultural_lite.zs) {
    /** @type {Record<string, number>} */
    const zs = {};
    for (const [k, v] of Object.entries(row.cultural_lite.zs)) {
      zs[Z_MAP[k] || k] = Number(v);
    }
    row.cultural_lite.zs = zs;
  }
  if (row.tl && Array.isArray(row.tl) && row.tl.length === 2 && typeof row.tl[0] === 'number' && Array.isArray(row.tl[1])) {
    const startYear = row.tl[0];
    row.tl = row.tl[1].map((m, idx) => [startYear + idx, m]);
  }
  return row;
}

/** @param {any[]} rows */
export function hydrateCatalogLite(rows) {
  if (!Array.isArray(rows)) return [];
  for (let i = 0; i < rows.length; i++) hydrateLiteRow(rows[i]);
  return rows;
}

/**
 * Merges lazy public/data/catalog_text.json sidecar (v1.27.0) back into lite rows.
 * Expands short keys: w -> why_loved, we -> why_loved_en, tl -> [[year, mean]], tl_c -> counts.
 * @param {any[]} rows
 * @param {Record<string, any> | null | undefined} textMap
 */
export function mergeCatalogText(rows, textMap) {
  if (!Array.isArray(rows) || !textMap || typeof textMap !== 'object') return rows;
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (!r || typeof r !== 'object') continue;
    const t = textMap[String(r.mal_id ?? r.id ?? '')];
    if (!t || typeof t !== 'object') continue;
    if (t.w && !r.why_loved) r.why_loved = t.w;
    if (t.we && !r.why_loved_en) r.why_loved_en = t.we;
    if (t.m && !r.similar_to) r.similar_to = t.m;
    if (t.tl && !r.tl) {
      if (Array.isArray(t.tl) && t.tl.length === 2 && typeof t.tl[0] === 'number' && Array.isArray(t.tl[1])) {
        const sy = t.tl[0];
        r.tl = t.tl[1].map((m, idx) => [sy + idx, m]);
      } else {
        r.tl = t.tl;
      }
    }
    if (t.tl_c && !r.tl_c) r.tl_c = t.tl_c;
  }
  return rows;
}
