import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';
import svelte from '@astrojs/svelte';
import tailwindcss from '@tailwindcss/vite';

const BASE = (process.env.ASTRO_BASE || '/').replace(/\/+$/, '');
const BASE_PREFIX = BASE ? `${BASE}` : '';
const IS_ASTRO_BUILD = process.argv.includes('build');

/**
 * Mirrors public/ into .astro/public_build/ excluding public/posters/ (171.8 MB WebP posters in Git LFS)
 * so Astro build never copies all poster files before optimize_dist_posters.py hardlinks active ones.
 * Dev server and `astro check` keep using public/ untouched.
 */
function prepareFastPublicDir() {
  const srcRoot = path.resolve('public');
  const dstRoot = path.resolve('.astro', 'public_build');
  fs.rmSync(dstRoot, { recursive: true, force: true });
  fs.mkdirSync(dstRoot, { recursive: true });
  const copyTree = (srcDir, dstDir, isRoot) => {
    for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
      if (isRoot && entry.name === 'posters') continue;
      const s = path.join(srcDir, entry.name);
      const d = path.join(dstDir, entry.name);
      if (entry.isDirectory()) {
        fs.mkdirSync(d, { recursive: true });
        copyTree(s, d, false);
      } else {
        try {
          fs.linkSync(s, d);
        } catch {
          fs.copyFileSync(s, d);
        }
      }
    }
  };
  copyTree(srcRoot, dstRoot, true);
  return dstRoot;
}

const BUILD_PUBLIC_DIR = IS_ASTRO_BUILD ? prepareFastPublicDir() : 'public';

/**
 * Builds active dist/posters/*.webp directly from public/posters/*.jpg + .astro/webp_cache/,
 * strips duplicate dist JSON, and rewrites only data/api/hub references (HTML /anime & /embed
 * templates emit .webp natively at SSR time via resolvePosterUrl).
 */
function optimizeDistAssets() {
  return {
    name: 'optimize-dist-assets',
    hooks: {
      'astro:build:done': ({ dir }) => {
        const distDir = fileURLToPath(dir);
        const publicCollDir = path.resolve('public/data/collections');
        const srcPostersDir = path.resolve('public/posters');
        const distPostersDir = path.join(distDir, 'posters');
        if (!fs.existsSync(publicCollDir) || !fs.existsSync(srcPostersDir)) return;

        const usedFiles = new Set();
        for (const fname of fs.readdirSync(publicCollDir)) {
          if (!fname.endsWith('.json')) continue;
          const items = JSON.parse(fs.readFileSync(path.join(publicCollDir, fname), 'utf-8'));
          if (!Array.isArray(items)) continue;
          for (const item of items) {
            if (typeof item?.poster === 'string' && item.poster.startsWith('/posters/')) {
              usedFiles.add(item.poster.slice('/posters/'.length));
            }
          }
        }

        fs.mkdirSync(distPostersDir, { recursive: true });
        for (const fname of fs.readdirSync(distPostersDir)) {
          const stemJpg = fname.replace(/\.webp$/i, '.jpg');
          if (!usedFiles.has(fname) && !usedFiles.has(stemJpg)) {
            fs.rmSync(path.join(distPostersDir, fname), { force: true });
          }
        }

        const dupDistJson = path.join(distDir, 'data', 'anime_top50_enriched.json');
        if (fs.existsSync(dupDistJson)) {
          fs.rmSync(dupDistJson, { force: true });
        }

        // Convert active source JPEG posters straight to dist/posters/*.webp via Pillow + ThreadPoolExecutor + SHA-256 cache.
        // SSR routes (/anime, /en/anime, /embed, /en/embed, Layout preload) emit .webp natively, so only data/api/hub files are rewritten.
        const posterPrefix = `${BASE_PREFIX}/posters/`;
        const webpCacheDir = path.resolve('.astro/webp_cache');
        const usedJsonPath = path.resolve('.astro/used_posters.json');
        fs.mkdirSync(path.dirname(usedJsonPath), { recursive: true });
        fs.writeFileSync(usedJsonPath, JSON.stringify(Array.from(usedFiles)), 'utf-8');
        let webpConverted = false;
        try {
          execFileSync(
            'python',
            [
              path.resolve('scripts/optimize_dist_posters.py'),
              distDir,
              srcPostersDir,
              webpCacheDir,
              BASE_PREFIX,
              usedJsonPath,
            ],
            { stdio: 'inherit' }
          );
          webpConverted = true;
        } catch (err) {
          console.warn('[optimizeDistAssets] Pillow unavailable; copying active .jpg posters:', err?.message || err);
        } finally {
          fs.rmSync(usedJsonPath, { force: true });
        }
        if (!webpConverted) {
          for (const fname of usedFiles) {
            const src = path.join(srcPostersDir, fname);
            if (fs.existsSync(src)) {
              fs.copyFileSync(src, path.join(distPostersDir, fname));
            }
          }
          if (BASE_PREFIX) {
            const escBase = BASE_PREFIX.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
            const rx = new RegExp(`(?:${escBase})*/posters/([^"'\\s<>)]+\\.jpg)`, 'g');
            const walk = (dirPath) => {
              for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
                const full = path.join(dirPath, entry.name);
                if (entry.isDirectory()) {
                  walk(full);
                } else if (/\.(html|json|js|xml)$/.test(entry.name)) {
                  const txt = fs.readFileSync(full, 'utf-8');
                  if (!txt.includes('/posters/')) continue;
                  const next = txt.replace(rx, `${posterPrefix}$1`);
                  if (next !== txt) fs.writeFileSync(full, next, 'utf-8');
                }
              }
            };
            walk(distDir);
          }
        }

        // Emit Static JSON API v1 directly into dist/api/v1/ (zero git bloat!)
        const siteOrigin = (process.env.SITE_URL || 'https://artemchik103.github.io').replace(/\/+$/, '');
        const urlBase = `${siteOrigin}${BASE_PREFIX}`;
        const catPath = path.join(distDir, 'data', 'catalog_index.json');
        if (fs.existsSync(catPath)) {
          const catalog = JSON.parse(fs.readFileSync(catPath, 'utf-8'));
          const apiDir = path.join(distDir, 'api', 'v1');
          const apiAnimeDir = path.join(apiDir, 'anime');
          fs.mkdirSync(apiAnimeDir, { recursive: true });

          const lookup = {};
          const anilistLookup = {};
          const compactCatalog = [];
          // Collect lazy modal-only fields from public/data/collections/ so /api/v1/anime/{mid}.json
          // serves the complete profile after full dist/data/collections/ is stripped from Pages.
          const modalExtraByMal = {};
          const MODAL_EXTRA_KEYS = ['shap', 'multicultural_quotes', 'score_histogram', 'bimodality', 'conformal_prediction', 'strategy_proof', 'pros', 'cons', 'pros_en', 'cons_en'];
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
          // Lazy per-title enrichments served solely via /api/v1/anime/{mid}.json (keeps AnimeModal.js tiny)
          const readJsonOpt = (rel) => {
            const fp = path.resolve(rel);
            if (!fs.existsSync(fp)) return {};
            try { return JSON.parse(fs.readFileSync(fp, 'utf-8')); } catch { return {}; }
          };
          const prosConsEnMap = readJsonOpt('data/pros_cons_en_cache.json');
          const arbLookupMap = readJsonOpt('public/data/absa_arbitration_lookup.json');
          const decayByMal = readJsonOpt('public/data/rating_decay_report.json').by_mal_id || {};
          const studioAdaptDoc = readJsonOpt('public/data/studio_adaptation_index.json');
          const studioAdaptByName = {};
          for (const row of (studioAdaptDoc.studios_franchise_dedup || studioAdaptDoc.studios || [])) {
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
            const delta = Number((it.delta ?? (cqiRank - mal)).toFixed(2));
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

          // Build real AniList ID -> MAL ID lookup (only for IDs present in lookup.json)
          const collDirApi = path.join(distDir, 'data', 'collections');
          if (fs.existsSync(collDirApi)) {
            for (const fname of fs.readdirSync(collDirApi)) {
              if (!fname.endsWith('.json')) continue;
              const arr = JSON.parse(fs.readFileSync(path.join(collDirApi, fname), 'utf-8'));
              if (!Array.isArray(arr)) continue;
              for (const row of arr) {
                const key = String(row?.mal_id || row?.id || '');
                const aid = String(row?.anilist_id || '');
                if (key && aid && lookup[key]) {
                  anilistLookup[aid] = key;
                }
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
          // Emit zero-bloat SVG badges into dist/badge/{mal_id}.svg (shields-style)
          const badgeDir = path.join(distDir, 'badge');
          fs.mkdirSync(badgeDir, { recursive: true });
          for (const it of catalog) {
            const mid = String(it.mal_id || it.id || '');
            if (!mid) continue;
            const cqiStr = Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2);
            const deltaVal = Number(it.delta ?? (Number(it.cqi_rank ?? it.cqi ?? 0) - Number(it.mal_score ?? 0)));
            const dStr = `${deltaVal >= 0 ? '+' : ''}${deltaVal.toFixed(2)}`;
            const rightColor = deltaVal >= 0 ? '#059669' : '#e11d48';
            const svgBadge = `<svg xmlns="http://www.w3.org/2000/svg" width="182" height="20" role="img" aria-label="Honest CQI: ${cqiStr}"><rect width="88" height="20" rx="4" fill="#1e293b"/><rect x="84" width="98" height="20" rx="4" fill="${rightColor}"/><rect x="84" width="6" height="20" fill="${rightColor}"/><g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" font-weight="600"><text x="43" y="14">Honest CQI</text><text x="133" y="14">${cqiStr} (${dStr})</text></g></svg>`;
            fs.writeFileSync(path.join(badgeDir, `${mid}.svg`), svgBadge, 'utf-8');
          }
          // Emit Reading Edition SVG badges into dist/badge/reading-{id}.svg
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

          // Emit exact eastern-platform ID -> MAL ID lookup (Bangumi, AniDB, Filmarks)
          const eastLookup = { bangumi: {}, anidb: {}, filmarks: {} };
          const readJsonSafe = (rel) => {
            const fp = path.resolve(rel);
            if (!fs.existsSync(fp)) return {};
            try { return JSON.parse(fs.readFileSync(fp, 'utf-8')); } catch { return {}; }
          };
          for (const [mid, row] of Object.entries(readJsonSafe('data/bangumi_cache.json'))) {
            const bid = row && typeof row === 'object' ? row.bangumi_id : null;
            if (bid && lookup[mid]) eastLookup.bangumi[String(bid)] = String(mid);
          }
          for (const [mid, row] of Object.entries(readJsonSafe('data/anidb_cache.json'))) {
            const aid = row && typeof row === 'object' ? row.anidb_id : null;
            if (aid && lookup[mid]) eastLookup.anidb[String(aid)] = String(mid);
          }
          for (const [mid, row] of Object.entries(readJsonSafe('data/filmarks_cache.json'))) {
            const u = row && typeof row === 'object' ? String(row.url || '') : '';
            const m = u.match(/filmarks\.com\/((?:animes|movies)\/[0-9/]+)/);
            if (m && lookup[mid]) eastLookup.filmarks[m[1].replace(/\/+$/, '')] = String(mid);
          }
          fs.writeFileSync(path.join(apiDir, 'east-lookup.json'), JSON.stringify(eastLookup), 'utf-8');

          fs.writeFileSync(path.join(apiDir, 'lookup.json'), JSON.stringify(lookup), 'utf-8');
          fs.writeFileSync(path.join(apiDir, 'anilist-lookup.json'), JSON.stringify(anilistLookup), 'utf-8');
          fs.writeFileSync(path.join(apiDir, 'catalog.json'), JSON.stringify(compactCatalog), 'utf-8');
          fs.writeFileSync(path.join(apiDir, 'top50.json'), JSON.stringify(compactCatalog.slice(0, 50)), 'utf-8');
          // Mirror flat CSV & Parquet exports into /api/v1/ when built by scripts/export_dataset_tables.py
          for (const flatName of ['catalog.csv', 'catalog.parquet']) {
            const srcFlat = path.join(distDir, 'data', flatName);
            if (fs.existsSync(srcFlat)) {
              fs.copyFileSync(srcFlat, path.join(apiDir, flatName));
            }
          }
          fs.writeFileSync(
            path.join(apiDir, 'index.json'),
            JSON.stringify(
              {
                name: 'AnimeTop Honest CQI API',
                version: 'v1',
                generated_at: new Date().toISOString(),
                titles_count: compactCatalog.length,
                endpoints: {
                  catalog: `${urlBase}/api/v1/catalog.json`,
                  catalog_csv: `${urlBase}/api/v1/catalog.csv`,
                  catalog_parquet: `${urlBase}/api/v1/catalog.parquet`,
                  top50: `${urlBase}/api/v1/top50.json`,
                  lookup: `${urlBase}/api/v1/lookup.json`,
                  anilist_lookup: `${urlBase}/api/v1/anilist-lookup.json`,
                  east_lookup: `${urlBase}/api/v1/east-lookup.json`,
                  anime_detail: `${urlBase}/api/v1/anime/{mal_id}.json`,
                  openapi_spec: `${urlBase}/api/v1/openapi.json`,
                  summary: `${urlBase}/api/v1/summary.json`,
                  reading_lite: `${urlBase}/api/v1/reading-lite.json`,
                  reading_text: `${urlBase}/data/reading_text.json`,
                  reading_bangumi_absa_audit: `${urlBase}/api/v1/reading-bangumi-absa-audit.json`,
                  reading_bangumi_within_title: `${urlBase}/api/v1/reading-bangumi-within-title.json`,
                  reading_bangumi_impact: `${urlBase}/api/v1/reading-bangumi-impact.json`,
                  reading_vs_anime_inflation: `${urlBase}/api/v1/reading-vs-anime-inflation.json`,
                  studio_genre_specialization: `${urlBase}/api/v1/studio-genre-specialization.json`,
                  most_divisive: `${urlBase}/api/v1/most-divisive.json`,
                  length_format: `${urlBase}/api/v1/length-format.json`,
                  franchise_sequel_decay: `${urlBase}/api/v1/franchise-sequel-decay.json`,
                  absa_impact: `${urlBase}/api/v1/absa-impact.json`,
                  lopo_ablation: `${urlBase}/api/v1/lopo-ablation.json`,
                  era_calibration_stability: `${urlBase}/api/v1/era-calibration-stability.json`,
                  bootstrap_ci: `${urlBase}/api/v1/bootstrap-ci.json`,
                  summer_2027_t0: `${urlBase}/api/v1/summer-2027-t0.json`,
                  dataset_changelog: `${urlBase}/api/v1/dataset-changelog.json`,
                  cron_health_digest: `${urlBase}/api/v1/cron-health-digest.json`,
                  rating_decay_oot_2022_2023: `${urlBase}/api/v1/rating-decay-oot-2022-2023.json`,
                  reading_format_calibration: `${urlBase}/api/v1/reading-format-calibration.json`,
                  fall_2027_radar: `${urlBase}/api/v1/fall-2027-radar.json`,
                  bangumi_jp_impact: `${urlBase}/api/v1/bangumi-jp-impact.json`,
                  anime_bangumi_dedup: `${urlBase}/api/v1/anime-bangumi-dedup.json`,
                  v164_audit_impact: `${urlBase}/api/v1/v164-audit-impact.json`,
                  v165_audit_impact: `${urlBase}/api/v1/v165-audit-impact.json`,
                  v166_audit_impact: `${urlBase}/api/v1/v166-audit-impact.json`,
                  v167_audit_impact: `${urlBase}/api/v1/v167-audit-impact.json`,
                  year_2026_post_audit_diff: `${urlBase}/api/v1/year-2026-post-audit-diff.json`,
                  absa_disagreement: `${urlBase}/api/v1/absa-disagreement.json`,
                  absa_affine_calibration: `${urlBase}/api/v1/absa-affine-calibration.json`,
                  absa_weight_sweep: `${urlBase}/api/v1/absa-weight-sweep.json`,
                  cohort_aging: `${urlBase}/api/v1/cohort-aging.json`,
                  eb_vs_curator: `${urlBase}/api/v1/eb-vs-curator.json`,
                  era_evolution: `${urlBase}/api/v1/era-evolution.json`,
                  reading_absa_gap: `${urlBase}/api/v1/reading-absa-gap.json`,
                  reading_era_evolution: `${urlBase}/api/v1/reading-era-evolution.json`,
                  reading_validation: `${urlBase}/api/v1/reading-validation.json`,
                  shrinkage_audit: `${urlBase}/api/v1/shrinkage-audit.json`,
                  signal_dilution: `${urlBase}/api/v1/signal-dilution.json`,
                  spring_2027_eval: `${urlBase}/api/v1/spring-2027-eval.json`,
                  winter_2027_eval: `${urlBase}/api/v1/winter-2027-eval.json`,
                  reading_creators: `${urlBase}/api/v1/reading-creators.json`,
                  adaptation_paradox: `${urlBase}/api/v1/adaptation-paradox.json`,
                  retro_2026: `${urlBase}/api/v1/retro-2026.json`,
                  retro_2026_final: `${urlBase}/api/v1/retro-2026-final.json`,
                  mal_sort_bias: `${urlBase}/api/v1/mal-sort-bias.json`,
                  reading_absa_calibration: `${urlBase}/api/v1/reading-absa-calibration.json`,
                  reading_reaction_weights: `${urlBase}/api/v1/reading-reaction-weights.json`,
                  reading_mal_sort_bias: `${urlBase}/api/v1/reading-mal-sort-bias.json`,
                  reading_rev_ablation: `${urlBase}/api/v1/reading-rev-ablation.json`,
                  reading_csv: `${urlBase}/api/v1/reading.csv`,
                  reading_parquet: `${urlBase}/api/v1/reading.parquet`,
                  conformal_calibration: `${urlBase}/api/v1/conformal-calibration.json`,
                  absa_arbitration: `${urlBase}/api/v1/absa-arbitration.json`,
                  reaction_cqi_ablation: `${urlBase}/api/v1/reaction-cqi-ablation.json`,
                  reading_cross_corpus_calibration: `${urlBase}/api/v1/reading-cross-corpus-calibration.json`,
                  spring_2027_audit: `${urlBase}/api/v1/spring-2027-audit.json`,
                  ranking_sensitivity: `${urlBase}/api/v1/ranking-sensitivity.json`,
                  absa_arbitration_list: `${urlBase}/api/v1/absa-arbitration-list.json`,
                  absa_arbitration_lookup: `${urlBase}/api/v1/absa-arbitration-lookup.json`,
                  absa_dispute_rates: `${urlBase}/api/v1/absa-dispute-rates.json`,
                  decade_inflation: `${urlBase}/api/v1/decade-inflation.json`,
                  studio_adaptation_index: `${urlBase}/api/v1/studio-adaptation-index.json`,
                  rating_decay_report: `${urlBase}/api/v1/rating-decay-report.json`,
                  adaptation_2027_t0: `${urlBase}/api/v1/adaptation-2027-t0.json`,
                  winter_2027_ics: `${urlBase}/winter-2027.ics`,
                  winter_2027_lookup: `${urlBase}/api/v1/winter-2027-lookup.json`,
                  llms_txt: `${urlBase}/llms.txt`,
                  badge_svg: `${urlBase}/badge/{mal_id}.svg`,
                  embed_html: `${urlBase}/embed/{mal_id}/`,
                  rss_feed: `${urlBase}/feed.xml`,
                  rss_gems_feed: `${urlBase}/feed-gems.xml`,
                },
                cors_note: 'Static JSON served over GitHub Pages with Access-Control-Allow-Origin: *.',
              },
              null,
              2
            ),
            'utf-8'
          );

          // Emit OpenAPI 3.1.0 specification into dist/api/v1/openapi.json
          const rCatDist = path.join(distDir, 'data', 'reading_catalog.json');
          const rLiteDist = path.join(distDir, 'data', 'reading_lite.json');
          const rManDist = path.join(distDir, 'data', 'reading_manifest.json');
          const rCreatorsDist = path.join(distDir, 'data', 'reading_creators_report.json');
          const paradoxDist = path.join(distDir, 'data', 'adaptation_paradox_report.json');
          const retro2026Dist = path.join(distDir, 'data', 'retro_2026_report.json');
          const malBiasDist = path.join(distDir, 'data', 'mal_sort_bias_report.json');
          const rCalDist = path.join(distDir, 'data', 'reading_absa_calibration_report.json');
          const rRxDist = path.join(distDir, 'data', 'reading_reaction_weights_report.json');
          const rBiasDist = path.join(distDir, 'data', 'reading_mal_sort_bias_report.json');
          const rRevAblDist = path.join(distDir, 'data', 'reading_rev_ablation_report.json');
          const rCsvDist = path.join(distDir, 'data', 'reading.csv');
          const rParqDist = path.join(distDir, 'data', 'reading.parquet');
          if (fs.existsSync(rRevAblDist)) {
            fs.copyFileSync(rRevAblDist, path.join(apiDir, 'reading-rev-ablation.json'));
          }
          if (fs.existsSync(rCsvDist)) {
            fs.copyFileSync(rCsvDist, path.join(apiDir, 'reading.csv'));
          }
          if (fs.existsSync(rParqDist)) {
            fs.copyFileSync(rParqDist, path.join(apiDir, 'reading.parquet'));
          }
          if (fs.existsSync(malBiasDist)) {
            fs.copyFileSync(malBiasDist, path.join(apiDir, 'mal-sort-bias.json'));
          }
          if (fs.existsSync(rCalDist)) {
            fs.copyFileSync(rCalDist, path.join(apiDir, 'reading-absa-calibration.json'));
          }
          if (fs.existsSync(rRxDist)) {
            fs.copyFileSync(rRxDist, path.join(apiDir, 'reading-reaction-weights.json'));
          }
          if (fs.existsSync(rBiasDist)) {
            fs.copyFileSync(rBiasDist, path.join(apiDir, 'reading-mal-sort-bias.json'));
          }
          for (const [srcName, dstName] of [
            ['spring_2027_predictions_t0.json', 'spring-2027-predictions.json'],
            ['spring_2027_audit.json', 'spring-2027-audit.json'],
            ['conformal_calibration_report.json', 'conformal-calibration.json'],
            ['absa_disagreement_root_cause.json', 'absa-disagreement-root-cause.json'],
            ['absa_arbitration_report.json', 'absa-arbitration.json'],
            ['absa_arbitration_list.json', 'absa-arbitration-list.json'],
            ['absa_arbitration_lookup.json', 'absa-arbitration-lookup.json'],
            ['absa_dispute_rates.json', 'absa-dispute-rates.json'],
            ['ranking_sensitivity_matrix.json', 'ranking-sensitivity.json'],
            ['decade_inflation_report.json', 'decade-inflation.json'],
            ['studio_adaptation_index.json', 'studio-adaptation-index.json'],
            ['rating_decay_report.json', 'rating-decay-report.json'],
            ['adaptation_2027_predictions_t0.json', 'adaptation-2027-t0.json'],
            ['adaptation_2027_eval_report.json', 'adaptation-2027-eval.json'],
            ['reading_bangumi_absa_audit.json', 'reading-bangumi-absa-audit.json'],
            ['reading_bangumi_within_title_audit.json', 'reading-bangumi-within-title.json'],
            ['reading_bangumi_impact_report.json', 'reading-bangumi-impact.json'],
            ['reading_vs_anime_inflation_report.json', 'reading-vs-anime-inflation.json'],
            ['studio_genre_specialization.json', 'studio-genre-specialization.json'],
            ['most_divisive_report.json', 'most-divisive.json'],
            ['length_format_report.json', 'length-format.json'],
            ['franchise_sequel_decay_report.json', 'franchise-sequel-decay.json'],
            ['absa_impact_report.json', 'absa-impact.json'],
            ['lopo_ablation_report.json', 'lopo-ablation.json'],
            ['era_calibration_stability_report.json', 'era-calibration-stability.json'],
            ['bootstrap_ci_report.json', 'bootstrap-ci.json'],
            ['summer_2027_predictions_t0.json', 'summer-2027-t0.json'],
            ['summer_2027_eval_report.json', 'summer-2027-eval.json'],
            ['dataset_changelog.json', 'dataset-changelog.json'],
            ['cron_health_digest.json', 'cron-health-digest.json'],
            ['rating_decay_oot_2022_2023.json', 'rating-decay-oot-2022-2023.json'],
            ['reading_format_calibration_report.json', 'reading-format-calibration.json'],
            ['fall_2027_radar.json', 'fall-2027-radar.json'],
            ['bangumi_jp_impact_report.json', 'bangumi-jp-impact.json'],
            ['anime_bangumi_dedup_report.json', 'anime-bangumi-dedup.json'],
            ['v164_audit_impact_report.json', 'v164-audit-impact.json'],
            ['v165_audit_impact_report.json', 'v165-audit-impact.json'],
            ['v166_audit_impact_report.json', 'v166-audit-impact.json'],
            ['v167_audit_impact_report.json', 'v167-audit-impact.json'],
            ['year_2026_post_audit_diff.json', 'year-2026-post-audit-diff.json'],
            ['absa_disagreement_report.json', 'absa-disagreement.json'],
            ['absa_affine_calibration_report.json', 'absa-affine-calibration.json'],
            ['absa_weight_sweep_report.json', 'absa-weight-sweep.json'],
            ['cohort_aging_report.json', 'cohort-aging.json'],
            ['eb_vs_curator_report.json', 'eb-vs-curator.json'],
            ['era_evolution_report.json', 'era-evolution.json'],
            ['reading_absa_gap_report.json', 'reading-absa-gap.json'],
            ['reading_era_evolution_report.json', 'reading-era-evolution.json'],
            ['reading_validation_report.json', 'reading-validation.json'],
            ['shrinkage_audit_report.json', 'shrinkage-audit.json'],
            ['signal_dilution_report.json', 'signal-dilution.json'],
            ['spring_2027_eval_report.json', 'spring-2027-eval.json'],
            ['winter_2027_eval_report.json', 'winter-2027-eval.json'],
            ['retro_2026_final_snapshot.json', 'retro-2026-final.json'],
            ['reaction_cqi_ablation_report.json', 'reaction-cqi-ablation.json'],
            ['reading_absa_cross_corpus_calibration.json', 'reading-cross-corpus-calibration.json'],
          ]) {
            const pSrc = path.join(distDir, 'data', srcName);
            if (fs.existsSync(pSrc)) {
              fs.copyFileSync(pSrc, path.join(apiDir, dstName));
            }
          }
          if (fs.existsSync(rCatDist)) {
            fs.copyFileSync(rCatDist, path.join(apiDir, 'reading.json'));
          }
          if (fs.existsSync(rLiteDist)) {
            fs.copyFileSync(rLiteDist, path.join(apiDir, 'reading-lite.json'));
          }
          if (fs.existsSync(rManDist)) {
            fs.copyFileSync(rManDist, path.join(apiDir, 'reading-summary.json'));
          }
          if (fs.existsSync(rCreatorsDist)) {
            fs.copyFileSync(rCreatorsDist, path.join(apiDir, 'reading-creators.json'));
          }
          if (fs.existsSync(paradoxDist)) {
            fs.copyFileSync(paradoxDist, path.join(apiDir, 'adaptation-paradox.json'));
          }
          if (fs.existsSync(retro2026Dist)) {
            fs.copyFileSync(retro2026Dist, path.join(apiDir, 'retro-2026.json'));
          }
          const w27V2 = readJsonSafe('data/winter_2027_predictions_v2.json');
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

          const pkgJson = readJsonSafe('package.json');
          const pkgVersion = String(pkgJson.version || '1.14.0');
          const openapi = {
            openapi: '3.1.0',
            info: {
              title: 'AnimeTop Honest CQI API',
              version: pkgVersion,
              description: 'Read-only static JSON, CSV & Parquet API providing zero-drift 5-platform anime rankings, two-model 5D blind ABSA profiles, SVG badges, and embed widgets.',
              license: { name: 'MIT', url: 'https://github.com/ArtemChik103/animetop/blob/master/LICENSE' },
            },
            servers: [{ url: urlBase }],
            paths: {
              '/api/v1/index.json': { get: { summary: 'API metadata and endpoint index', responses: { '200': { description: 'OK' } } } },
              '/api/v1/top50.json': { get: { summary: 'Top-50 All-Time anime by Honest CQI_rank', responses: { '200': { description: 'Array of ranked anime' } } } },
              '/api/v1/catalog.json': { get: { summary: 'Compact full catalog', responses: { '200': { description: 'Array of catalog entries' } } } },
              '/api/v1/catalog.csv': { get: { summary: 'Flat CSV export of the full catalog (UTF-8)', responses: { '200': { description: 'text/csv dataset' } } } },
              '/api/v1/catalog.parquet': { get: { summary: 'Apache Parquet export (Snappy) for pandas/Polars/DuckDB', responses: { '200': { description: 'Parquet binary' } } } },
              '/api/v1/lookup.json': { get: { summary: 'MAL ID -> CQI & 4-preset lookup map', responses: { '200': { description: 'Dictionary keyed by mal_id' } } } },
              '/api/v1/anilist-lookup.json': { get: { summary: 'AniList ID -> MAL ID map', responses: { '200': { description: 'Dictionary keyed by AniList ID' } } } },
              '/api/v1/east-lookup.json': { get: { summary: 'Bangumi / AniDB / Filmarks ID -> MAL ID maps', responses: { '200': { description: 'Platform ID maps' } } } },
              '/api/v1/anime/{mal_id}.json': {
                get: {
                  summary: 'Full Honest CQI profile for a title',
                  parameters: [{ name: 'mal_id', in: 'path', required: true, schema: { type: 'string' } }],
                  responses: { '200': { description: 'Title profile JSON' } },
                },
              },
              '/badge/{mal_id}.svg': {
                get: {
                  summary: 'Shields-style SVG rating badge',
                  parameters: [{ name: 'mal_id', in: 'path', required: true, schema: { type: 'string' } }],
                  responses: { '200': { description: 'SVG image' } },
                },
              },
              '/feed.xml': { get: { summary: 'RSS 2.0 feed of weekly movers and top titles', responses: { '200': { description: 'RSS XML' } } } },
              '/feed-gems.xml': { get: { summary: 'RSS 2.0 feed of Top-25 niche gems (<200K audience)', responses: { '200': { description: 'RSS XML' } } } },
              '/api/v1/summary.json': { get: { summary: 'Machine-readable Honest CQI validation & coverage summary', responses: { '200': { description: 'JSON summary' } } } },
              '/api/v1/reading.json': { get: { summary: 'Reading Edition Honest CQI catalog (manga, light novels, manhwa, manhua, web novels)', responses: { '200': { description: 'Array of ranked reading entries' } } } },
              '/api/v1/reading-lite.json': { get: { summary: 'Compact Reading Edition wire dataset (~500 KB)', responses: { '200': { description: 'Array of compact reading entries' } } } },
              '/api/v1/reading-summary.json': { get: { summary: 'Reading Edition category & platform coverage manifest', responses: { '200': { description: 'JSON summary' } } } },
              '/api/v1/reading-creators.json': { get: { summary: 'Reading Edition authors & artists index with Adaptation Delta', responses: { '200': { description: 'JSON creators report' } } } },
              '/api/v1/adaptation-paradox.json': { get: { summary: 'Cross-media studio and director adaptation delta audit (Anime CQI - Source CQI, EB-shrunk + regression-to-mean)', responses: { '200': { description: 'JSON studio/director adaptation report' } } } },
              '/api/v1/retro-2026.json': { get: { summary: '2026 Year in Review: seasonal Hype vs Honest CQI retrospective', responses: { '200': { description: 'JSON 2026 retrospective' } } } },
              '/api/v1/mal-sort-bias.json': { get: { summary: 'MAL page-1 sort=suggested vs chronological sort=newest bias audit', responses: { '200': { description: 'JSON bias audit report' } } } },
              '/api/v1/reading-absa-calibration.json': { get: { summary: '5-fold CV calibration audit of Reading Edition blind 2-model ABSA (Qwen vs Gemini)', responses: { '200': { description: 'JSON Reading ABSA calibration report' } } } },
              '/api/v1/reading-reaction-weights.json': { get: { summary: 'Empirical audit of 7-bucket MAL reaction weighting schemes on Reading Edition', responses: { '200': { description: 'JSON Reading reaction weights report' } } } },
              '/api/v1/reading-mal-sort-bias.json': { get: { summary: 'MAL sort=suggested vs sort=newest bias audit on Reading Edition capped titles', responses: { '200': { description: 'JSON Reading sort bias report' } } } },
              '/api/v1/reading-rev-ablation.json': { get: { summary: '2000x paired bootstrap ablation for EB-shrunk rev_adj on Reading Edition', responses: { '200': { description: 'JSON Reading rev_adj ablation report' } } } },
              '/api/v1/spring-2027-predictions.json': { get: { summary: 'Immutable SHA-256 frozen Spring 2027 pre-season t0 forecast (40 titles)', responses: { '200': { description: 'JSON Spring 2027 t0 forecast' } } } },
              '/api/v1/conformal-calibration.json': { get: { summary: '5-fold OOF split-conformal coverage calibration audit (West z vs East z)', responses: { '200': { description: 'JSON conformal calibration report' } } } },
              '/api/v1/absa-disagreement-root-cause.json': { get: { summary: 'Root-cause audit of Qwen vs Gemini blind ABSA disagreement across Anime and Reading', responses: { '200': { description: 'JSON disagreement root-cause report' } } } },
              '/api/v1/absa-arbitration.json': { get: { summary: 'Blind 3rd-model arbitration audit (openai/gpt-oss-120b) on high-disagreement ABSA titles (>1.5)', responses: { '200': { description: 'JSON arbitration validity report' } } } },
              '/api/v1/reaction-cqi-ablation.json': { get: { summary: '2000x paired bootstrap OOT ablation for MAL 7-bucket reaction weights in full CQI pipeline', responses: { '200': { description: 'JSON reaction CQI ablation report' } } } },
              '/api/v1/reading-cross-corpus-calibration.json': { get: { summary: '5-fold CV calibration audit removing the -1.164 raw cross-corpus shift between Reading and Anime ABSA', responses: { '200': { description: 'JSON cross-corpus calibration report' } } } },
              '/api/v1/reading-bangumi-absa-audit.json': { get: { summary: 'Blind 2-model ABSA audit of Reading entries backed by real Bangumi ZH reader comments', responses: { '200': { description: 'JSON Bangumi ZH ABSA audit' } } } },
              '/api/v1/reading-bangumi-within-title.json': { get: { summary: 'Stratified within-title shift calibration (Bangumi ZH ABSA vs MAL/AniList ABSA on the exact same titles with 95% bootstrap CI and 5-fold CV)', responses: { '200': { description: 'JSON within-title Bangumi calibration audit' } } } },
              '/api/v1/reading-bangumi-impact.json': { get: { summary: 'Paired before-vs-after impact audit of merging +271 real Bangumi scores into Reading Edition (626->897/1,024)', responses: { '200': { description: 'JSON Reading Bangumi impact report' } } } },
              '/api/v1/reading-vs-anime-inflation.json': { get: { summary: 'Cross-era score trends contrasting Reading Edition (1990s-2020s deflation) vs Anime (inflation)', responses: { '200': { description: 'JSON Reading vs Anime inflation report' } } } },
              '/api/v1/studio-genre-specialization.json': { get: { summary: 'Empirical Bayes Studio x Genre specialization matrix (77 studios, 721 pairs, k=4.0)', responses: { '200': { description: 'JSON studio-genre specialization report' } } } },
              '/api/v1/most-divisive.json': { get: { summary: 'Most divisive and culturally polarizing notable anime (1960-2026, East-West gap and ABSA MAE)', responses: { '200': { description: 'JSON most divisive anime report' } } } },
              '/api/v1/length-format.json': { get: { summary: 'Episode length, format, and sequel bias audit across 3,837 anime (1960-2026)', responses: { '200': { description: 'JSON length and format report' } } } },
              '/api/v1/franchise-sequel-decay.json': { get: { summary: 'Within-franchise paired sequel decay audit (216 franchises, 560 sequels vs own S1 root)', responses: { '200': { description: 'JSON franchise sequel decay report' } } } },
              '/api/v1/absa-impact.json': { get: { summary: 'Standardized Ridge + bootstrap 5D ABSA impact decomposition on E-W gap & MAL bias', responses: { '200': { description: 'JSON ABSA impact decomposition report' } } } },
              '/api/v1/lopo-ablation.json': { get: { summary: 'Leave-one-platform-out ablation across Anime (5 platforms) and Reading Edition (4 platforms)', responses: { '200': { description: 'JSON LOPO ablation report' } } } },
              '/api/v1/era-calibration-stability.json': { get: { summary: 'Cross-era calibration stability audit (<2001, 2001-2009, 2010-2019, 2020-2026) with 95% CIs', responses: { '200': { description: 'JSON era stability report' } } } },
              '/api/v1/bootstrap-ci.json': { get: { summary: 'Consolidated seeded percentile bootstrap 95% CIs (B=2000) for headline Honest CQI claims', responses: { '200': { description: 'JSON bootstrap CI summary' } } } },
              '/api/v1/summer-2027-t0.json': { get: { summary: 'Immutable SHA-256 frozen Summer 2027 pre-season t0 forecast', responses: { '200': { description: 'JSON Summer 2027 t0 forecast' } } } },
              '/api/v1/dataset-changelog.json': { get: { summary: 'Structured dataset version delta metrics for Hugging Face & Zenodo releases', responses: { '200': { description: 'JSON dataset changelog' } } } },
              '/api/v1/cron-health-digest.json': { get: { summary: 'Weekly Monday cron drift & Winter 2027 pre-flight SHA-256 health digest', responses: { '200': { description: 'JSON cron health digest' } } } },
              '/api/v1/rating-decay-oot-2022-2023.json': { get: { summary: 'Strict OOT evaluation of clean 2006-2019 Rating Decay Ridge weights on matured 2020-2023 cohorts', responses: { '200': { description: 'JSON 2022-2023 decay OOT report' } } } },
              '/api/v1/reading-format-calibration.json': { get: { summary: 'Cross-format calibration & 2,000x bootstrap 95% CIs across 5 Reading formats (JP/KR/CN)', responses: { '200': { description: 'JSON Reading format calibration report' } } } },
              '/api/v1/fall-2027-radar.json': { get: { summary: 'Fall 2027 upcoming anime pre-season radar from AniList GraphQL', responses: { '200': { description: 'JSON Fall 2027 radar' } } } },
              '/api/v1/bangumi-jp-impact.json': { get: { summary: 'Paired before-vs-after impact of v1.63 JP/CN Bangumi & Filmarks movie recoveries', responses: { '200': { description: 'JSON Bangumi JP & Filmarks impact report' } } } },
              '/api/v1/anime-bangumi-dedup.json': { get: { summary: 'Deduplication audit of shared bangumi_id collisions in anime bangumi_cache.json (v1.64)', responses: { '200': { description: 'JSON anime bangumi_id dedup report' } } } },
              '/api/v1/v164-audit-impact.json': { get: { summary: 'Paired before-vs-after impact of v1.64 dedup + Bangumi/Filmarks/AniDB backfill', responses: { '200': { description: 'JSON v1.64 audit impact report' } } } },
              '/api/v1/v165-audit-impact.json': { get: { summary: 'Paired before-vs-after impact of v1.65 obs=4 Bangumi/Filmarks/AniDB backfill', responses: { '200': { description: 'JSON v1.65 audit impact report' } } } },
              '/api/v1/v166-audit-impact.json': { get: { summary: 'Paired before-vs-after impact of v1.66 AniDB obs=4 priority & Bangumi/Filmarks backfill', responses: { '200': { description: 'JSON v1.66 audit impact report' } } } },
              '/api/v1/v167-audit-impact.json': { get: { summary: 'Paired before-vs-after impact of v1.67 blind 2M ABSA gap recovery & modern Filmarks pass', responses: { '200': { description: 'JSON v1.67 audit impact report' } } } },
              '/api/v1/year-2026-post-audit-diff.json': { get: { summary: 'Read-only Top-10 diff of audited year_2026 vs immutable retro_2026_final_snapshot.json', responses: { '200': { description: 'JSON year 2026 post-audit diff' } } } },
              '/api/v1/absa-disagreement.json': { get: { summary: 'Blind Qwen vs Gemini 5D ABSA disagreement audit', responses: { '200': { description: 'JSON ABSA disagreement report' } } } },
              '/api/v1/absa-affine-calibration.json': { get: { summary: 'Affine cross-model ABSA calibration report', responses: { '200': { description: 'JSON ABSA affine calibration report' } } } },
              '/api/v1/absa-weight-sweep.json': { get: { summary: 'ABSA weight sensitivity sweep audit', responses: { '200': { description: 'JSON ABSA weight sweep report' } } } },
              '/api/v1/cohort-aging.json': { get: { summary: 'Cross-cohort rating aging diagnostic report', responses: { '200': { description: 'JSON cohort aging report' } } } },
              '/api/v1/eb-vs-curator.json': { get: { summary: 'Empirical Bayes vs Curator preset comparison audit', responses: { '200': { description: 'JSON EB vs Curator report' } } } },
              '/api/v1/era-evolution.json': { get: { summary: 'Anime era evolution aggregate audit (1960-2026)', responses: { '200': { description: 'JSON era evolution report' } } } },
              '/api/v1/reading-absa-gap.json': { get: { summary: 'Reading Edition ABSA coverage gap audit', responses: { '200': { description: 'JSON Reading ABSA gap report' } } } },
              '/api/v1/reading-era-evolution.json': { get: { summary: 'Reading Edition era evolution report', responses: { '200': { description: 'JSON Reading era evolution report' } } } },
              '/api/v1/reading-validation.json': { get: { summary: 'Reading Edition statistical validation audit', responses: { '200': { description: 'JSON Reading validation report' } } } },
              '/api/v1/shrinkage-audit.json': { get: { summary: 'Empirical Bayes shrinkage factor audit', responses: { '200': { description: 'JSON shrinkage audit report' } } } },
              '/api/v1/signal-dilution.json': { get: { summary: 'Signal dilution diagnostic report across ranking terms', responses: { '200': { description: 'JSON signal dilution report' } } } },
              '/api/v1/spring-2027-eval.json': { get: { summary: 'Spring 2027 evaluation report', responses: { '200': { description: 'JSON Spring 2027 eval report' } } } },
              '/api/v1/winter-2027-eval.json': { get: { summary: 'Winter 2027 evaluation report', responses: { '200': { description: 'JSON Winter 2027 eval report' } } } },
              '/api/v1/retro-2026-final.json': { get: { summary: 'SHA-256 frozen End-of-Year 2026 Final Snapshot', responses: { '200': { description: 'JSON frozen 2026 snapshot' } } } },
              '/api/v1/spring-2027-audit.json': { get: { summary: 'Non-destructive studio & prequel audit companion to immutable Spring 2027 t0 forecast', responses: { '200': { description: 'JSON Spring 2027 audit' } } } },
              '/api/v1/ranking-sensitivity.json': { get: { summary: 'Pairwise Top-100 overlap, Jaccard & Spearman rho across 6 ranking lenses', responses: { '200': { description: 'JSON ranking sensitivity matrix' } } } },
              '/api/v1/absa-arbitration-list.json': { get: { summary: 'Enriched list of all 308 3-model blind arbitrated disputes', responses: { '200': { description: 'JSON arbitration disputes list' } } } },
              '/api/v1/absa-arbitration-lookup.json': { get: { summary: 'Compact MAL ID -> 3M arbitration verdict lookup map', responses: { '200': { description: 'JSON arbitration lookup map' } } } },
              '/api/v1/absa-dispute-rates.json': { get: { summary: 'Normalized Fisher odds-ratio analysis of ABSA disputes by genre and decade', responses: { '200': { description: 'JSON dispute odds-ratio report' } } } },
              '/winter-2027.ics': { get: { summary: 'iCalendar (.ics) subscription for Winter 2027 Forecast vs Reality checkpoints', responses: { '200': { description: 'text/calendar ICS file' } } } },
              '/api/v1/reading.csv': { get: { summary: 'Reading Edition flat UTF-8 CSV table (1,024 rows)', responses: { '200': { description: 'text/csv dataset' } } } },
              '/api/v1/reading.parquet': { get: { summary: 'Reading Edition Apache Parquet dataset (1,024 rows)', responses: { '200': { description: 'Apache Parquet binary' } } } },
              '/api/v1/winter-2027-lookup.json': { get: { summary: 'Compact Winter 2027 pre-season forecast lookup (t0 & v2 EB) keyed by MAL/AniList ID', responses: { '200': { description: 'JSON lookup map' } } } },
              '/llms.txt': { get: { summary: 'Plain-text project brief for AI/research tools', responses: { '200': { description: 'text/plain summary' } } } },
            },
          };
          fs.writeFileSync(path.join(apiDir, 'openapi.json'), JSON.stringify(openapi, null, 2), 'utf-8');

          // Emit compact machine-readable summary.json
          const ootSafe = readJsonSafe('data/oot_ablation_report.json');
          const absaSafe = readJsonSafe('data/absa_calibration_report.json');
          const imSafe = readJsonSafe('data/absa_inter_model_report.json');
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
                links: {
                  parquet: `${urlBase}/api/v1/catalog.parquet`,
                  csv: `${urlBase}/api/v1/catalog.csv`,
                  openapi: `${urlBase}/api/v1/openapi.json`,
                  llms_txt: `${urlBase}/llms.txt`,
                  rss_movers: `${urlBase}/feed.xml`,
                  rss_gems: `${urlBase}/feed-gems.xml`,
                  reading_vs_anime_inflation: `${urlBase}/api/v1/reading-vs-anime-inflation.json`,
                  studio_genre_specialization: `${urlBase}/api/v1/studio-genre-specialization.json`,
                  most_divisive: `${urlBase}/api/v1/most-divisive.json`,
                  length_format: `${urlBase}/api/v1/length-format.json`,
                  franchise_sequel_decay: `${urlBase}/api/v1/franchise-sequel-decay.json`,
                  absa_impact: `${urlBase}/api/v1/absa-impact.json`,
                  lopo_ablation: `${urlBase}/api/v1/lopo-ablation.json`,
                  era_calibration_stability: `${urlBase}/api/v1/era-calibration-stability.json`,
                  bootstrap_ci: `${urlBase}/api/v1/bootstrap-ci.json`,
                  summer_2027_t0: `${urlBase}/api/v1/summer-2027-t0.json`,
                  dataset_changelog: `${urlBase}/api/v1/dataset-changelog.json`,
                  cron_health_digest: `${urlBase}/api/v1/cron-health-digest.json`,
                  rating_decay_oot_2022_2023: `${urlBase}/api/v1/rating-decay-oot-2022-2023.json`,
                  reading_format_calibration: `${urlBase}/api/v1/reading-format-calibration.json`,
                  fall_2027_radar: `${urlBase}/api/v1/fall-2027-radar.json`,
                  bangumi_jp_impact: `${urlBase}/api/v1/bangumi-jp-impact.json`,
                  anime_bangumi_dedup: `${urlBase}/api/v1/anime-bangumi-dedup.json`,
                  v164_audit_impact: `${urlBase}/api/v1/v164-audit-impact.json`,
                  v165_audit_impact: `${urlBase}/api/v1/v165-audit-impact.json`,
                  v166_audit_impact: `${urlBase}/api/v1/v166-audit-impact.json`,
                  v167_audit_impact: `${urlBase}/api/v1/v167-audit-impact.json`,
                  year_2026_post_audit_diff: `${urlBase}/api/v1/year-2026-post-audit-diff.json`,
                },
              },
              null,
              2
            ),
            'utf-8'
          );
        }

        // Remove build-time-only full catalog_index.json (~9.4 MB) from deployed dist/data/
        const distCatIdx = path.join(distDir, 'data', 'catalog_index.json');
        if (fs.existsSync(distCatIdx)) {
          fs.unlinkSync(distCatIdx);
          console.log('[optimizeDistAssets] Excluded build-time catalog_index.json from dist/data/.');
        }

        // Emit slim minified collections_lite/*.json for fast dashboard switching (modal-only fields hydrate lazily via /api/v1/anime/{id}.json)
        const distCollDir = path.join(distDir, 'data', 'collections');
        const distCollLiteDir = path.join(distDir, 'data', 'collections_lite');
        if (fs.existsSync(distCollDir)) {
          fs.mkdirSync(distCollLiteDir, { recursive: true });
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
          ];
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
            const PRESET_LITE_KEYS = ['cqi', 'cqi_rank', 'delta', 'ci_95', 'rev_adj', 'west_share', 'east_share'];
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
            // Strip full dist/data/collections/ (~52.6 MB): App.svelte loads collections_lite/,
            // and Astro SSR / OG cards / feeds read public/data/collections/ at build time.
            fs.rmSync(distCollDir, { recursive: true, force: true });
            console.log('[optimizeDistAssets] Excluded duplicate full dist/data/collections/ from Pages bundle.');
          }
        }

        // Generate 1200x630 OpenGraph JPEG cards into dist/og/ (skippable via SKIP_OG=1 for intermediate subpath QA builds)
        if (process.env.SKIP_OG === '1') {
          console.log('[optimizeDistAssets] SKIP_OG=1 set; skipping OG card generation.');
        } else {
          try {
            execFileSync('python', [path.resolve('scripts/generate_og_cards.py')], { stdio: 'inherit' });
          } catch (err) {
            console.warn('[optimizeDistAssets] OG card generation skipped:', err?.message || err);
          }
        }

        // Deduplicate Astro's identical ~4.9 KB inline `astro-island` runtime across 11,054 HTML pages
        // into one cacheable dist/_astro/astro-island-rt.js file (saves ~54 MB on GitHub Pages!).
        const islandMarker = "customElements.define(`astro-island`,o)";
        const islandMarkerAlt = 'customElements.define("astro-island",o)';
        let islandScriptText = null;
        let islandCount = 0;
        let islandSavedBytes = 0;
        const rtFileName = 'astro-island-rt.js';
        const rtTag = `<script src="${BASE_PREFIX}/_astro/${rtFileName}"></script>`;
        const islandWalk = (dirPath) => {
          for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
            const full = path.join(dirPath, entry.name);
            if (entry.isDirectory()) {
              islandWalk(full);
            } else if (entry.name.endsWith('.html')) {
              const html = fs.readFileSync(full, 'utf-8');
              if (!html.includes(islandMarker) && !html.includes(islandMarkerAlt)) continue;
              const next = html.replace(/<script>((?:(?!<\/script>)[\s\S])*?customElements\.define\([`"]astro-island[`"],o\)\}{1,3}\)\(\);)<\/script>/, (fullMatch, body) => {
                if (islandScriptText === null) {
                  islandScriptText = body;
                } else if (islandScriptText !== body) {
                  return fullMatch;
                }
                islandCount += 1;
                islandSavedBytes += Buffer.byteLength(fullMatch, 'utf-8') - Buffer.byteLength(rtTag, 'utf-8');
                return rtTag;
              });
              if (next !== html) fs.writeFileSync(full, next, 'utf-8');
            }
          }
        };
        islandWalk(distDir);
        if (islandScriptText && islandCount > 0) {
          const astroOutDir = path.join(distDir, '_astro');
          fs.mkdirSync(astroOutDir, { recursive: true });
          fs.writeFileSync(path.join(astroOutDir, rtFileName), islandScriptText, 'utf-8');
          console.log(`[optimizeDistAssets] Externalized astro-island runtime across ${islandCount} HTML pages (-${(islandSavedBytes / 1048576).toFixed(2)} MB).`);
        }

        // Note: sitemap.xml is generated dynamically by src/pages/sitemap.xml.ts (includes /retro-2026/ & /reading/[id]/).
      },
    },
  };
}

// https://astro.build/config
export default defineConfig({
  base: process.env.ASTRO_BASE || '/',
  publicDir: BUILD_PUBLIC_DIR,
  integrations: [svelte(), optimizeDistAssets()],
  output: 'static',
  server: {
    host: '127.0.0.1',
    port: 4321,
  },
  preview: {
    host: '127.0.0.1',
    port: 4321,
  },
  vite: {
    plugins: [tailwindcss()],
  },
});
