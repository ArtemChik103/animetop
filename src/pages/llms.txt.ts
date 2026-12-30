import pkg from '../../package.json';
import catalogIndex from '../../public/data/catalog_index.json';
import manifest from '../../public/data/collections_manifest.json';
import readingManifest from '../../public/data/reading_manifest.json';
import oot from '../../data/oot_ablation_report.json';
import absaAudit from '../../data/absa_calibration_report.json';
import interModel from '../../data/absa_inter_model_report.json';
import decadeInf from '../../public/data/decade_inflation_report.json';
import adaptIdx from '../../public/data/studio_adaptation_index.json';
import decayReport from '../../public/data/rating_decay_report.json';
import lopoReport from '../../public/data/lopo_ablation_report.json';
import eraStability from '../../public/data/era_calibration_stability_report.json';
import summerEval from '../../public/data/summer_2027_eval_report.json';

export async function GET() {
  const siteOrigin = (import.meta.env.SITE || 'https://artemchik103.github.io').replace(/\/+$/, '');
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const urlBase = `${siteOrigin}${basePrefix}`;
  const fullNiche = oot.full_catalog_holdout_benchmark?.niche_under_400k || {};
  const westBoot = fullNiche.bootstrap_2000?.west_plus_rev_vs_west_avg || {};
  const malBoot = fullNiche.bootstrap_2000?.mal_plus_rev_vs_mal || {};
  const top5 = catalogIndex
    .slice(0, 5)
    .map((x: any) => `#${x.global_rank} ${x.en} (${Number(x.cqi_rank ?? 0).toFixed(2)}, MAL ${Number(x.mal_score ?? 0).toFixed(2)})`);
  const dualAnime = catalogIndex.filter((x: any) => x.absa_source === 'llm:ensemble(qwen+gemini_aligned)').length;
  const highConf = catalogIndex.filter((x: any) => x.confidence_tier === 'high').length;
  const decayM = (decayReport as any).oot_metrics || {};

  const text = `# AnimeTop — Honest CQI (v${pkg.version})

> Open-source, zero-backend statistical audit for Anime (1960–2026) and Reading Edition (manga, light novels, manhwa, manhua, web novels). Aggregates real observed ratings across MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex, plus author-centered reviews, franchise funnel attrition, and two-model blind 5D LLM-ABSA. Zero synthetic scores or reviews.

## Key Verified Metrics
- Site (EN, default): ${urlBase}/
- Site (RU): ${urlBase}/ru/
- Anime catalog: ${catalogIndex.length} unique titles across ${manifest.length} collections (${highConf} high-confidence, ${dualAnime} dual-model blind ABSA)
- Reading Edition: ${readingManifest.total_titles} titles (${readingManifest.multi_platform_titles} multi-platform, ${readingManifest.linked_anime_adaptations} linked anime adaptations; Shikimori mirrors MAL so MAL is intentionally not double-counted)
- Top-5 All-Time Anime: ${top5.join('; ')}
- Blind LLM-ABSA balanced_v2 (ref_mal_omitted=true): N=${absaAudit.v2_matched_in_catalog}, rho(ABSA, rev_adj)=${absaAudit.correlations?.spearman_absa_vs_rev_adj} vs rho(ABSA, MAL)=${absaAudit.correlations?.spearman_absa_vs_mal}
- Two-model blind agreement (Qwen vs Gemini): N=${interModel.sample_matched}, rho=${interModel.composite?.spearman_rho}, ICC=${interModel.composite?.icc_2_1}, MAE=${interModel.composite?.mae}
- Zero-leakage holdout (niche <400K, N=${fullNiche.sample_size}):
  - West+Rev vs West avg: delta_rho=${westBoot.delta_rho}, 95% CI [${westBoot.ci95_low}, ${westBoot.ci95_high}], P(>0)=${westBoot.p_greater_than_zero}
  - MAL+Rev vs MAL: delta_rho=${malBoot.delta_rho}, 95% CI [${malBoot.ci95_low}, ${malBoot.ci95_high}], P(>0)=${malBoot.p_greater_than_zero}
- 5-year rating survival: N=${oot.five_year_survival_validation?.sample_size}, rev_adj rho=${oot.five_year_survival_validation?.spearman_vs_late_mean?.rev_adj} vs mal rho=${oot.five_year_survival_validation?.spearman_vs_late_mean?.mal_score}
- Studio Adaptation Index: ${(adaptIdx as any).total_paired_works ?? 0} paired Reading->Anime works (${(adaptIdx as any).franchise_dedup_pairs ?? 0} franchise-dedup), global mean ΔCQI=${(adaptIdx as any).global_mean_delta_cqi ?? 'n/a'}
- OOT 2–4Y Rating Decay Model (clean 2006–2019): N=${(decayReport as any).total_eligible_titles ?? 0} (OOT=${(decayReport as any).oot_test_size ?? 0}), RMSE=${decayM.ridge_rmse ?? 'n/a'} vs zero=${decayM.zero_baseline_rmse ?? 'n/a'}, rho=${decayM.ridge_spearman_rho ?? 'n/a'} (centered rho=${decayM.centered_spearman_rho ?? 'n/a'})
- Decade Score Inflation report: ${(decadeInf as any).decades?.length ?? 7} decades (1960s–2020s)
- Leave-One-Platform-Out (LOPO) Ablation: Anime 5/5 (n=${(lopoReport as any).anime_5of5_subset_n}) most influential=${(lopoReport as any).summary?.anime_most_influential_5of5} (min ρ=${(lopoReport as any).summary?.anime_min_rho_5of5}); Reading 3+ (n=${(lopoReport as any).reading_3plus_subset_n}) most influential=${(lopoReport as any).summary?.reading_most_influential_3plus} (min ρ=${(lopoReport as any).summary?.reading_min_rho_3plus})
- Era Calibration Stability: monotonic old-era relief=${(eraStability as any).stability_checks?.monotonic_old_era_relief} (pre-2001 vs 2020–2026)
- Pre-Registered Seasonal Benchmarks: Winter 2027 (t0 + v2_t0), Spring 2027 (40 titles), Summer 2027 (${(summerEval as any).predicted_titles} titles, SHA-256 ${String((summerEval as any).sha256 || '').slice(0, 12)}…)

## Key Pages & Machine-Readable Endpoints
- Summary JSON: ${urlBase}/api/v1/summary.json
- OpenAPI 3.1 Spec: ${urlBase}/api/v1/openapi.json
- Catalog Parquet (Snappy): ${urlBase}/api/v1/catalog.parquet
- Catalog CSV (UTF-8): ${urlBase}/api/v1/catalog.csv
- Lookup JSON (MAL ID -> CQI & 4 presets): ${urlBase}/api/v1/lookup.json
- Per-title JSON: ${urlBase}/api/v1/anime/{mal_id}.json
- Reading Edition: ${urlBase}/reading/
- Reading API JSON: ${urlBase}/api/v1/reading.json
- Reading Summary JSON: ${urlBase}/api/v1/reading-summary.json
- Studio Adaptation Index JSON: ${urlBase}/data/studio_adaptation_index.json
- Rating Decay Model JSON: ${urlBase}/data/rating_decay_report.json
- Decade Inflation JSON: ${urlBase}/data/decade_inflation_report.json
- 2026 Year in Review: ${urlBase}/retro-2026/
- Forecast vs Reality (Winter 2027): ${urlBase}/winter-2027/
- Adaptation 2027 Frozen t0 JSON: ${urlBase}/data/adaptation_2027_predictions_t0.json
- LOPO Ablation JSON: ${urlBase}/api/v1/lopo-ablation.json
- Era Calibration Stability JSON: ${urlBase}/api/v1/era-calibration-stability.json
- Bootstrap 95% CIs JSON: ${urlBase}/api/v1/bootstrap-ci.json
- Summer 2027 Frozen t0 JSON: ${urlBase}/api/v1/summer-2027-t0.json
- Dataset Changelog JSON: ${urlBase}/api/v1/dataset-changelog.json
- Decay OOT 2022–2023 JSON: ${urlBase}/api/v1/rating-decay-oot-2022-2023.json
- Reading Format Calibration JSON: ${urlBase}/api/v1/reading-format-calibration.json
- Fall 2027 Radar JSON: ${urlBase}/api/v1/fall-2027-radar.json
- Open Validation Lab: ${urlBase}/lab/
- My Anime DNA & Gem Roulette: ${urlBase}/dna/
- RSS (weekly movers & checkpoints): ${urlBase}/feed.xml
- RSS (niche gems <200K): ${urlBase}/feed-gems.xml
- Reproducibility Notebook: https://github.com/ArtemChik103/animetop/blob/master/notebooks/reproduce_honest_cqi.ipynb
- Hugging Face Parquet EDA Notebook: https://github.com/ArtemChik103/animetop/blob/master/notebooks/animetop_honest_cqi_eda.ipynb
- Dataset Card & Citation: https://github.com/ArtemChik103/animetop/blob/master/docs/DATASET_CARD.md
`;
  return new Response(text, {
    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
  });
}
