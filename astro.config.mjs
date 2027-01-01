import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';
import svelte from '@astrojs/svelte';
import tailwindcss from '@tailwindcss/vite';
import { emitApiV1 } from './scripts/emit_api_v1.mjs';
import { emitCollectionsLite, externalizeAstroIslandRuntime } from './scripts/optimize_dist_assets.mjs';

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

        // Emit Static JSON API v1, SVG badges, OpenAPI 3.1.0, and summary.json via scripts/emit_api_v1.mjs
        // Declarative endpoint registries stay here as the single source of truth.
        const siteOrigin = (process.env.SITE_URL || 'https://artemchik103.github.io').replace(/\/+$/, '');
        const urlBase = `${siteOrigin}${BASE_PREFIX}`;
        const indexEndpoints = {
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
          v168_audit_impact: `${urlBase}/api/v1/v168-audit-impact.json`,
          v169_audit_impact: `${urlBase}/api/v1/v169-audit-impact.json`,
          v170_audit_impact: `${urlBase}/api/v1/v170-audit-impact.json`,
          v171_audit_impact: `${urlBase}/api/v1/v171-audit-impact.json`,
          v172_audit_impact: `${urlBase}/api/v1/v172-audit-impact.json`,
          year_2026_post_audit_diff: `${urlBase}/api/v1/year-2026-post-audit-diff.json`,
          missing_platform_bias: `${urlBase}/api/v1/missing-platform-bias.json`,
          rev_sensitivity_classic_gaps: `${urlBase}/api/v1/rev-sensitivity-classic-gaps.json`,
          studio_source_selection_bias: `${urlBase}/api/v1/studio-source-selection-bias.json`,
          genre_adaptation_matrix: `${urlBase}/api/v1/genre-adaptation-matrix.json`,
          east_west_decade_shift: `${urlBase}/api/v1/east-west-decade-shift.json`,
        east_west_absa_drivers: `${urlBase}/api/v1/east-west-absa-drivers.json`,
        v173_audit_impact: `${urlBase}/api/v1/v173-audit-impact.json`,
        reading_status_and_decade_shift: `${urlBase}/api/v1/reading-status-and-decade-shift.json`,
        v174_audit_impact: `${urlBase}/api/v1/v174-audit-impact.json`,
        east_west_absa_controlled: `${urlBase}/api/v1/east-west-absa-controlled.json`,
        reading_status_controlled: `${urlBase}/api/v1/reading-status-controlled.json`,
        mnar_sensitivity_bounds: `${urlBase}/api/v1/mnar-sensitivity-bounds.json`,
        rev_adj_oot_validation: `${urlBase}/api/v1/rev-adj-oot-validation.json`,
        rev_adj_2020s_ablation: `${urlBase}/api/v1/rev-adj-2020s-ablation.json`,
        adaptation_2027_v3_shadow: `${urlBase}/api/v1/adaptation-2027-v3-shadow.json`,
        platform_pilot_report: `${urlBase}/api/v1/platform-pilot-report.json`,
        absa_ceiling_report: `${urlBase}/api/v1/absa-ceiling-report.json`,
        v175_audit_impact: `${urlBase}/api/v1/v175-audit-impact.json`,
        franchise_sequel_controlled: `${urlBase}/api/v1/franchise-sequel-controlled.json`,
        remake_comparison_audit: `${urlBase}/api/v1/remake-comparison-audit.json`,
        rev_adj_age_curve: `${urlBase}/api/v1/rev-adj-age-curve.json`,
        reading_web_novel_ceiling: `${urlBase}/api/v1/reading-web-novel-ceiling.json`,
        rev_adj_v2_shadow_age_gate: `${urlBase}/api/v1/rev-adj-v2-shadow-age-gate.json`,
        studio_length_controlled: `${urlBase}/api/v1/studio-length-controlled.json`,
        adaptation_gap_controlled: `${urlBase}/api/v1/adaptation-gap-controlled.json`,
        obs_gain_natural_experiment: `${urlBase}/api/v1/obs-gain-natural-experiment.json`,
        winter_2026_1yr_decay: `${urlBase}/api/v1/winter-2026-1yr-decay.json`,
        platform_composition_audit: `${urlBase}/api/v1/platform-composition-audit.json`,
        studio_olm_lofo_audit: `${urlBase}/api/v1/studio-olm-lofo-audit.json`,
        v2_shadow_catalog_diff: `${urlBase}/api/v1/v2-shadow-catalog-diff.json`,
        bangumi_missingness_taxonomy: `${urlBase}/api/v1/bangumi-missingness-taxonomy.json`,
        reading_platform_composition: `${urlBase}/api/v1/reading-platform-composition.json`,
        rev_adj_newest_vs_suggested: `${urlBase}/api/v1/rev-adj-newest-vs-suggested.json`,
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
        };
        const apiMirrorPairs = [
          ['reading_catalog.json', 'reading.json'],
          ['reading_lite.json', 'reading-lite.json'],
          ['reading_manifest.json', 'reading-summary.json'],
          ['reading_creators_report.json', 'reading-creators.json'],
          ['adaptation_paradox_report.json', 'adaptation-paradox.json'],
          ['retro_2026_report.json', 'retro-2026.json'],
          ['mal_sort_bias_report.json', 'mal-sort-bias.json'],
          ['reading_absa_calibration_report.json', 'reading-absa-calibration.json'],
          ['reading_reaction_weights_report.json', 'reading-reaction-weights.json'],
          ['reading_mal_sort_bias_report.json', 'reading-mal-sort-bias.json'],
          ['reading_rev_ablation_report.json', 'reading-rev-ablation.json'],
          ['reading.csv', 'reading.csv'],
          ['reading.parquet', 'reading.parquet'],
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
          ['v168_audit_impact_report.json', 'v168-audit-impact.json'],
          ['v169_audit_impact_report.json', 'v169-audit-impact.json'],
          ['v170_audit_impact_report.json', 'v170-audit-impact.json'],
          ['v171_audit_impact_report.json', 'v171-audit-impact.json'],
          ['v172_audit_impact_report.json', 'v172-audit-impact.json'],
          ['year_2026_post_audit_diff.json', 'year-2026-post-audit-diff.json'],
          ['missing_platform_bias_report.json', 'missing-platform-bias.json'],
          ['rev_sensitivity_and_classic_gaps.json', 'rev-sensitivity-classic-gaps.json'],
          ['studio_source_selection_bias.json', 'studio-source-selection-bias.json'],
          ['genre_adaptation_matrix.json', 'genre-adaptation-matrix.json'],
          ['east_west_decade_shift.json', 'east-west-decade-shift.json'],
    ['east_west_absa_drivers.json', 'east-west-absa-drivers.json'],
    ['v173_audit_impact_report.json', 'v173-audit-impact.json'],
    ['reading_status_and_decade_shift.json', 'reading-status-and-decade-shift.json'],
    ['v174_audit_impact_report.json', 'v174-audit-impact.json'],
    ['east_west_absa_controlled.json', 'east-west-absa-controlled.json'],
    ['reading_status_controlled.json', 'reading-status-controlled.json'],
    ['mnar_sensitivity_bounds.json', 'mnar-sensitivity-bounds.json'],
    ['rev_adj_oot_validation.json', 'rev-adj-oot-validation.json'],
    ['rev_adj_2020s_ablation.json', 'rev-adj-2020s-ablation.json'],
    ['adaptation_2027_predictions_v3_shadow.json', 'adaptation-2027-v3-shadow.json'],
    ['platform_pilot_report.json', 'platform-pilot-report.json'],
    ['absa_ceiling_report.json', 'absa-ceiling-report.json'],
    ['v175_audit_impact_report.json', 'v175-audit-impact.json'],
    ['franchise_sequel_controlled.json', 'franchise-sequel-controlled.json'],
    ['remake_comparison_audit.json', 'remake-comparison-audit.json'],
    ['rev_adj_age_curve.json', 'rev-adj-age-curve.json'],
    ['reading_web_novel_ceiling.json', 'reading-web-novel-ceiling.json'],
    ['rev_adj_v2_shadow_age_gate.json', 'rev-adj-v2-shadow-age-gate.json'],
    ['studio_length_controlled.json', 'studio-length-controlled.json'],
    ['adaptation_gap_controlled.json', 'adaptation-gap-controlled.json'],
    ['obs_gain_natural_experiment.json', 'obs-gain-natural-experiment.json'],
    ['winter_2026_1yr_decay.json', 'winter-2026-1yr-decay.json'],
    ['platform_composition_audit.json', 'platform-composition-audit.json'],
    ['studio_olm_lofo_audit.json', 'studio-olm-lofo-audit.json'],
    ['v2_shadow_catalog_diff.json', 'v2-shadow-catalog-diff.json'],
    ['bangumi_missingness_taxonomy.json', 'bangumi-missingness-taxonomy.json'],
    ['reading_platform_composition.json', 'reading-platform-composition.json'],
    ['rev_adj_newest_vs_suggested.json', 'rev-adj-newest-vs-suggested.json'],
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
        ];
        const openapiPaths = {
          '/api/v1/index.json': { get: { summary: 'API metadata and endpoint index', responses: { '200': { description: 'OK' } } } },
          '/api/v1/top50.json': { get: { summary: 'Top-50 All-Time anime by Honest CQI_rank', responses: { '200': { description: 'Array of ranked anime' } } } },
          '/api/v1/catalog.json': { get: { summary: 'Compact full catalog', responses: { '200': { description: 'Array of catalog entries' } } } },
          '/api/v1/catalog.csv': { get: { summary: 'Flat CSV export of the full catalog (UTF-8)', responses: { '200': { description: 'text/csv dataset' } } } },
          '/api/v1/catalog.parquet': { get: { summary: 'Apache Parquet export (Snappy)', responses: { '200': { description: 'Parquet binary' } } } },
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
          '/api/v1/summary.json': { get: { summary: 'Honest CQI validation & coverage summary', responses: { '200': { description: 'JSON summary' } } } },
          '/api/v1/reading.json': { get: { summary: 'Reading Edition Honest CQI catalog', responses: { '200': { description: 'Array of ranked reading entries' } } } },
          '/api/v1/reading-lite.json': { get: { summary: 'Compact Reading Edition wire dataset', responses: { '200': { description: 'Array of compact reading entries' } } } },
          '/api/v1/reading-summary.json': { get: { summary: 'Reading Edition coverage manifest', responses: { '200': { description: 'JSON summary' } } } },
          '/api/v1/reading-creators.json': { get: { summary: 'Reading Edition authors & artists index', responses: { '200': { description: 'JSON creators report' } } } },
          '/api/v1/adaptation-paradox.json': { get: { summary: 'Cross-media studio & director adaptation delta audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/retro-2026.json': { get: { summary: '2026 Year in Review retrospective', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/mal-sort-bias.json': { get: { summary: 'MAL sort=suggested vs sort=newest bias audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-absa-calibration.json': { get: { summary: 'Reading Edition 5-fold CV ABSA calibration', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-reaction-weights.json': { get: { summary: 'Reading Edition MAL reaction weights audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-mal-sort-bias.json': { get: { summary: 'Reading Edition MAL sort bias audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-rev-ablation.json': { get: { summary: 'Reading Edition rev_adj bootstrap ablation', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/spring-2027-predictions.json': { get: { summary: 'Frozen Spring 2027 pre-season t0 forecast', responses: { '200': { description: 'JSON forecast' } } } },
          '/api/v1/conformal-calibration.json': { get: { summary: '5-fold OOF split-conformal calibration audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/absa-disagreement-root-cause.json': { get: { summary: 'Qwen vs Gemini ABSA disagreement root-cause audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/absa-arbitration.json': { get: { summary: 'Blind 3rd-model ABSA arbitration report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reaction-cqi-ablation.json': { get: { summary: 'MAL reaction weights OOT ablation', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-cross-corpus-calibration.json': { get: { summary: 'Cross-corpus Reading vs Anime ABSA calibration', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-bangumi-absa-audit.json': { get: { summary: 'Reading Bangumi ZH blind 2M ABSA audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-bangumi-within-title.json': { get: { summary: 'Within-title Bangumi ZH calibration audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-bangumi-impact.json': { get: { summary: 'Reading +271 Bangumi scores impact audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-vs-anime-inflation.json': { get: { summary: 'Reading vs Anime cross-era trend contrast', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/studio-genre-specialization.json': { get: { summary: 'EB Studio x Genre specialization matrix', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/most-divisive.json': { get: { summary: 'Most divisive notable anime (1960-2026)', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/length-format.json': { get: { summary: 'Episode length, format & sequel bias audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/franchise-sequel-decay.json': { get: { summary: 'Within-franchise paired sequel decay audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/absa-impact.json': { get: { summary: '5D ABSA impact decomposition report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/lopo-ablation.json': { get: { summary: 'Leave-one-platform-out ablation', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/era-calibration-stability.json': { get: { summary: 'Cross-era calibration stability audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/bootstrap-ci.json': { get: { summary: 'Seeded bootstrap 95% CIs (B=2000)', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/summer-2027-t0.json': { get: { summary: 'Frozen Summer 2027 pre-season t0 forecast', responses: { '200': { description: 'JSON forecast' } } } },
          '/api/v1/dataset-changelog.json': { get: { summary: 'Dataset version delta metrics', responses: { '200': { description: 'JSON changelog' } } } },
          '/api/v1/cron-health-digest.json': { get: { summary: 'Weekly Monday cron drift & health digest', responses: { '200': { description: 'JSON digest' } } } },
          '/api/v1/rating-decay-oot-2022-2023.json': { get: { summary: 'OOT Rating Decay evaluation on 2020-2023 cohorts', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-format-calibration.json': { get: { summary: 'Cross-format calibration across 5 Reading formats', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/fall-2027-radar.json': { get: { summary: 'Fall 2027 pre-season radar from AniList GraphQL', responses: { '200': { description: 'JSON radar' } } } },
          '/api/v1/bangumi-jp-impact.json': { get: { summary: 'v1.63 JP/CN Bangumi & Filmarks impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/anime-bangumi-dedup.json': { get: { summary: 'v1.64 anime bangumi_id dedup audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v164-audit-impact.json': { get: { summary: 'v1.64 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v165-audit-impact.json': { get: { summary: 'v1.65 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v166-audit-impact.json': { get: { summary: 'v1.66 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v167-audit-impact.json': { get: { summary: 'v1.67 blind 2M ABSA & Filmarks impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v168-audit-impact.json': { get: { summary: 'v1.68 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v169-audit-impact.json': { get: { summary: 'v1.69 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v170-audit-impact.json': { get: { summary: 'v1.70 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v171-audit-impact.json': { get: { summary: 'v1.71 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/v172-audit-impact.json': { get: { summary: 'v1.72 audit impact report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/year-2026-post-audit-diff.json': { get: { summary: 'Read-only Top-10 diff vs frozen retro_2026_final_snapshot.json', responses: { '200': { description: 'JSON diff' } } } },
          '/api/v1/missing-platform-bias.json': { get: { summary: '2000x bootstrap missing-platform observation bias audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/rev-sensitivity-classic-gaps.json': { get: { summary: 'Review-retention ON/OFF sensitivity & Top-50 pre-2000 classic gap shortlist', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/studio-source-selection-bias.json': { get: { summary: '2000x bootstrap studio source-selection bias vs execution lift audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/genre-adaptation-matrix.json': { get: { summary: '2000x bootstrap genre and source-medium adaptation delta matrix', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/east-west-decade-shift.json': { get: { summary: '60-year East-West cultural Z-gap reversal audit (1960s-2020s, 2000x bootstrap)', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/east-west-absa-drivers.json': { get: { summary: 'Blind 5D ABSA Ridge drivers of East-West gap across eras (1960s-2020s, 2000x bootstrap)', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/v173-audit-impact.json': { get: { summary: 'v1.73 audit impact report', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/reading-status-and-decade-shift.json': { get: { summary: 'Reading Edition East-West decade shift and completion status bias audit (2000x bootstrap)', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/v174-audit-impact.json': { get: { summary: 'v1.74 audit impact report', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/east-west-absa-controlled.json': { get: { summary: 'Controlled multivariate OLS audit of blind 5D ABSA drivers (HC3 + cluster bootstrap + permutation)', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/reading-status-controlled.json': { get: { summary: 'Reading Edition Simpson paradox and right-censoring decomposition', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/mnar-sensitivity-bounds.json': { get: { summary: 'IPW weighting and MNAR +/-0.50 SD sensitivity bounds for missing East platforms', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/rev-adj-oot-validation.json': { get: { summary: 'East-blind holdout evaluation of rev_adj variants by era', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/rev-adj-2020s-ablation.json': { get: { summary: 'Six-variant ablation of rev_adj policies in 2020s vs pre-2020', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/adaptation-2027-v3-shadow.json': { get: { summary: 'Shadow v3 genre EB adaptation forecast (frozen t0 unchanged)', responses: { '200': { description: 'JSON forecast' } } } },
    '/api/v1/platform-pilot-report.json': { get: { summary: 'Wikidata cross-ID adoption, AOD 2026-27 check, and platform pilot decisions', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/absa-ceiling-report.json': { get: { summary: 'Remaining real-data ceilings across Anime ABSA 0M and Reading web_novel', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/v175-audit-impact.json': { get: { summary: 'v1.75 audit impact report', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/franchise-sequel-controlled.json': { get: { summary: 'Controlled within-franchise sequel decay OLS + cluster bootstrap (n=563)', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/remake-comparison-audit.json': { get: { summary: 'Paired Remake vs Original audit across 16 iconic anime pairs', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/rev-adj-age-curve.json': { get: { summary: 'East-blind rev_adj accuracy across release-age buckets (0-2y..26+y)', responses: { '200': { description: 'JSON report' } } } },
    '/api/v1/reading-web-novel-ceiling.json': { get: { summary: 'Reading Edition web_novel and no_absa local coverage ceiling', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/absa-disagreement.json': { get: { summary: 'Blind Qwen vs Gemini ABSA disagreement audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/absa-affine-calibration.json': { get: { summary: 'Affine cross-model ABSA calibration report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/absa-weight-sweep.json': { get: { summary: 'ABSA weight sensitivity sweep audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/cohort-aging.json': { get: { summary: 'Cross-cohort rating aging diagnostic', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/eb-vs-curator.json': { get: { summary: 'EB vs Curator preset comparison audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/era-evolution.json': { get: { summary: 'Anime era evolution aggregate audit (1960-2026)', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-absa-gap.json': { get: { summary: 'Reading Edition ABSA coverage gap audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-era-evolution.json': { get: { summary: 'Reading Edition era evolution report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/reading-validation.json': { get: { summary: 'Reading Edition statistical validation audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/shrinkage-audit.json': { get: { summary: 'Empirical Bayes shrinkage factor audit', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/signal-dilution.json': { get: { summary: 'Signal dilution diagnostic report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/spring-2027-eval.json': { get: { summary: 'Spring 2027 evaluation report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/winter-2027-eval.json': { get: { summary: 'Winter 2027 evaluation report', responses: { '200': { description: 'JSON report' } } } },
          '/api/v1/retro-2026-final.json': { get: { summary: 'Frozen End-of-Year 2026 Final Snapshot', responses: { '200': { description: 'JSON snapshot' } } } },
          '/api/v1/spring-2027-audit.json': { get: { summary: 'Spring 2027 studio & prequel audit', responses: { '200': { description: 'JSON audit' } } } },
          '/api/v1/ranking-sensitivity.json': { get: { summary: 'Pairwise Top-100 ranking sensitivity matrix', responses: { '200': { description: 'JSON matrix' } } } },
          '/api/v1/absa-arbitration-list.json': { get: { summary: 'List of 308 3-model arbitrated disputes', responses: { '200': { description: 'JSON list' } } } },
          '/api/v1/absa-arbitration-lookup.json': { get: { summary: 'MAL ID -> 3M arbitration verdict lookup', responses: { '200': { description: 'JSON map' } } } },
          '/api/v1/absa-dispute-rates.json': { get: { summary: 'Fisher odds-ratio ABSA dispute analysis', responses: { '200': { description: 'JSON report' } } } },
          '/winter-2027.ics': { get: { summary: 'iCalendar subscription for Winter 2027 checkpoints', responses: { '200': { description: 'text/calendar ICS file' } } } },
          '/api/v1/reading.csv': { get: { summary: 'Reading Edition flat CSV table', responses: { '200': { description: 'text/csv dataset' } } } },
          '/api/v1/reading.parquet': { get: { summary: 'Reading Edition Apache Parquet dataset', responses: { '200': { description: 'Parquet binary' } } } },
          '/api/v1/winter-2027-lookup.json': { get: { summary: 'Winter 2027 forecast lookup keyed by MAL/AniList ID', responses: { '200': { description: 'JSON map' } } } },
          '/llms.txt': { get: { summary: 'Plain-text project brief for AI/research tools', responses: { '200': { description: 'text/plain summary' } } } },
        };
        const summaryLinks = {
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
          v168_audit_impact: `${urlBase}/api/v1/v168-audit-impact.json`,
          v169_audit_impact: `${urlBase}/api/v1/v169-audit-impact.json`,
          v170_audit_impact: `${urlBase}/api/v1/v170-audit-impact.json`,
          v171_audit_impact: `${urlBase}/api/v1/v171-audit-impact.json`,
          v172_audit_impact: `${urlBase}/api/v1/v172-audit-impact.json`,
          year_2026_post_audit_diff: `${urlBase}/api/v1/year-2026-post-audit-diff.json`,
          missing_platform_bias: `${urlBase}/api/v1/missing-platform-bias.json`,
          rev_sensitivity_classic_gaps: `${urlBase}/api/v1/rev-sensitivity-classic-gaps.json`,
          studio_source_selection_bias: `${urlBase}/api/v1/studio-source-selection-bias.json`,
          genre_adaptation_matrix: `${urlBase}/api/v1/genre-adaptation-matrix.json`,
          east_west_decade_shift: `${urlBase}/api/v1/east-west-decade-shift.json`,
        east_west_absa_drivers: `${urlBase}/api/v1/east-west-absa-drivers.json`,
        v173_audit_impact: `${urlBase}/api/v1/v173-audit-impact.json`,
        reading_status_and_decade_shift: `${urlBase}/api/v1/reading-status-and-decade-shift.json`,
        v174_audit_impact: `${urlBase}/api/v1/v174-audit-impact.json`,
        east_west_absa_controlled: `${urlBase}/api/v1/east-west-absa-controlled.json`,
        reading_status_controlled: `${urlBase}/api/v1/reading-status-controlled.json`,
        mnar_sensitivity_bounds: `${urlBase}/api/v1/mnar-sensitivity-bounds.json`,
        rev_adj_oot_validation: `${urlBase}/api/v1/rev-adj-oot-validation.json`,
        rev_adj_2020s_ablation: `${urlBase}/api/v1/rev-adj-2020s-ablation.json`,
        adaptation_2027_v3_shadow: `${urlBase}/api/v1/adaptation-2027-v3-shadow.json`,
        platform_pilot_report: `${urlBase}/api/v1/platform-pilot-report.json`,
        absa_ceiling_report: `${urlBase}/api/v1/absa-ceiling-report.json`,
        v175_audit_impact: `${urlBase}/api/v1/v175-audit-impact.json`,
        franchise_sequel_controlled: `${urlBase}/api/v1/franchise-sequel-controlled.json`,
        remake_comparison_audit: `${urlBase}/api/v1/remake-comparison-audit.json`,
        rev_adj_age_curve: `${urlBase}/api/v1/rev-adj-age-curve.json`,
        reading_web_novel_ceiling: `${urlBase}/api/v1/reading-web-novel-ceiling.json`,
        rev_adj_v2_shadow_age_gate: `${urlBase}/api/v1/rev-adj-v2-shadow-age-gate.json`,
        studio_length_controlled: `${urlBase}/api/v1/studio-length-controlled.json`,
        adaptation_gap_controlled: `${urlBase}/api/v1/adaptation-gap-controlled.json`,
        obs_gain_natural_experiment: `${urlBase}/api/v1/obs-gain-natural-experiment.json`,
        winter_2026_1yr_decay: `${urlBase}/api/v1/winter-2026-1yr-decay.json`,
        platform_composition_audit: `${urlBase}/api/v1/platform-composition-audit.json`,
        studio_olm_lofo_audit: `${urlBase}/api/v1/studio-olm-lofo-audit.json`,
        v2_shadow_catalog_diff: `${urlBase}/api/v1/v2-shadow-catalog-diff.json`,
        bangumi_missingness_taxonomy: `${urlBase}/api/v1/bangumi-missingness-taxonomy.json`,
        reading_platform_composition: `${urlBase}/api/v1/reading-platform-composition.json`,
        rev_adj_newest_vs_suggested: `${urlBase}/api/v1/rev-adj-newest-vs-suggested.json`,
        };
        emitApiV1({
          distDir,
          publicCollDir,
          urlBase,
          apiMirrorPairs,
          indexEndpoints,
          openapiPaths,
          summaryLinks,
        });

        // Remove build-time-only full catalog_index.json (~9.4 MB) from deployed dist/data/
        const distCatIdx = path.join(distDir, 'data', 'catalog_index.json');
        if (fs.existsSync(distCatIdx)) {
          fs.unlinkSync(distCatIdx);
          console.log('[optimizeDistAssets] Excluded build-time catalog_index.json from dist/data/.');
        }

        // Emit slim minified collections_lite/*.json and exclude duplicate dist/data/collections/.
        emitCollectionsLite(distDir);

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

        // Deduplicate Astro's identical inline `astro-island` runtime across HTML pages.
        externalizeAstroIslandRuntime(distDir, BASE_PREFIX);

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
