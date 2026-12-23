import pkg from '../../package.json';
import catalogIndex from '../../public/data/catalog_index.json';
import manifest from '../../public/data/collections_manifest.json';
import oot from '../../data/oot_ablation_report.json';
import absaAudit from '../../data/absa_calibration_report.json';
import interModel from '../../data/absa_inter_model_report.json';

export async function GET() {
  const siteOrigin = (import.meta.env.SITE || 'https://artemchik103.github.io').replace(/\/+$/, '');
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const urlBase = `${siteOrigin}${basePrefix}`;
  const fullNiche = oot.full_catalog_holdout_benchmark?.niche_under_400k || {};
  const westBoot = fullNiche.bootstrap_2000?.west_plus_rev_vs_west_avg || {};
  const malBoot = fullNiche.bootstrap_2000?.mal_plus_rev_vs_mal || {};
  const top5 = catalogIndex.slice(0, 5).map((x: any) => `#${x.global_rank} ${x.en} (${Number(x.cqi_rank ?? 0).toFixed(2)}, MAL ${Number(x.mal_score ?? 0).toFixed(2)})`);

  const text = `# AnimeTop — Honest CQI (v${pkg.version})

> Open-source, zero-backend statistical anime audit aggregating 5 platforms (MyAnimeList, AniList, Bangumi, AniDB, Filmarks), author-centered reviews, franchise funnel attrition, and two-model blind 5D LLM-ABSA.

- Site (RU): ${urlBase}/
- Site (EN): ${urlBase}/en/
- Unique catalog titles: ${catalogIndex.length} across ${manifest.length} collections
- Top-5 All-Time: ${top5.join('; ')}
- Blind LLM-ABSA balanced_v2 (ref_mal_omitted=true): N=${absaAudit.v2_matched_in_catalog}, rho(ABSA, rev_adj)=${absaAudit.correlations?.spearman_absa_vs_rev_adj} vs rho(ABSA, MAL)=${absaAudit.correlations?.spearman_absa_vs_mal}
- Two-model blind agreement (Qwen vs Gemini): N=${interModel.sample_matched}, rho=${interModel.composite?.spearman_rho}, ICC=${interModel.composite?.icc_2_1}, MAE=${interModel.composite?.mae}
- Zero-leakage holdout (niche <400K, N=${fullNiche.sample_size}):
  - West+Rev vs West avg: delta_rho=${westBoot.delta_rho}, 95% CI [${westBoot.ci95_low}, ${westBoot.ci95_high}], P(>0)=${westBoot.p_greater_than_zero}
  - MAL+Rev vs MAL: delta_rho=${malBoot.delta_rho}, 95% CI [${malBoot.ci95_low}, ${malBoot.ci95_high}], P(>0)=${malBoot.p_greater_than_zero}
- 5-year rating survival: N=${oot.five_year_survival_validation?.sample_size}, rev_adj rho=${oot.five_year_survival_validation?.spearman_vs_late_mean?.rev_adj} vs mal rho=${oot.five_year_survival_validation?.spearman_vs_late_mean?.mal_score}

## Machine-Readable Endpoints
- Summary JSON: ${urlBase}/api/v1/summary.json
- OpenAPI 3.1 Spec: ${urlBase}/api/v1/openapi.json
- Catalog Parquet (Snappy): ${urlBase}/api/v1/catalog.parquet
- Catalog CSV (UTF-8): ${urlBase}/api/v1/catalog.csv
- Lookup JSON (MAL ID -> CQI & 4 presets): ${urlBase}/api/v1/lookup.json
- Per-title JSON: ${urlBase}/api/v1/anime/{mal_id}.json
- RSS (weekly movers): ${urlBase}/feed.xml
- RSS (niche gems <200K): ${urlBase}/feed-gems.xml
- Reproducibility Notebook: https://github.com/ArtemChik103/animetop/blob/master/notebooks/reproduce_honest_cqi.ipynb
- Open Validation Lab: ${urlBase}/en/lab/
- Forecast vs Reality (Winter 2027): ${urlBase}/en/winter-2027/
- My Anime DNA & Gem Roulette: ${urlBase}/en/dna/
- Reading Edition (Manga / Light Novels / Manhwa / Manhua / Web Novels): ${urlBase}/en/reading/
- Reading API JSON: ${urlBase}/api/v1/reading.json
- Reading Summary JSON: ${urlBase}/api/v1/reading-summary.json
`;
  return new Response(text, {
    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
  });
}
