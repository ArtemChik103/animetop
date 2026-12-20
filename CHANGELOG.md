# Changelog

All notable changes to AnimeTop are documented in this file.

## [v1.4.2] — 2026-12-20

### Added & Changed
- Added 2000x paired bootstrap 95% confidence intervals and niche (`<400K` root members, `n = 80`) slice to `connoisseur_holdout_benchmark` in `src/animetop/core/validation.py` and `oot_ablation_report.json`.
- Framed `passion_adj` and `peak_adj` explicitly as editorial curatorial tilt additives rather than predictors of eastern connoisseur consensus (`Δρ = -0.0852`, 95% CI `[-0.1381, -0.0360]`, `P(>0) = 0.001`).
- Documented `curator_rev_blend` vs `constant_mean` / `loo_prior_only` as an explicit RMSE vs ranking trade-off (`+0.0173` RMSE vs LOO anchor, `-74.6%` RMSE vs raw early reviews, Spearman `0.1786`).
- Extended synthetic-token guardrail test (`test_zero_synthetic_legacy_reviews_anywhere`) to cover `data/absa_llm_cache.json` (`549` entries; `61469` Steel Ball Run verified clean) and added `test_oot_report_has_bootstrap_cis_and_honest_tradeoff`.
- Measured production `dist/` via Lighthouse: Desktop **`100/100`** (`FCP 0.3s`, `LCP 0.3s`, `CLS 0.001`, `TBT 29ms`), Mobile **`92/100`** (`FCP 1.1s`, `LCP 1.1s`, `CLS 0`, `TBT 355ms`); updated `scripts/audit_perf.py` to report cold/warm Chromium phases transparently.
- Added `dry_run` input to `.github/workflows/refresh-data.yml` and verified a live `workflow_dispatch` run (`#50623996076`, green, `114 passed`).

### Maintenance Notice (Git History Rewrite)
- On `2026-12-20`, `1,977` already-deleted candidate poster JPGs were removed from git history via `git-filter-repo` (shrinking `.git` from **`251.04 MB` → `69.84 MB`, `-72.2%`**) with an identical `HEAD^{tree}` (`ef90ed0e30c60611629586a78ef9b6119c91d3d0`).
- `master` (`dade91b → df05613`) and tags `v1.3.0`–`v1.4.2` were updated via `--force-with-lease`. **If you cloned this repository prior to `2026-12-20`, create a fresh clone** (`git pull --ff-only` will fail). Any leftover gitignored local `data/posters_archive/` directory (`~94 MB`) can be safely deleted if no longer needed.
- `data/full_aggregated_reviews.json` (`61.32 MB` uncompressed, `~20.2 MB` zlib-packed in git) is intentionally kept outside Git LFS so CI and `refresh-data.yml` can read it directly without `git lfs pull`.

## [v1.4.1] — 2026-12-20
- Removed legacy hardcoded synthetic reviews from `scripts/apply_episodes_data_driven.py` and added a regression guard test.
- Added polite AniList authored reviews supplement (`scripts/fetch_anilist_reviews_supplement.py`, `1,192` reviews, `760` zero-drift author baselines), lifting active `Reviewer Mean-Centering` to **`245/250` (`98%`)** of All-Time and **100% of Top-12**.
- Added `production_prior_oot` and zero-leakage `connoisseur_holdout_benchmark`.
- Fixed `scripts/audit_perf.py` FCP measurement (removed fake `0ms` fallback).
- Fixed `refresh-data.yml` (`real_mal_reviews.parquet` timeline guard, `--ignore` for dist/E2E tests in data-only runs, `12 → 15` collections).

## [v1.4.0] — 2026-12-20
- Upgraded offline LLM-ABSA cache to `balanced_v2` (without `Ref MAL`), expanded Filmarks/Bangumi/AniDB/RU/tropes/tags coverage across 15 collections (`900` entries, `579` unique anime).
- Added Global Catalog `/catalog/`, East vs West clash, Time-Test, 5D recommendations, Shikimori/AniList import, PWA manifest/service worker, JSON-LD SEO pages, and `refresh-data.yml`.
- Removed `1,982` unused candidate poster JPGs from `public/posters/`.

## [v1.3.0] — 2026-12-18
- Five real platforms (MAL, AniList, Bangumi, AniDB, Filmarks), 300 Groq `qwen/qwen3.8-27b` LLM-ABSA profiles, All-Time Top-250, global catalog index, PNG/PTW exports, CI and GitHub Pages workflows.
