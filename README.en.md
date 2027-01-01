# AnimeTop — Honest CQI (v1.69.0)

**Language:** **EN** · [RU (README.md)](README.md)

**Live Demo:** [https://artemchik103.github.io/animetop/](https://artemchik103.github.io/animetop/) · **Russian:** [https://artemchik103.github.io/animetop/ru/](https://artemchik103.github.io/animetop/ru/) · **Dataset DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25789759.svg)](https://doi.org/10.5281/zenodo.25789759) · **Hugging Face:** [![HF Dataset](https://img.shields.io/badge/Dataset-pechkurofff%2Fanimetop--honest--cqi-yellow)](https://huggingface.co/datasets/pechkurofff/animetop-honest-cqi)

Open-source static statistical audit and web dashboard for **Anime (1960–2026)** and **Reading Edition**. Reading covers manga, light novels, manhwa, manhua, and web novels. It calibrates real observed scores from MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex. It adds review retention, franchise funnel attrition, Empirical Bayes shrinkage, and blind two-model 5D LLM-ABSA. It uses zero synthetic scores and zero fabricated reviews.

## Current Dataset Metrics (`v1.69.0`)
- **Anime Archive:** `3,838` unique titles in `83` collections (`5,222` ranked slots, `1960–2026`).
- **Studio & Confidence Coverage:** `0` `"Unknown"` studios. Tiers: `2,118` `high`, `1,534` `medium`, `186` `low`. Platforms: `1,240` `5/5`, `1,203` `4/5`, `952` `3/5`, `443` `2/5`.
- **Blind 2-Model ABSA:** `3,656` catalog titles (`0M: 182`, `1M: 0`, `3,804` ensemble keys, `MAE = 0.724`, `no_wl: 157`, `100%` `pros_cons_en`).
- **Annual Pool Coverage:** `2006–2026` all reach `>=3x` candidates (`modern_under_3x_count = 0`). Years `<=2005` reflect AniList's `pop >= 500` ceiling.
- **Bangumi, Filmarks & AniDB:** `v1.69.0` holds `3,363` unique Bangumi IDs (`0` duplicates), `2,483` valid Filmarks scores (`0` `/vod`, `0` zero-vote, `427.3 KB` minified), and `1,740` valid AniDB scores (`0` duplicates, cool-down active after HTTP `500: banned`). Audits: [anime_bangumi_dedup_report.json](public/data/anime_bangumi_dedup_report.json), [v167_audit_impact_report.json](public/data/v167_audit_impact_report.json), [v168_audit_impact_report.json](public/data/v168_audit_impact_report.json), [v169_audit_impact_report.json](public/data/v169_audit_impact_report.json), [rev_sensitivity_and_classic_gaps.json](public/data/rev_sensitivity_and_classic_gaps.json), [year_2026_post_audit_diff.json](public/data/year_2026_post_audit_diff.json), [missing_platform_bias_report.json](public/data/missing_platform_bias_report.json).
- **Reading Edition:** `1,024` titles (`manga`, `light_novel`, `manhwa`, `manhua`, `web_novel`), `986` multi-platform, `897` Bangumi scores (`914` matched `bgm_id` ceiling), `332` anime adaptations linked.
- **Open Dataset Bundle:** `41` CC-BY-4.0 resources (`6.02 MB`) with SHA-256 checksums and Frictionless `datapackage.json`.
  - GitHub Release download: [releases/latest](https://github.com/ArtemChik103/animetop/releases/latest)
  - Automated Hugging Face sync on every `v*` tag via `HF_TOKEN` in [release-dataset.yml](.github/workflows/release-dataset.yml).

## Recent Releases
- **v1.69.0:** Checked `86/86` `2000–2019` `obs=4` Filmarks targets (`0` new matches; minified `data/filmarks_cache.json` `594.6` to `427.3 KB` and `collections_manifest.json`). Checked `60` Bangumi JP targets (`+1` cached `6209 Macross 7 Plus`, `v=5` below threshold, `3,363` unique IDs). Aborted AniDB after canary header returned `200` and request `1/45` hit `500: banned`. Fetched `+12` classic MAL `sort=newest` reviews (`8/40`, `1,026` keys) and raised blind ABSA to `3,804` (`MAE = 0.724`, catalog `2M: 3,656`, `0M: 182`, `no_wl: 157`, `low: 186`). Added pure SSR [MissingPlatformBiasPanel.astro](src/components/MissingPlatformBiasPanel.astro) on `/lab/#missing-platform-bias` and two DuckDB presets (`missing_platform_ci`, `divisive_2020_2026`). Published [rev_sensitivity_and_classic_gaps.json](public/data/rev_sensitivity_and_classic_gaps.json) (`rev_adj` ON vs OFF `ρ = 0.9965`, Top-100 churn `17/100`, `900` pre-2000 gaps), chart `24` ([24_v169_rev_sensitivity_and_classic_gaps.png](docs/release_v140/24_v169_rev_sensitivity_and_classic_gaps.png)), updated notebooks, and expanded the bundle to `41` resources (`6.02 MB`).
- **v1.68.0:** Completed the `2020–2026` Filmarks tail pass (`+6` exact matches; reverted false positive `59807` and tightened `n_jp_base` matching, `2,483` valid). Fetched `+161` direct MAL `sort=newest` reviews (`19/35` titles, `986` keys) and pushed the blind ABSA ensemble to `3,800` (`MAE = 0.724`, catalog `2M: 3,652`, `0M: 186`, `no_wl: 160`). Confirmed Reading Edition MangaDex and Bangumi ceilings (`897/1,024` scores, `914` unique `bgm_id`) and refreshed all three `2027` radars on `2027-01-01`. Added read-only [Retro2026PostAuditDiff.astro](src/components/Retro2026PostAuditDiff.astro) on `/retro-2026/` (`0 KB` JS). Extracted `/api/v1/` generation into [emit_api_v1.mjs](scripts/emit_api_v1.mjs) (`astro.config.mjs`: `901` to `589` lines) and minified `4` `public/data/*.json` files. Added [missing_platform_bias_report.json](public/data/missing_platform_bias_report.json) (`CI obs2/obs5 = 1.382x`), chart `23` ([23_v168_missing_platform_bias.png](docs/release_v140/23_v168_missing_platform_bias.png)), updated notebooks, and expanded the bundle to `39` resources (`6.00 MB`, `high: 2,118`, `low: 188`, `5/5: 1,240`).
- **v1.67.0:** Fetched `+236` direct MAL `sort=newest` reviews (`20/42` titles). Recovered blind 2-model ABSA via [recover_absa_0m_v167.py](scripts/recover_absa_0m_v167.py) (`2M`: `3,604` to `3,646`, `0M`: `234` to `192`, `no_wl`: `181` to `168`, ensemble `3,796`, `MAE = 0.725`). Added `+10` exact `2020–2026` Filmarks matches (`2,467` to `2,477`; AniDB stayed in cool-down). Published read-only [year_2026_post_audit_diff.json](public/data/year_2026_post_audit_diff.json) (`#1` unchanged, `5/10` shifted, *Black Clover S2* at `#18`, *Takopii no Genzai* at `#8`). Guarded [freeze_retro_2026_final.py](scripts/freeze_retro_2026_final.py). Added anime Bangumi uniqueness and Filmarks `/vod` and zero-vote guards to [test_cache_schemas.py](tests/test_cache_schemas.py). Wired dedup, Filmarks, and diff steps into [refresh-data.yml](.github/workflows/refresh-data.yml). Minified `8` `data/*.json` files (`-129.3 KB`), synced **Extension / Userscript `v2.23.0`** (`0` `innerHTML`), and added chart `22` ([22_v167_absa_and_year2026_diff.png](docs/release_v140/22_v167_absa_and_year2026_diff.png)). Expanded the bundle to `37` resources (`6.16 MB`, `high`: `2,098` to `2,112`).
- **v1.66.0:** Added `--prefer-obs4` to [fetch_anidb_cache.py](scripts/fetch_anidb_cache.py) (`+92` blockbuster AniDB ratings before HTTP `500: banned` stop, `1,740` valid). Added `Dr. STONE: STONE WARS` on Filmarks (`21,064` marks). Translated `52/52` missing `pros_cons_en` entries (`3,887` keys). Minified `8` `data/*.json` files (`-925.1 KB`). Verified Winter 2027 dry-run (`40` tracked, `1` rated). Updated [animetop_honest_cqi_eda.ipynb](notebooks/animetop_honest_cqi_eda.ipynb) and expanded the bundle to `35` resources (`5/5`: `1,146` to `1,240`; `high`: `2,096` to `2,098`).
- **v1.65.0:** Closed `26` `obs=4` Bangumi gaps (`3,362` unique IDs). Added [backfill_filmarks_obs4.py](scripts/backfill_filmarks_obs4.py) (`+80` verified Filmarks blockbusters, `6310` votes fixed to `169`, `0` zero-vote). Added `+99` AniDB scores (`1,648`, compacted cache `-110.8 KB`) and set `SKIP_OG: '1'` in `e2e.yml`. Added chart `21` ([21_v164_dedup_and_coverage.png](docs/release_v140/21_v164_dedup_and_coverage.png)) and re-ran [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb). Expanded the bundle to `34` resources (`5/5`: `1,002` to `1,146`; `high`: `2,037` to `2,096`).
- **v1.64.0:** Added [audit_dedup_anime_bangumi.py](scripts/audit_dedup_anime_bangumi.py) (`170` shared groups, `182` duplicates removed, `0` remaining), recovered `+48` unique Bangumi matches (incl. `Vivy`, *Demon Slayer Mugen Train Movie*, *Spice and Wolf II*, *Higurashi Kai*), `+114` Filmarks movies (repaired `40/40` `/vod` URL vote bugs), and `+98` AniDB scores (`5/5`: `895` to `1,002`, `high`: `2,010` to `2,037`). Aligned `spring_2027_radar.json` (`fetched_at`, `source`), verified Winter 2027 readiness (`1/12` adaptation pairs aired, `hash_ok=True`), expanded dataset bundle to `33` resources (`6.13 MB`), and updated [WINTER_2027_LAUNCH_RUNBOOK.md](docs/WINTER_2027_LAUNCH_RUNBOOK.md).
- **v1.63.0:** Added [backfill_bangumi_top_missing.py](scripts/backfill_bangumi_top_missing.py) and `6` manual probes (`+18` Bangumi mega-hits, `5/5: 864` to `895`, `obs=2: 392` to `382`, `high: 2,007` to `2,010`). Recovered `+38` valid Filmarks movie scores (`2,272 / 3,961`), compacted [fetch_filmarks_cache.py](scripts/fetch_filmarks_cache.py), published [bangumi_jp_impact_report.json](public/data/bangumi_jp_impact_report.json) and `/api/v1/bangumi-jp-impact.json`, refreshed `spring_2027_radar.json` (`40` titles), synced `refresh-data.yml` and `e2e.yml`, and updated [DATASET_CARD.md](docs/DATASET_CARD.md).
- **v1.62.0:** Added [backfill_bangumi_jp_native.py](scripts/backfill_bangumi_jp_native.py) (`+42` matches, `low: 187->186`, `obs=2: 398->392`, `5/5: 862->864`). Shared one `ProcessPoolExecutor` across giant collections (`727.6s` to `556.4s`). Added `no_mean_rev` ablation (`2022–2023`: `em_std=1.294`, `nomr_rho=0.5145`), [check_api_v1_schema.py](scripts/check_api_v1_schema.py) in CI, extension ZIP cleanup, refreshed `winter_2027_radar.json`, and updated [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.61.0:** Split giant `all-time` and `era-*` pools across `ProcessPoolExecutor` (`727.6s` to `580.0s`). Verified `2001–2005` AniList `pop >= 500` cap (`modern_under_3x_count = 0`). Added `4` exact Bangumi matches and `26` MAL reviews (`Baki Hanma +20`, `KENGAN ASHURA S2 +6`). Added [rating_decay_oot_2022_2023.json](public/data/rating_decay_oot_2022_2023.json), [reading_format_calibration_report.json](public/data/reading_format_calibration_report.json), charts `19–20`, full `/api/v1/` report mirrors, and **Extension / Userscript `v2.22.0`** (`Fall 2027` link, era pills, `0` `innerHTML`).
- **v1.60.0:** Backfilled `2006–2008` to `300+` candidates, `Filmarks 2020–2026`, and `103` newcomer MAL reviews. Added `fall_2027_radar.json`, charts `17–18`, `/api/v1/` science endpoints, and executed [animetop_honest_cqi_eda.ipynb](notebooks/animetop_honest_cqi_eda.ipynb). Enabled automatic Hugging Face sync on release tags.
- **v1.59.0:** Froze Summer 2027 `t0` (`5f0aa79919ad...`). Switched per-title OG cards to WebP `840x441 q=48` (`og=90.9 MB`, `dist=539.6/720 MB`). Added LOPO ablation, era calibration stability, bootstrap CI reports, and dataset changelog.
- **v1.58.0:** Set English as default at `/`, moved Russian to `/ru/`, and kept canonical `/en/*` redirects via `RedirectStub.astro`.

## Key Scientific Findings
- **LOPO Ablation (Anime `5/5`, `n=1,240`):** Removing `Filmarks` changes Top-50 most (`churn=18%`, `rho=0.9850`). Across all `3,838` titles, `Bangumi` drives the largest shift (`churn=22%`, `rho=0.9650`).
- **LOPO Ablation (Reading `3+`, `n=759`):** Removing `Bangumi` causes the largest change (`churn=24%`, `rho=0.9428`).
- **Era Calibration Stability (`n=3,838`):** Old-era relief decreases monotonically: `pre_2001 +0.471`, `2001–2009 +0.354`, `2010–2019 +0.181`, `2020–2026 -0.141`.
- **2–4Y Rating Decay OOT:** Clean `2016–2019` Ridge (`OOT=231`): `RMSE=0.8817` vs zero `0.9828`, `rho=0.3770`, centered `rho=0.3816`. On `2022–2023` (`n=44`, matured end-2026), raw drift jumps `+0.6197` (`centered +0.6791`, `centered rho=0.8009`, `no_mean_rev rho=0.5028`) because MAL global review means shift under `sort=newest`.
- **Reading Format Calibration (`n=1,024`, 2,000x bootstrap):** `AniList - Bangumi` is `+0.7215` overall `[0.6645, 0.7773]`. Adaptation delta (`Anime - Source CQI`) averages `-0.1790` (`n=332`).
- **Sequel Decay (`n=564` pairs):** Within the same IP, `MAL` rises `+0.081` while `CQI` drops `-0.200` (`-0.125` without funnel discount).

## Main Routes
| Section | English | Russian |
| :--- | :--- | :--- |
| Dashboard | [`/`](https://artemchik103.github.io/animetop/) | [`/ru/`](https://artemchik103.github.io/animetop/ru/) |
| Global Catalog | [`/catalog/`](https://artemchik103.github.io/animetop/catalog/) | [`/ru/catalog/`](https://artemchik103.github.io/animetop/ru/catalog/) |
| Reading Edition | [`/reading/`](https://artemchik103.github.io/animetop/reading/) | [`/ru/reading/`](https://artemchik103.github.io/animetop/ru/reading/) |
| 2026 Year in Review | [`/retro-2026/`](https://artemchik103.github.io/animetop/retro-2026/) | [`/ru/retro-2026/`](https://artemchik103.github.io/animetop/ru/retro-2026/) |
| Winter / Spring / Summer 2027 | [`/winter-2027/`](https://artemchik103.github.io/animetop/winter-2027/) | [`/ru/winter-2027/`](https://artemchik103.github.io/animetop/ru/winter-2027/) |
| Open Validation Lab | [`/lab/`](https://artemchik103.github.io/animetop/lab/) | [`/ru/lab/`](https://artemchik103.github.io/animetop/ru/lab/) |
| Methodology | [`/methodology/`](https://artemchik103.github.io/animetop/methodology/) | [`/ru/methodology/`](https://artemchik103.github.io/animetop/ru/methodology/) |
| Static API v1 & DuckDB SQL | [`/developers/`](https://artemchik103.github.io/animetop/developers/) | [`/ru/developers/`](https://artemchik103.github.io/animetop/ru/developers/) |

Legacy `/en/*` URLs redirect to the root English routes and keep query strings and hashes.

## Browser Extension & Userscript (`v2.23.0`)
Overlays Honest CQI scores, confidence tiers, era cohort pills, `SRC` deltas, and `2–4Y` decay forecasts. It also adds `3M Arb` links, `Sort Bias` notes, and Reading tooltips across nine supported sites. Built from [extension/content.js](extension/content.js) with zero `innerHTML` sinks.
- Userscript: [Greasy Fork](https://greasyfork.org/ru/scripts/613818-animetop-honest-cqi-overlay)
- Chrome & Firefox MV3 ZIPs: [releases/latest](https://github.com/ArtemChik103/animetop/releases/latest)

## Charts, Notebooks & API v1
- **Charts:** `24` dark-theme PNG figures in `docs/release_v140/` (`01` through `24`).
- **Notebooks:** [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb) and [animetop_honest_cqi_eda.ipynb](notebooks/animetop_honest_cqi_eda.ipynb) (loads Hugging Face Parquet with local fallback).
- **API v1 & Tables:** `/api/v1/index.json`, `/api/v1/openapi.json`, `/api/v1/summary.json`, `/api/v1/catalog.parquet`, `/api/v1/catalog.csv`, `/api/v1/reading.parquet`, `/api/v1/reading.csv`, `/api/v1/anime/{mal_id}.json`, and `/llms.txt`.
- **Winter 2027 Runbook:** [docs/WINTER_2027_LAUNCH_RUNBOOK.md](docs/WINTER_2027_LAUNCH_RUNBOOK.md) · **Dataset Card:** [docs/DATASET_CARD.md](docs/DATASET_CARD.md) · **Citation:** [CITATION.cff](CITATION.cff)

## Local Development
```bash
pnpm install
pnpm run check          # astro check + tsc --noEmit + svelte-check
pnpm run test:frontend  # Node frontend unit tests
pnpm run build          # Static build + WebP posters + API v1 + OG cards
python -m pytest -n auto -m "not e2e"
```

## License
MIT License. See [LICENSE](LICENSE).
