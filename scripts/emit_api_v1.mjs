/**
 * Static JSON API v1, SVG badge, lookup, OpenAPI 3.1.0, and summary.json emitter.
 * Extracted from astro.config.mjs so the Astro config remains declarative and readable.
 * The declarative endpoint registry arrays live in scripts/api_v1_manifest.mjs as the single source of truth.
 */

import fs from 'node:fs';
import path from 'node:path';

const MODAL_EXTRA_KEYS = [
  'shap',
  'multicultural_quotes',
  'score_histogram',
  'bimodality',
  'conformal_prediction',
  'strategy_proof',
  'pros',
  'cons',
  'pros_en',
  'cons_en',
];

function readJsonOpt(rel) {
  const fp = path.resolve(rel);
  if (!fs.existsSync(fp)) return {};
  try {
    return JSON.parse(fs.readFileSync(fp, 'utf-8'));
  } catch {
    return {};
  }
}

export function emitApiV1({
  distDir,
  publicCollDir,
  urlBase,
  apiMirrorPairs,
  indexEndpoints,
  openapiPaths,
  summaryLinks,
}) {
  const catPath = path.join(distDir, 'data', 'catalog_index.json');
  if (!fs.existsSync(catPath)) return;

  const catalog = JSON.parse(fs.readFileSync(catPath, 'utf-8'));
  const apiDir = path.join(distDir, 'api', 'v1');
  const apiAnimeDir = path.join(apiDir, 'anime');
  fs.mkdirSync(apiAnimeDir, { recursive: true });

  const lookup = {};
  const anilistLookup = {};
  const compactCatalog = [];

  const modalExtraByMal = {};
  for (const fname of fs.readdirSync(publicCollDir)) {
    if (!fname.endsWith('.json')) continue;
    const cArr = JSON.parse(fs.readFileSync(path.join(publicCollDir, fname), 'utf-8'));
    if (!Array.isArray(cArr)) continue;
    for (const row of cArr) {
      const rm = String(row?.mal_id || row?.id || '');
      if (!rm || modalExtraByMal[rm]) continue;
      const extra = {};
      for (const k of MODAL_EXTRA_KEYS) {
        if (row?.[k] !== undefined) extra[k] = row[k];
      }
      if (Object.keys(extra).length > 0) modalExtraByMal[rm] = extra;
    }
  }

  const prosConsEnMap = readJsonOpt('data/pros_cons_en_cache.json');
  const arbLookupMap = readJsonOpt('public/data/absa_arbitration_lookup.json');
  const decayByMal = readJsonOpt('public/data/rating_decay_report.json').by_mal_id || {};
  const studioAdaptDoc = readJsonOpt('public/data/studio_adaptation_index.json');
  const studioAdaptByName = {};
  for (const row of studioAdaptDoc.studios_franchise_dedup || studioAdaptDoc.studios || []) {
    const key = String(row?.name || '').trim().toLowerCase();
    if (key) {
      studioAdaptByName[key] = {
        name: row.name,
        n: row.n,
        eb_uplift_vs_avg: row.eb_uplift_vs_avg,
      };
    }
  }

  for (const it of catalog) {
    const mid = String(it.mal_id || it.id || '');
    if (!mid) continue;
    const cqiRank = Number((it.cqi_rank ?? it.cqi ?? 0).toFixed(2));
    const mal = Number((it.mal_score ?? 0).toFixed(2));
    const delta = Number((it.delta ?? cqiRank - mal).toFixed(2));
    const badges = [];
    if (it.is_hidden_gem) badges.push('GEM');
    if (it.is_donghua || it.country === 'CN') badges.push('CN');
    const ps = it.preset_scores || {};
    const presetsCompact = {};
    if (ps.curator?.cqi_rank != null) presetsCompact.c = Number(Number(ps.curator.cqi_rank).toFixed(2));
    if (ps.critics?.cqi_rank != null) presetsCompact.cr = Number(Number(ps.critics.cqi_rank).toFixed(2));
    if (ps.reviews_first?.cqi_rank != null) presetsCompact.rf = Number(Number(ps.reviews_first.cqi_rank).toFixed(2));
    if (ps.hall_of_fame?.cqi_rank != null) presetsCompact.hf = Number(Number(ps.hall_of_fame.cqi_rank).toFixed(2));

    lookup[mid] = {
      cqi: cqiRank,
      r: it.global_rank || null,
      m: mal,
      d: delta,
      zg: it.genre_z != null ? Number(Number(it.genre_z).toFixed(2)) : null,
      b: badges,
      en: it.en || '',
      rev: it.rev_adj != null ? Number(Number(it.rev_adj).toFixed(3)) : null,
      ct: it.confidence_tier || 'medium',
      mv: it.is_mv_or_short ? 1 : 0,
      y: it.year || null,
      ps: presetsCompact,
    };
    compactCatalog.push({
      mal_id: it.mal_id || it.id,
      anilist_id: it.id,
      global_rank: it.global_rank,
      en: it.en,
      ru: it.ru || '',
      year: it.year || null,
      studio: it.studio || '',
      format: it.format_type || 'TV',
      cqi: it.cqi,
      cqi_rank: it.cqi_rank,
      mal_score: it.mal_score,
      delta: it.delta,
      rev_adj: it.rev_adj,
      badges,
      url: `${urlBase}/anime/${mid}/`,
      api_url: `${urlBase}/api/v1/anime/${mid}.json`,
    });

    const pcEn = prosConsEnMap[mid];
    const arb3m = arbLookupMap[mid] || null;
    const decay24 = decayByMal[mid] || null;
    const stAdapt = studioAdaptByName[String(it.studio || '').trim().toLowerCase()] || null;
    fs.writeFileSync(
      path.join(apiAnimeDir, `${mid}.json`),
      JSON.stringify({
        ...(modalExtraByMal[mid] || {}),
        ...it,
        ...(pcEn?.pros_en?.length ? { pros_en: pcEn.pros_en } : {}),
        ...(pcEn?.cons_en?.length ? { cons_en: pcEn.cons_en } : {}),
        ...(arb3m ? { arb_3m: arb3m } : {}),
        ...(decay24 ? { decay_2_4y: decay24 } : {}),
        ...(stAdapt ? { studio_adapt: stAdapt } : {}),
        url: `${urlBase}/anime/${mid}/`,
        og_image: `${urlBase}/og/${mid}.jpg`,
      }),
      'utf-8'
    );
  }

  const collDirApi = path.join(distDir, 'data', 'collections');
  if (fs.existsSync(collDirApi)) {
    for (const fname of fs.readdirSync(collDirApi)) {
      if (!fname.endsWith('.json')) continue;
      const arr = JSON.parse(fs.readFileSync(path.join(collDirApi, fname), 'utf-8'));
      if (!Array.isArray(arr)) continue;
      for (const row of arr) {
        const key = String(row?.mal_id || row?.id || '');
        const aid = String(row?.anilist_id || '');
        if (key && aid && lookup[key]) anilistLookup[aid] = key;
      }
    }
  }
  for (const extraPath of ['data/anilist_tags_cache.json', 'data/anilist_metadata_cache.json']) {
    const absExtra = path.resolve(extraPath);
    if (!fs.existsSync(absExtra)) continue;
    try {
      const obj = JSON.parse(fs.readFileSync(absExtra, 'utf-8'));
      for (const [aid, row] of Object.entries(obj)) {
        const mid = row && typeof row === 'object' ? String(row.idMal || '') : '';
        if (mid && /^\d+$/.test(aid) && lookup[mid] && !anilistLookup[aid]) {
          anilistLookup[aid] = mid;
        }
      }
    } catch {
      // skip unreadable cache
    }
  }

  const badgeDir = path.join(distDir, 'badge');
  fs.mkdirSync(badgeDir, { recursive: true });
  for (const it of catalog) {
    const mid = String(it.mal_id || it.id || '');
    if (!mid) continue;
    const cqiStr = Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2);
    const deltaVal = Number(it.delta ?? Number(it.cqi_rank ?? it.cqi ?? 0) - Number(it.mal_score ?? 0));
    const dStr = `${deltaVal >= 0 ? '+' : ''}${deltaVal.toFixed(2)}`;
    const rightColor = deltaVal >= 0 ? '#059669' : '#e11d48';
    const svgBadge = `<svg xmlns="http://www.w3.org/2000/svg" width="182" height="20" role="img" aria-label="Honest CQI: ${cqiStr}"><rect width="88" height="20" rx="4" fill="#1e293b"/><rect x="84" width="98" height="20" rx="4" fill="${rightColor}"/><rect x="84" width="6" height="20" fill="${rightColor}"/><g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" font-weight="600"><text x="43" y="14">Honest CQI</text><text x="133" y="14">${cqiStr} (${dStr})</text></g></svg>`;
    fs.writeFileSync(path.join(badgeDir, `${mid}.svg`), svgBadge, 'utf-8');
  }

  const readingCatPath = path.resolve('public/data/reading_catalog.json');
  if (fs.existsSync(readingCatPath)) {
    const rItems = JSON.parse(fs.readFileSync(readingCatPath, 'utf-8'));
    for (const it of rItems) {
      const rid = String(it.id || '');
      if (!rid) continue;
      const sc = Number(it.cqi_rank ?? it.cqi ?? 0);
      if (sc <= 0) continue;
      const scStr = sc.toFixed(2);
      const rightCol = sc >= 8.5 ? '#059669' : sc >= 8.0 ? '#0891b2' : sc >= 7.5 ? '#4f46e5' : '#d97706';
      const rSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="144" height="20" role="img" aria-label="Reading CQI: ${scStr}"><rect width="88" height="20" rx="4" fill="#1e293b"/><rect x="84" width="60" height="20" rx="4" fill="${rightCol}"/><rect x="84" width="6" height="20" fill="${rightCol}"/><g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" font-weight="600"><text x="43" y="14">Reading CQI</text><text x="114" y="14">${scStr}</text></g></svg>`;
      fs.writeFileSync(path.join(badgeDir, `reading-${rid}.svg`), rSvg, 'utf-8');
    }
  }

  const eastLookup = { bangumi: {}, anidb: {}, filmarks: {} };
  for (const [mid, row] of Object.entries(readJsonOpt('data/bangumi_cache.json'))) {
    const bid = row && typeof row === 'object' ? row.bangumi_id : null;
    if (bid && lookup[mid]) eastLookup.bangumi[String(bid)] = String(mid);
  }
  for (const [mid, row] of Object.entries(readJsonOpt('data/anidb_cache.json'))) {
    const aid = row && typeof row === 'object' ? row.anidb_id : null;
    if (aid && lookup[mid]) eastLookup.anidb[String(aid)] = String(mid);
  }
  for (const [mid, row] of Object.entries(readJsonOpt('data/filmarks_cache.json'))) {
    const u = row && typeof row === 'object' ? String(row.url || '') : '';
    const m = u.match(/filmarks\.com\/((?:animes|movies)\/[0-9/]+)/);
    if (m && lookup[mid]) eastLookup.filmarks[m[1].replace(/\/+$/, '')] = String(mid);
  }

  fs.writeFileSync(path.join(apiDir, 'east-lookup.json'), JSON.stringify(eastLookup), 'utf-8');
  fs.writeFileSync(path.join(apiDir, 'lookup.json'), JSON.stringify(lookup), 'utf-8');
  fs.writeFileSync(path.join(apiDir, 'anilist-lookup.json'), JSON.stringify(anilistLookup), 'utf-8');
  fs.writeFileSync(path.join(apiDir, 'catalog.json'), JSON.stringify(compactCatalog), 'utf-8');
  fs.writeFileSync(path.join(apiDir, 'top50.json'), JSON.stringify(compactCatalog.slice(0, 50)), 'utf-8');

  for (const flatName of ['catalog.csv', 'catalog.parquet']) {
    const srcFlat = path.join(distDir, 'data', flatName);
    if (fs.existsSync(srcFlat)) fs.copyFileSync(srcFlat, path.join(apiDir, flatName));
  }

  fs.writeFileSync(
    path.join(apiDir, 'index.json'),
    JSON.stringify(
      {
        name: 'AnimeTop Honest CQI API',
        version: 'v1',
        generated_at: new Date().toISOString(),
        titles_count: compactCatalog.length,
        endpoints: indexEndpoints,
        cors_note: 'Static JSON served over GitHub Pages with Access-Control-Allow-Origin: *.',
      },
      null,
      2
    ),
    'utf-8'
  );

  for (const [srcName, dstName] of apiMirrorPairs) {
    const pSrc = path.join(distDir, 'data', srcName);
    if (fs.existsSync(pSrc)) fs.copyFileSync(pSrc, path.join(apiDir, dstName));
  }

  const w27V2 = readJsonOpt('data/winter_2027_predictions_v2.json');
  const w27Lookup = { mal: {}, anilist: {} };
  for (const wi of w27V2.items || []) {
    const row = {
      t0: wi.t0_expectation ?? null,
      v2: wi.v2_expectation ?? null,
      risk: String(wi.risk_v2 || ''),
      studio: String(wi.studio || 'Unknown'),
      en: String(wi.en || ''),
    };
    if (wi.mal_id) w27Lookup.mal[String(wi.mal_id)] = row;
    if (wi.anilist_id) w27Lookup.anilist[String(wi.anilist_id)] = row;
  }
  fs.writeFileSync(path.join(apiDir, 'winter-2027-lookup.json'), JSON.stringify(w27Lookup), 'utf-8');

  const pkgVersion = String(readJsonOpt('package.json').version || '1.14.0');
  const openapi = {
    openapi: '3.1.0',
    info: {
      title: 'AnimeTop Honest CQI API',
      version: pkgVersion,
      description: 'Read-only static JSON, CSV & Parquet API providing zero-drift 5-platform anime rankings, two-model 5D blind ABSA profiles, SVG badges, and embed widgets.',
      license: { name: 'MIT', url: 'https://github.com/ArtemChik103/animetop/blob/master/LICENSE' },
    },
    servers: [{ url: urlBase }],
    paths: openapiPaths,
  };
  fs.writeFileSync(path.join(apiDir, 'openapi.json'), JSON.stringify(openapi, null, 2), 'utf-8');

  const ootSafe = readJsonOpt('data/oot_ablation_report.json');
  const absaSafe = readJsonOpt('data/absa_calibration_report.json');
  const imSafe = readJsonOpt('data/absa_inter_model_report.json');
  fs.writeFileSync(
    path.join(apiDir, 'summary.json'),
    JSON.stringify(
      {
        name: 'AnimeTop — Honest CQI',
        version: pkgVersion,
        titles_count: compactCatalog.length,
        all_five_platforms: catalog.filter((x) => (x.cultural?.observed_platforms?.length || 0) >= 5).length,
        why_loved_count: catalog.filter((x) => Boolean(x.why_loved)).length,
        why_loved_en_count: catalog.filter((x) => Boolean(x.why_loved_en)).length,
        dual_model_ensemble_count: catalog.filter((x) => (x.absa_models?.length || 0) >= 2).length,
        absa_v2_audit: absaSafe.correlations || {},
        inter_model_agreement: {
          n: imSafe.sample_matched || 0,
          composite: imSafe.composite || {},
        },
        holdout_niche_under_400k: ootSafe.full_catalog_holdout_benchmark?.niche_under_400k || {},
        five_year_survival: ootSafe.five_year_survival_validation || {},
        top10: compactCatalog.slice(0, 10),
        links: summaryLinks,
      },
      null,
      2
    ),
    'utf-8'
  );
}
