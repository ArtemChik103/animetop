import fs from 'node:fs';
import path from 'node:path';

const STRIP_KEYS = [
  'shap',
  'multicultural_quotes',
  'score_histogram',
  'bimodality',
  'conformal_prediction',
  'strategy_proof',
  'pros',
  'cons',
  'similar_to',
  'aspect_mentions',
  'aspect_confidence',
  'raw_reviews',
  'reviews',
  'airing_seasons_2026',
  'approval',
  'cross_platform_scores',
  'cult_residual',
  'fandom_war',
  'favourites',
  'gem_bonus',
  'genre_delta',
  'hdi_95',
  'hype_pct',
  'hype_rank',
  'hype_type',
  'hype_vs_quality',
  'is_carryover',
  'moods',
  'quality_pct',
  'quality_rank',
  'release_season',
];

const PRESET_LITE_KEYS = ['cqi', 'cqi_rank', 'delta', 'ci_95', 'rev_adj', 'west_share', 'east_share'];

/**
 * Emit slim minified collections_lite/*.json for fast dashboard switching
 * and remove duplicate full dist/data/collections/.
 * @param {string} distDir
 */
export function emitCollectionsLite(distDir) {
  const distCollDir = path.join(distDir, 'data', 'collections');
  const distCollLiteDir = path.join(distDir, 'data', 'collections_lite');
  if (!fs.existsSync(distCollDir)) return;

  fs.mkdirSync(distCollLiteDir, { recursive: true });
  let rawBytes = 0;
  let liteBytes = 0;
  let liteCount = 0;

  for (const fname of fs.readdirSync(distCollDir)) {
    if (!fname.endsWith('.json')) continue;
    const fullPath = path.join(distCollDir, fname);
    const rawBuf = fs.readFileSync(fullPath);
    rawBytes += rawBuf.length;
    const parsed = JSON.parse(rawBuf.toString('utf-8'));
    if (!Array.isArray(parsed)) continue;

    const slim = parsed.map((row) => {
      if (!row || typeof row !== 'object') return row;
      const copy = { ...row };
      for (const k of STRIP_KEYS) delete copy[k];
      if (copy.preset_scores && typeof copy.preset_scores === 'object') {
        const slimPs = {};
        for (const [pk, pv] of Object.entries(copy.preset_scores)) {
          if (pv && typeof pv === 'object') {
            const out = {};
            for (const f of PRESET_LITE_KEYS) {
              if (pv[f] !== undefined) out[f] = pv[f];
            }
            slimPs[pk] = out;
          }
        }
        copy.preset_scores = slimPs;
      }
      return copy;
    });

    const outStr = JSON.stringify(slim);
    liteBytes += Buffer.byteLength(outStr, 'utf-8');
    fs.writeFileSync(path.join(distCollLiteDir, fname), outStr, 'utf-8');
    liteCount += 1;
  }

  if (liteCount > 0 && rawBytes > 0) {
    const pct = (((rawBytes - liteBytes) / rawBytes) * 100).toFixed(1);
    console.log(
      `[optimizeDistAssets] Emitted ${liteCount} collections_lite/*.json (${(rawBytes / 1048576).toFixed(2)} MB -> ${(liteBytes / 1048576).toFixed(2)} MB, -${pct}%).`
    );
    fs.rmSync(distCollDir, { recursive: true, force: true });
    console.log('[optimizeDistAssets] Excluded duplicate full dist/data/collections/ from Pages bundle.');
  }
}

/**
 * Deduplicate Astro's identical inline `astro-island` runtime across HTML pages
 * into one cacheable dist/_astro/astro-island-rt.js file.
 * @param {string} distDir
 * @param {string} basePrefix
 */
export function externalizeAstroIslandRuntime(distDir, basePrefix) {
  const islandMarker = 'customElements.define(`astro-island`,o)';
  const islandMarkerAlt = 'customElements.define("astro-island",o)';
  let islandScriptText = null;
  let islandCount = 0;
  let islandSavedBytes = 0;
  const rtFileName = 'astro-island-rt.js';
  const rtTag = `<script src="${basePrefix}/_astro/${rtFileName}"></script>`;

  const islandWalk = (dirPath) => {
    for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
      const full = path.join(dirPath, entry.name);
      if (entry.isDirectory()) {
        islandWalk(full);
      } else if (entry.name.endsWith('.html')) {
        const html = fs.readFileSync(full, 'utf-8');
        if (!html.includes(islandMarker) && !html.includes(islandMarkerAlt)) continue;
        const next = html.replace(
          /<script>((?:(?!<\/script>)[\s\S])*?customElements\.define\([`"]astro-island[`"],o\)\}{1,3}\)\(\);)<\/script>/,
          (fullMatch, body) => {
            if (islandScriptText === null) {
              islandScriptText = body;
            } else if (islandScriptText !== body) {
              return fullMatch;
            }
            islandCount += 1;
            islandSavedBytes += Buffer.byteLength(fullMatch, 'utf-8') - Buffer.byteLength(rtTag, 'utf-8');
            return rtTag;
          }
        );
        if (next !== html) fs.writeFileSync(full, next, 'utf-8');
      }
    }
  };

  islandWalk(distDir);
  if (islandScriptText && islandCount > 0) {
    const astroOutDir = path.join(distDir, '_astro');
    fs.mkdirSync(astroOutDir, { recursive: true });
    fs.writeFileSync(path.join(astroOutDir, rtFileName), islandScriptText, 'utf-8');
    console.log(
      `[optimizeDistAssets] Externalized astro-island runtime across ${islandCount} HTML pages (-${(islandSavedBytes / 1048576).toFixed(2)} MB).`
    );
  }
}
