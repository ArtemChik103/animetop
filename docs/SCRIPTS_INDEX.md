# Scripts Inventory (`scripts/*.py`)

Auto-generated index of **223** top-level Python scripts. Regenerate with `python scripts/generate_scripts_index.py`.

## Active CI & Weekly Automation (`workflows/*.yml`, `package.json`) (114)

| Script | Purpose |
| --- | --- |
| `archive_rank_history.py` | Archive weekly top-250 Honest CQI rank snapshots into data/history/YYYY-WW.json |
| `audit_a11y.py` | Automated WCAG accessibility audit using Playwright + pinned local axe-core. |
| `audit_absa_v2.py` | Audit calibration of balanced_v2 LLM-ABSA profiles (data/absa_llm_cache.json): |
| `audit_dedup_anime_bangumi.py` | Audit and deduplicate shared `bangumi_id` collisions in `data/bangumi_cache.json`. |
| `audit_reaction_weights.py` | Empirical audit of MAL 7-bucket reaction weighting schemes on real dated reviews. |
| `audit_reading_reactions_and_bias.py` | Empirical audit of MAL 7-bucket reaction weighting schemes on Reading Edition |
| `audit_spring_2027.py` | Non-destructive audit for the SHA-256 frozen Spring 2027 t0 forecast. |
| `backfill_bangumi_jp_native.py` | Strict JP/CN/Romaji native-title Bangumi backfill (`api.bgm.tv/v0/search/subjects`) |
| `backfill_bangumi_wikidata.py` | Zero-scraping cross-ID Bangumi resolver using Wikidata SPARQL (P4086 MAL <-> P5732 Bangumi) |
| `backfill_filmarks_obs4.py` | Targeted high-precision Filmarks recovery for obs=4 anime missing Filmarks in |
| `backfill_priority_gaps.py` | High-ROI targeted backfill strictly for top_priority_gaps in public/data/data_health_matrix.json. |
| `backfill_reading_mangadex_search.py` | Polite MangaDex title-search backfill for Reading Edition entries lacking a mangadex_id UUID |
| `backfill_reading_ru_mangadex.py` | Polite batched Russian title backfill for Reading Edition via MangaDex API. |
| `build_2026_retro_report.py` | Build '2026 Year in Review: Hype vs Honest CQI' report from the four 2026 seasonal |
| `build_absa_arbitration_list.py` | Export compact lookup & enriched list of all 3-model arbitrated disputes for modals, extension & /lab/. |
| `build_absa_dispute_rates.py` | Normalized Odds-Ratio dispute rate analysis across genres & decades for the 308 3M-arbitrated disputes. |
| `build_absa_ensemble.py` | Builds a two-model blind 5D ABSA ensemble cache (data/absa_ensemble_cache.json) |
| `build_absa_impact_report.py` | Build ABSA 5D Aspect Impact Decomposition Report from strictly observed catalog data. |
| `build_adaptation_2027_t0.py` | Pre-registered t0 Forecast for Winter & Spring 2027 Anime Adaptations |
| `build_all_collections.py` | Master Build Script for AnimeTop All-Time Top-500, Multi-Season, Annual (2010-2026), |
| `build_all_scientific_audits.py` | Unified runner for all AnimeTop controlled scientific audits (v1.76–v1.82). |
| `build_bootstrap_ci_report.py` | Consolidated Seeded Bootstrap 95% CI Audit for headline AnimeTop v1.57-v1.59 claims: |
| `build_classic_gap_and_rev_sensitivity.py` | Build Review-Adjustment / ABSA Sensitivity & Pre-2000 Underrated Classics Gap Shortlist: |
| `build_controlled_audits.py` | Controlled scientific audits runner (modularized into scripts/audits/). |
| `build_data_health_matrix.py` | Generates a per-collection Data Health & Coverage Matrix across all collections. |
| `build_dataset_changelog.py` | Generate structured dataset changelog (`public/data/dataset_changelog.json` and `docs/DATASET_CHANGELOG.md`) |
| `build_decade_inflation_report.py` | Compute decade-level score inflation across MAL, AniList, Bangumi, AniDB, Filmarks vs Honest CQI. |
| `build_disagreement_explorer_data.py` | Build compact JSON payload for lazy-loaded DisagreementExplorer.svelte (cuts ~1.29 MB inline HTML from /lab/). |
| `build_east_west_absa_drivers.py` | Build East-West ABSA drivers by era audit (v1.73.0). |
| `build_east_west_decade_shift.py` | East-West Cultural Gap Decade-Shift Audit (`public/data/east_west_decade_shift.json`). |
| `build_franchise_sequel_decay_report.py` | Build Within-Franchise Sequel Decay Report (1960-2026) from strictly observed catalog data. |
| `build_genre_adaptation_matrix.py` | Genre & Source-Category Adaptation Matrix (`public/data/genre_adaptation_matrix.json`). |
| `build_length_format_report.py` | Build Length & Format Effect Report (1960-2026) from strictly observed catalog data. |
| `build_mal_sort_bias_report.py` | Deterministic bias audit comparing MAL page-1 `sort=suggested` vs `sort=newest` |
| `build_missing_platform_bias_report.py` | Missing-Platform Observation Bias Audit (obs=2/3 vs obs=4/5 + per-missing-platform impact). |
| `build_monday_cron_digest.py` | Generate weekly Monday cron drift & Winter 2027 pre-flight health digest. |
| `build_most_divisive_report.py` | Most Divisive & Culturally Polarizing Anime (1960-2026). |
| `build_open_dataset_bundle.py` | Prepare an Open Dataset release bundle (`dist_dataset/`) ready for 1-click upload |
| `build_ranking_sensitivity_matrix.py` | Build Ranking Sensitivity Matrix across Honest CQI lenses (Curator, EB-Shrink, LCB -90%, Critics, Hall of Fame |
| `build_rating_decay_model.py` | Out-of-Time (OOT) Recency Hype Decay / 2-Year Rating Aging Model (`public/data/rating_decay_report.json`). |
| `build_rating_decay_oot_2022_2023.py` | Strict Out-of-Time (OOT) extension audit of the clean 2006-2019 Rating Decay Ridge model |
| `build_rating_timeline_cache.py` | Builds data/rating_timeline_cache.json ('Time Machine') from real timestamped reviews: |
| `build_reading_era_evolution.py` | Build cross-media Reading vs Anime Era Evolution report from existing catalogs (0 API calls!). |
| `build_reading_format_calibration.py` | Cross-format calibration & bootstrap 95% CI audit for Reading Edition (JP / KR / CN): |
| `build_reading_status_and_decade_shift.py` | Build Reading Edition status bias & East-West decade shift audit (v1.74.0). |
| `build_reading_vs_anime_inflation.py` | Cross-Era Score Inflation: Reading Edition (1980s-2020s) vs Anime (1960s-2020s). |
| `build_staff_search.py` | Builds a compact public/data/staff_search.json index for the global Ctrl+K Command Palette |
| `build_studio_adaptation_index.py` | Build Studio & Director Adaptation Index (`public/data/studio_adaptation_index.json`). |
| `build_studio_genre_specialization.py` | Studio × Genre Specialization Index (Empirical Bayes shrunk uplift vs global genre mean). |
| `build_studio_source_selection_bias.py` | Studio Source-Selection Bias Audit (`public/data/studio_source_selection_bias.json`). |
| `build_userscript.py` | Single-source-of-truth generator: builds extension/animetop-honest-cqi.user.js |
| `build_v127_science_reports.py` | Generate v1.27.0 scientific & analytics datasets: |
| `build_v176_audits.py` | Build v1.76.0 controlled scientific audits (100% local, zero scraping, zero formula mutation): |
| `build_v177_audits.py` | Build v1.77.0 controlled scientific audits (100% local/git-history, zero formula mutation): |
| `build_v178_audits.py` | Build v1.78.0 pre-season RFC audits (100% local, zero mutation of frozen v1.x): |
| `build_v179_audits.py` | Build v1.79.0 audits (100% local caches, zero scraping, zero AniDB, zero formula mutation): |
| `build_v183_provenance_audit.py` | Build v1.83.0 rev_adj Source-Provenance Audit, compact per-title rev_source_map.json, |
| `build_winter_2027_checkpoint_chart.py` | One-command checkpoint chart & summary generator for Winter 2027 (Week 2 / Week 6 / Final). |
| `build_winter_2027_v2.py` | Build a calibrated Winter 2027 v2 pre-season expectation forecast alongside the |
| `build_year_2026_post_audit_diff.py` | Read-only comparison of the immutable frozen `public/data/retro_2026_final_snapshot.json` |
| `build_year_2026_summary.py` | Generate docs/YEAR_2026_SUMMARY.md from the frozen 2026 Final Snapshot and retro_2026_report.json. |
| `check_api_v1_schema.py` | CI schema & integrity guard for static JSON endpoints in dist/api/v1/. |
| `check_dist_budget.py` | CI Dist Size & Performance Budget Guard for GitHub Pages (1 GB soft limit). |
| `check_dist_links.py` | Fast internal link & asset integrity auditor across all built HTML pages in dist/. |
| `check_docs_consistency.py` | CI Documentation & Release Metadata Consistency Guard. |
| `dedup_filmarks_cache.py` | Deduplicate Filmarks cache entries sharing the exact same Filmarks URL (OVA/Special/Cour-2 collisions). |
| `enrich_web_novels_deep.py` | Deep enrichment for Reading Edition web novels & prose novels via Shikimori /api/ranobe/{id} |
| `evaluate_adaptation_2027_predictions.py` | Companion evaluator for SHA-256 frozen `public/data/adaptation_2027_predictions_t0.json`. |
| `evaluate_winter_2027_predictions.py` | Freeze and evaluate Winter 2027 pre-season predictions (t0 AND v2_t0 -> actual Honest CQI). |
| `export_dataset_tables.py` | Exports flat CSV and Parquet tables from public/data/catalog_index.json for |
| `export_reading_tables.py` | Exports flat researcher-friendly tables for Reading Edition (`1,019` rows): |
| `fetch_bangumi_cache.py` | Fetch and cache real Bangumi scores and vote counts for all 12 collections via api.bgm.tv. |
| `fetch_fall_2027_radar.py` | Fetch Fall 2027 upcoming anime slate from live AniList GraphQL (read-only, single polite batch) |
| `fetch_filmarks_cache.py` | Polite, resumable Filmarks (filmarks.com) anime score fetcher. |
| `fetch_mal_manga_reviews_direct.py` | Polite, resumable direct fetcher for public MyAnimeList MANGA/LN/Manhwa/Manhua reviews. |
| `fetch_mal_reviews_direct.py` | Polite, resumable direct fetcher for public MyAnimeList anime reviews. |
| `fetch_ru_titles_cache.py` | Polite batch fetcher for canonical Russian anime titles from Shikimori REST API. |
| `fetch_season_candidates.py` | Zero-touch seasonal candidate generator via AniList GraphQL. |
| `fetch_spring_2027_radar.py` | Fetch Spring 2027 upcoming anime slate from live AniList GraphQL (read-only, single polite batch) |
| `fetch_winter_2027_live.py` | Read-only live checkpoint collector for Winter 2027 (starts 2027-01-15). |
| `fetch_winter_2027_radar.py` | Fetch Winter 2027 upcoming anime slate from live AniList GraphQL (read-only, polite single batch) |
| `freeze_retro_2026_final.py` | Freeze the official End-of-Year 2026 Final Snapshot (`public/data/retro_2026_final_snapshot.json`) |
| `freeze_spring_2027_t0.py` | Freeze immutable Spring 2027 pre-season t=0 forecast from public/data/spring_2027_radar.json. |
| `freeze_summer_2027_t0.py` | Freeze immutable Summer 2027 pre-season t=0 forecast from public/data/summer_2027_radar.json. |
| `generate_og_cards.py` | Generate 1200x630 OpenGraph JPEG cards into dist/og/ (never bloats git). |
| `generate_pr_summary.py` | Generate a concise Markdown diff summary for automated refresh-data.yml Pull Requests. |
| `generate_scripts_index.py` | Generate docs/SCRIPTS_INDEX.md categorizing every script in scripts/. |
| `generate_svg_badges.py` | Generates compact, self-contained embeddable SVG badges (`public/badge/<mal_id>.svg`) |
| `merge_reading_bangumi_scores.py` | Merge newly cached Bangumi scores from data/reading_raw_cache.json into reading_catalog.json without dropping  |
| `package_extension.py` | Package extension/ into Chrome/Edge/Brave AND Firefox MV3 ZIP archives. |
| `run_absa_disagreement_audit.py` | Detailed inter-model disagreement audit for blind 2-model 5D ABSA (Qwen vs Gemini 3.5 Flash Lite). |
| `run_absa_weight_sweep.py` | 5-fold CV Pareto weight sweep for the blind 2-model ABSA blend: |
| `run_arbitration_routing_oof.py` | 5-fold Stratified Out-Of-Fold audit of regime-aware 2M mean vs 3M median routing. |
| `run_arbitration_slice_audit.py` | Slice validity audit: compare 2M mean vs 3M median vs arbiter inside high-dispute genres/decades. |
| `run_conformal_calibration_audit.py` | 5-fold out-of-fold Split-Conformal & Parametric CI Calibration Audit. |
| `run_eb_vs_curator_audit.py` | Promotion Stress-Test Audit: Should East-blind 2D EB-Shrink (eb_2d_log_neff, k=16) |
| `run_era_calibration_stability.py` | Era Calibration Stability Audit: tests whether Honest CQI calibration holds consistently across |
| `run_llm_disagreement_root_cause.py` | Root-cause audit of Qwen vs Gemini blind ABSA disagreement across BOTH corpora: |
| `run_lopo_ablation.py` | Leave-One-Platform-Out (LOPO) Ablation Audit for Honest CQI (Anime & Reading Edition). |
| `run_oot_ablation.py` | Run Out-of-Time validation and module ablation study, saving report to data/oot_ablation_report.json. |
| `run_reaction_cqi_ablation.py` | Full CQI pipeline out-of-fold ablation for MAL 7-bucket reaction weighting schemes. |
| `run_reading_absa_affine_audit.py` | 5-fold cross-validated affine vs mean-shift calibration audit for Reading Edition |
| `run_reading_absa_gap_audit.py` | Aspect-level Source vs Anime gap audit (Item 4): |
| `run_reading_bangumi_absa.py` | Blind 2-model ABSA scorer for Reading Edition titles backed by real Bangumi reader comments |
| `run_reading_cross_corpus_calibration.py` | Honest cross-corpus calibration audit between Reading Edition 5D ABSA and Anime 5D ABSA |
| `run_reading_rev_adj_ablation.py` | Zero-leakage empirical ablation testing whether EB-shrunk `rev_adj` (computed strictly |
| `run_reading_validation_audit.py` | Statistical Validation Audit for Honest CQI — Reading Edition. |
| `run_shrinkage_audit.py` | Out-of-sample Empirical Bayes shrinkage audit for Honest CQI's review adjustment (rev_adj). |
| `run_signal_dilution_audit.py` | Honest Signal-Dilution Diagnostic for AnimeTop Honest CQI. |
| `serve_dist_gzip.py` | Lightweight static HTTP server with on-the-fly gzip compression for realistic |
| `sync_ext_offline_tables.py` | Synchronize offline lookup tables (DEC_MEANS & REMAKE_INDEX) inside extension/content.js |
| `sync_hf_dataset.py` | Sync dist_dataset/ to Hugging Face Dataset repo (`pechkurofff/animetop-honest-cqi`). |
| `update_rank_snapshot.py` | Maintains data/rank_snapshot.json and emits public/data/rank_diff.json |
| `verify_all_requirements.py` | — |

## Audits, Reports & Charts (13)

| Script | Purpose |
| --- | --- |
| `audit_absa_inter_model.py` | Inter-model blind ABSA reliability audit: Qwen (balanced_v2) vs Gemini 3.5 Flash Lite. |
| `audit_dedup_reading_bangumi.py` | Audit and deduplicate shared `bgm_id` collisions in `data/reading_raw_cache.json["bangumi"]`. |
| `audit_mobile.py` | Headless Chrome mobile (390x844) layout & overflow audit against dist/. |
| `audit_perf.py` | Performance & asset-weight audit against built Astro dist/ using headless Chrome. |
| `audit_seasons_deep.py` | — |
| `generate_release_charts.py` | Generate 3 publication-ready 1200x675 dark-theme PNG charts for the v1.40 release post. |
| `run_absa_arbitration.py` | Blind 3rd-model arbitration for high-disagreement ABSA titles (\|Qwen - Gemini\| > 1.5). |
| `run_affine_absa_cv.py` | Honest 5-fold out-of-fold validation comparing Qwen-only vs raw mean vs mean-shift |
| `run_all_audits.py` | Parallel DAG runner for the AnimeTop post-build audit & export suite. |
| `run_bangumi_within_title_audit.py` | True WITHIN-TITLE calibration audit: Bangumi ZH comments ABSA vs MAL/AniList ABSA |
| `run_reading_bangumi_impact_audit.py` | Audit the real before-vs-after impact of merging +271 Bangumi ratings into Reading Edition |
| `run_rev_adj_2020s_ablation.py` | Ablation of rev_adj policies in the 2020s vs earlier eras (v1.75.0, zero formula mutation). |
| `verify_winter_2027_readiness.py` | Pre-flight readiness guard for Winter 2027 (starts 2027-01-15) and Spring 2027 pre-registered baselines. |

## Backfill, Scraping & LLM Pipelines (37)

| Script | Purpose |
| --- | --- |
| `backfill_2020s_low_conf.py` | Targeted safe backfill for 2020s low-confidence anime (71 titles = 35% of all low-conf items). |
| `backfill_bangumi_top_missing.py` | High-precision Bangumi matcher for high-popularity anime missing from data/bangumi_cache.json. |
| `backfill_reading_bangumi_multi.py` | Polite Bangumi type=1 backfill targeting ALL Reading Edition `manhua` and `manhwa` |
| `backfill_reading_bangumi_search.py` | Strict, polite Bangumi subject-search backfill (`api.bgm.tv/v0/search/subjects`) |
| `backfill_reading_gaps.py` | Targeted polite backfill for Reading Edition coverage gaps: |
| `backfill_reading_mal_ids.py` | Polite Shikimori title-search backfill for Reading Edition entries missing `mal_id` |
| `backfill_reading_pairs_absa.py` | High-ROI backfill for the 41 adapted Reading↔Anime pairs missing active 5D ABSA |
| `backfill_reading_shikimori.py` | Polite batched Shikimori backfill for Reading Edition entries that have a `mal_id` |
| `backfill_reading_single_plat.py` | Targeted polite Bangumi type=1 retry for the 106 single-platform Reading Edition titles |
| `fetch_and_build_candidate_pools.py` | Candidate Pools Generator for AnimeTop Multi-Season & Multi-Year Collections. |
| `fetch_anidb_cache.py` | Polite, resumable AniDB HTTP API fetcher using the registered client `animetop` (v1). |
| `fetch_anilist_metadata_cache.py` | Fetch and cache real AniList metadata (stats, score histograms, relations, dates) for all candidate pools. |
| `fetch_anilist_posters.py` | — |
| `fetch_anilist_reviews_supplement.py` | Polite AniList GraphQL authored-reviews supplement fetcher (closes the Top-10 |
| `fetch_anilist_staff_cache.py` | Polite AniList GraphQL batch fetcher for creators/staff (Director, Series Composition, Music). |
| `fetch_anilist_tags_cache.py` | Polite batch fetcher for AniList media tags & synonyms (Item #3 & #11). |
| `fetch_bgm_expansion.py` | Strict, single-threaded Bangumi backfill with 7s timeouts and wall-clock budget. |
| `fetch_jikan_reviews_supplement.py` | Polite resumable supplement fetcher for Jikan v4 (MAL) authored reviews. |
| `fetch_last_reading_authors.py` | Targeted polite author backfill for the final 25 Reading Edition titles missing authors |
| `fetch_mal_statistics_cache.py` | Fetch and cache real MAL 1-10 score histograms from public MyAnimeList /stats pages. |
| `fetch_mal_suggested_audit.py` | Polite, resumable fetcher for paired MAL sort=suggested vs sort=newest audit samples. |
| `fetch_missing_al_meta.py` | Fetch missing AniList metadata entries (relations, score/status histograms, startDate) |
| `fetch_missing_reviews_anilist.py` | Polite AniList GraphQL review fetcher targeting ONLY active catalog titles currently |
| `fetch_reading_authors_anilist.py` | Polite AniList GraphQL author/artist fetcher for Reading Edition (type: MANGA). |
| `fetch_reading_authors_multi.py` | Polite multi-source author/artist backfill for Reading Edition titles missing from |
| `fetch_reading_bangumi_reviews.py` | Polite, resumable fetcher for real Bangumi reader comments (and review titles) |
| `fetch_reading_catalog.py` | Polite multi-platform fetcher & builder for Honest CQI — Reading Edition: |
| `fetch_reading_mal_newest_capped.py` | Polite direct fetcher for MAL `sort=newest` reviews strictly on the capped (==20) |
| `fetch_reading_reviews_anilist.py` | Polite AniList GraphQL review fetcher for Reading Edition (type: MANGA). |
| `fetch_summer_2027_radar.py` | Fetch Summer 2027 upcoming anime slate from live AniList GraphQL (read-only, single polite batch) |
| `fetch_web_novels_shiki.py` | Augments Reading Edition with real novel / web-novel records from Shikimori /api/ranobe |
| `fetch_year_candidates.py` | Reusable annual candidate pool fetcher via AniList GraphQL -> data/candidates/candidates_{year}_year.json. |
| `retry_gemini_null_absa.py` | Targeted Gemini 3.5 Flash Lite recovery for: |
| `retry_qwen_null_absa.py` | Targeted Qwen retry for the 64 qwen_only catalog titles whose entry in |
| `translate_absa_en.py` | Batch-translate Russian ABSA why_loved and main_complaint summaries into natural concise English |
| `translate_reading_complaints_en.py` | Translate: |
| `translate_top500_pros_cons_en.py` | Translate Russian pros/cons bullets for All-Time Top-500 anime into concise natural English |

## Build, Packaging, Export & Utilities (59)

| Script | Purpose |
| --- | --- |
| `animetop_mcp.py` | AnimeTop Honest CQI — Local CLI & MCP Server (zero-scraping, offline-first). |
| `apply_episodes_data_driven.py` | Data-driven updater for summer_2026_raw.json and full_aggregated_reviews.json. |
| `build_absa_ceiling_report.py` | Generate public/data/absa_ceiling_report.json documenting the remaining real-data |
| `build_absa_llm_cache.py` | Multi-key concurrent offline LLM ABSA pipeline -> data/absa_llm_cache.json. |
| `build_adaptation_paradox_report.py` | Build 'Adaptation Paradox' studio AND director cross-media report from Reading Edition |
| `build_adaptation_v3_shadow.py` | Shadow v3 Source-to-Anime Adaptation Model (v1.75.0 track B). |
| `build_clean_candidate_pools.py` | — |
| `build_era_evolution_report.py` | Build multi-decade historical anime evolution dataset (1970–2026) from catalog_index.json. |
| `build_historical_reviews_cache.py` | Extract compact per-title MAL historical reviews cache from data/real_mal_reviews.parquet for active candidate |
| `build_reading_absa_cache.py` | Blind 2-model ABSA pipeline for Reading Edition (manga, light novels, manhwa, manhua, web novels). |
| `build_real_reviews_database.py` | Builds authentic data/full_aggregated_reviews.json using STRICTLY REAL MyAnimeList data. |
| `build_v165_chart21.py` | Generate Chart 21 (`docs/release_v140/21_v164_dedup_and_coverage.png`): |
| `build_v167_chart22.py` | Generate Chart 22 (`docs/release_v140/22_v167_absa_and_year2026_diff.png`): |
| `build_v167_impact_report.py` | Build paired before-vs-after audit impact report for v1.67.0. |
| `build_v168_chart23.py` | Generate Chart 23 (`docs/release_v140/23_v168_missing_platform_bias.png`): |
| `build_v168_impact_report.py` | Build paired before-vs-after audit impact report for v1.68.0. |
| `build_v169_chart24.py` | Generate Chart 24 (`docs/release_v140/24_v169_rev_sensitivity_and_classic_gaps.png`): |
| `build_v169_impact_report.py` | Build paired before-vs-after audit impact report for v1.69.0. |
| `build_v170_chart25.py` | Generate Chart 25 (`docs/release_v140/25_v170_studio_source_selection.png`): |
| `build_v170_impact_report.py` | Build paired before-vs-after audit impact report for v1.70.0. |
| `build_v171_chart26.py` | Generate Chart 26 (`docs/release_v140/26_v171_genre_adaptation_matrix.png`): |
| `build_v171_impact_report.py` | Build paired before-vs-after audit impact report for v1.71.0. |
| `build_v172_chart27.py` | Generate Chart 27 (`docs/release_v140/27_v172_east_west_decade_flip.png`): |
| `build_v172_impact_report.py` | Build paired before-vs-after audit impact report for v1.72.0. |
| `build_v173_chart28.py` | Build Chart 28: East-West ABSA 5D drivers by era (v1.73.0). |
| `build_v173_impact_report.py` | Build paired before-vs-after audit impact report for v1.73.0. |
| `build_v174_chart29.py` | Build Chart 29: Reading Edition East-West decade shift & completion status bias (v1.74.0). |
| `build_v174_impact_report.py` | Build paired before-vs-after audit impact report for v1.74.0. |
| `build_v175_audit_impact.py` | Build public/data/v175_audit_impact_report.json comparing git HEAD (v1.74.0) |
| `build_v175_chart30.py` | Build Chart 30: Controlled 5D ABSA Drivers & rev_adj 2020s Trade-Off (v1.75.0). |
| `build_v176_chart31.py` | Build Chart 31: Controlled Sequel Decay, Remake Audit & rev_adj Age Curve (v1.76.0). |
| `build_v177_chart32.py` | Build Chart 32: v2.0 Shadow rev_adj Gate, Studio/Length Controls, Adaptation Gap & obs_gain Natural Experiment |
| `build_v178_chart33.py` | Build Chart 33: Platform Composition Decomposition, OLM/TMS LOFO & v2.0 Shadow Churn (v1.78.0). |
| `build_v179_chart34.py` | Build Chart 34: Bangumi Missingness Taxonomy, Reading Platform Composition & newest-vs-helpful Gradient (v1.79 |
| `build_v180_chart35.py` | Build Chart 35: Powered 3-5y sort=newest Check, v1.80 Verified Bangumi Recovery & v1.75-v1.80 Arc Summary. |
| `build_v181_chart36.py` | Build Chart 36: Powered Disjoint newest-vs-suggested Gradient (n=869), Blockbuster Critiques & Final Bangumi C |
| `build_v182_chart37.py` | Build Chart 37: Apples-to-Apples Live Review-Sort Mechanics (n=115), Reading Cross-Corpus Contrast & ABSA Ceil |
| `build_v182_review_mechanics.py` | Build v1.82.0 apples-to-apples live MAL review-sort mechanics audit & Reading ABSA ceiling report: |
| `build_v183_chart38.py` | Build Chart 38: rev_adj Source-Provenance Matrix by Era, Triple-Source Shift & Reading Live Check (v1.83.0). |
| `candidate_pool_queries.py` | AniList GraphQL query strings and retry helper extracted from fetch_and_build_candidate_pools.py. |
| `capture_store_screenshots.py` | Capture 1280x800 promo screenshots into docs/store/ for Chrome Web Store & Firefox AMO. |
| `expand_catalog_pool.py` | Audit & optional polite metadata backfill script for expanding AnimeTop beyond 579 titles |
| `extend_all_time_pool.py` | Extends data/candidates/candidates_all_time.json beyond 410 entries (toward 550+ verified |
| `fix_rounded_mal_scores.py` | Fixes rounded AniList integer scores masquerading as mal_score in annual candidate pools |
| `fix_unknown_studios.py` | Backfills missing / 'Unknown' anime studio metadata from authentic AniList GraphQL |
| `generate_store_assets.py` | Generate Chrome Web Store / Firefox AMO branding assets into docs/store/: |
| `optimize_dist_posters.py` | Link active dist/posters/*.webp straight from committed public/posters/*.webp (zero re-encoding). |
| `pilot_reading_bangumi_reviews.py` | Polite, bounded pilot probing Bangumi (api.bgm.tv / bgm.tv) for real reader comments |
| `prepare_fall_posters.py` | — |
| `rebuild_and_sanitize_candidate_pools.py` | Full Candidate Pool Sanitizer and Backfill Engine for AnimeTop. |
| `recover_absa_0m_v167.py` | Targeted blind 2-model ABSA recovery for v1.67.0: |
| `recover_absa_1m_pairs.py` | Targeted blind 1M -> 2M ABSA pair closer for v1.70.0. |
| `recover_reading_1m_absa.py` | Targeted recovery pass for Reading Edition entries where absa_active_models == 1 |
| `refresh_fall_2026_metadata.py` | Polite AniList metadata refresher for the active Fall 2026 season (and 2026 carryovers). |
| `release_charts_common.py` | Shared canvas and font helpers for AnimeTop release PNG charts. |
| `release_charts_part2.py` | Charts 12-20 extracted from generate_release_charts.py (v1.73.0 refactor). |
| `resolve_all_posters.py` | — |
| `resolve_missing_data_anilist.py` | Fetches authentic 2026 seasonal anime catalogs and resolves all missing posters |
| `slim_unused_posters.py` | Reports (and optionally archives) unreferenced candidate poster JPGs in public/posters/. |
