# Changelog

All notable changes to AnimeTop are documented in this file.

## [v1.6.0] — 2026-12-22

### Added & Changed
- **Creators Hub (`/creators/`):** fetched real AniList staff graph (`data/anilist_staff_cache.json`, `580/580` entries: `397` directors, `347` composers) and built rankings by average Honest CQI and Δ vs MAL.
- **Open Validation Lab (`/lab/`):** interactive SVG Pareto curves (`rev_multiplier` peak at `1.0×`, `C_max` trade-off), 2000x paired bootstrap 95% CI forest plot (`p < 0.05` on niche `<400K`), 5-year longitudinal survival, and biggest divergences vs MAL.
- **Tonight's Pick Wizard (`/catalog/`):** instant top-5 picker by format, era, and vibe/trope with `why_loved` summaries.
- **Fall 2026 live refresh (`2026-12-22`):** updated all 50 active Fall 2026 entries from AniList GraphQL (`Steel Ball Run`, `Apothecary Diaries S3`, `Aoashi S2` transitioned to `Finished Airing`).
- **Backfilled 5/5 remaining ABSA `why_loved` profiles** (`17074`, `41402`, `50346`, `40748`, `50796`) via Groq `qwen/qwen3.8-27b` (`balanced_v2`, `ref_mal_omitted: true`) — All-Time now **`248/250`** (remaining 2 have 0 reviews upstream).
- **Fixed `anilist-lookup.json` to 100% coverage** (`580/580` entries including 16 `10xxxxxx` donghua/specials with internal IDs) and added compact 4-preset scores (`ps`) to `lookup.json`.
- **Browser Extension & Tampermonkey `v1.2.0`:** popup preset switcher (`Curator` / `Critics` / `Reviews` / `HoF`), lazy 5D ABSA mini-charts + `Bangumi/AniDB/Filmarks` + `why_loved` from `/api/v1/anime/{id}.json`, MAL Top Anime one-click `Sort by Honest CQI` button, `extension/CHROMEWEBSTORE.md`, `scripts/package_extension.py` (`animetop-extension-v1.2.0.zip`), and Playwright E2E test (`tests/test_extension_e2e.py`).
- **Expanded `RU / EN` i18n** (`?lang=en`, `<html lang>`, `SmartToolbar`, `Navbar`, `LeaderboardTable`, `App` chrome).
- **Polished `OG` cards, `rank_diff.json`, and PWA `sw.js`:** human-readable format labels (`TV`, `Movie / Special`, `ONA`), clipped top accent bar inside rounded card, tie-break noise filtering (`|score_delta| >= 0.005`), and `stale-while-revalidate` caching for `/api/v1/` and `/franchises/`, `/creators/`, `/lab/`.

## [v1.5.0] — 2026-12-22

### Added & Changed
- **GitHub Metadata & Actions (Node 24):** updated repository description and topics, published Release `v1.4.2`, upgraded all 3 workflows to `checkout@v7`, `pnpm/action-setup@v6`, `setup-node@v7`, `setup-python@v7`, `upload-artifact@v7`, `upload-pages-artifact@v5`, `deploy-pages@v5`, and `create-pull-request@v8`.
- **Lighthouse Mobile `92 → 100/100`:** deferred full collection JSON hydration via `requestIdleCallback`, scoped heavy `backdrop-blur` to `sm:`+ viewports, and added `perf-card` content-visibility on `/catalog/` & `/franchises/`. Mobile `TBT` dropped `355ms → 65ms` (`CLS = 0`, Desktop remains `100/100`).
- **Full-Catalog Holdout (`n = 551`), Pareto Sweep & 5-Year Survival (`n = 145`):**
  - On niche titles `<400K` (`n = 425`), `rev_adj` achieves **statistically significant `p < 0.05`**: `West + rev_adj` vs `West avg` `Δρ = +0.0297` (`[+0.0098, +0.0511]`, `P(>0) = 0.999`); `MAL + rev_adj` vs `MAL` `+0.0195` (`[+0.0024, +0.0377]`, `P(>0) = 0.988`).
  - Pareto sensitivity sweep confirmed `rev_multiplier = 1.0` is the exact peak (`ρ = 0.5278`).
  - Non-eastern 5-year longitudinal survival (`n = 145`): `rev_adj` correlates `ρ = +0.4542` with late review mean (`passion_adj`: `+0.1108` vs `mal_score`: `+0.0225`).
- **Data backfill:** fetched 12 new valid AniDB entries (`516/552` cached).
- **Static JSON API v1 (`dist/api/v1/`):** zero-git-bloat build-time endpoints (`index.json`, `catalog.json`, `top50.json`, `lookup.json`, `anilist-lookup.json`, `anime/{mal_id}.json`).
- **OpenGraph `1200×630` JPEG cards (`dist/og/`):** generated via Pillow (`scripts/generate_og_cards.py`) for `/`, `/catalog/`, `/franchises/`, and every `/anime/[id]/` page with `twitter:card = summary_large_image`.
- **Franchises Hub (`/franchises/`):** chronological watch orders, funnel discounts, and inline SVG quality curves per franchise.
- **Weekly Rank Diff (`scripts/update_rank_snapshot.py`):** tracks risers/fallers (`data/rank_snapshot.json` + `public/data/rank_diff.json`), wired into `refresh-data.yml` and rendered in the dashboard hero when changes exist.
- **RU / EN i18n switcher (`src/utils/i18n.js`):** lightweight dictionary toggle in Navbar, persisted in `localStorage`.
- **Shareable Taste Compatibility (`src/utils/tasteShare.js`):** encodes top 25 rated IDs into `#taste=...` URL hash for backend-free friend matching inside `WatchlistDrawer`.
- **Browser Extension MV3 (`extension/`):** lightweight Chrome/Edge/Brave Manifest V3 overlay displaying Honest CQI, `Δ vs MAL`, archive rank, and badges on MAL, Shikimori, and AniList (including SPA navigation).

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
