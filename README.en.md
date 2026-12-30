# AnimeTop — Honest CQI (v1.58)

**Language:** **EN** · [RU (README.md)](README.md)

**Live Demo:** [https://artemchik103.github.io/animetop/](https://artemchik103.github.io/animetop/) (Russian: [https://artemchik103.github.io/animetop/ru/](https://artemchik103.github.io/animetop/ru/)) · **Dataset DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25789759.svg)](https://doi.org/10.5281/zenodo.25789759) · **Hugging Face:** [![HF Dataset](https://img.shields.io/badge/🤗%20Dataset-pechkurofff%2Fanimetop--honest--cqi-yellow)](https://huggingface.co/datasets/pechkurofff/animetop-honest-cqi)

Open-source, zero-backend statistical audit and interactive web dashboard for **Anime (1960–2026)** and **Reading Edition** (manga, light novels, manhwa, manhua, web novels). It calibrates real observed ratings across MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex, combining review retention, franchise funnel attrition, Empirical Bayes shrinkage, and blind two-model 5D LLM-ABSA. **Zero synthetic scores or fabricated reviews.**

## Key Datasets & Metrics
- **Anime Archive:** `3,835` unique titles across `83` collections (`5,222` ranked slots, `1960–2026`, `9,028` all-time candidates, **`0` `"Unknown"` studios** (zero `"Unknown Studio"`), **`2,004` `high` / `1,643` `medium` / `188` `low`**, **`861` `5/5` platforms**, **`obs=2: 399` (`< 400`!)**, **100% Filmarks checked** (`2,071` active / `2,226` valid), **100% 7-decade Bangumi checked** (`3,407` cached / **`3,239` active, `84.5%`**), `3,629` dual-model blind `Qwen + Gemini` ensembles, `3,682/3,682` `why_loved_en`, `3,650/3,650` `main_complaint_en`, **`3,835/3,835` `pros_en`/`cons_en`**).
- **Reading Edition:** `1,024` titles (`manga`, `manhwa`, `light_novel`, `manhua`, `web_novel`), `998+` linked creators, **`897/1,024` (`87.6%`) Bangumi scores**, **`618/1,024` MangaDex**, **`986/1,024` (`96.3%`) multi-platform**, **`759` `high` / `223` `medium` / `42` `low`**, **`877/1,024` (`85.6%`) blind ABSA** (**`865/877 = 98.6%` active 2M pairs**, only `1` 1-model left, `2,627` shared axes, **`ρ = 0.8496`**, **`MAE = 0.4435`**, `323` source↔anime pairs `ρ(z) = 0.3312`, `721` MAL reactions), **`860` `main_complaint_en`**, **`877` `why_loved_en`**, `332` anime adaptations linked (`266` linked to Studio Adaptation Index). *(Paired `+271` Bangumi impact audit: global `ρ = 0.9793`, `high: 620 → 759`, `low: 83 → 42`, `manhwa n=74: BGM−ref = −1.289, rank gain = −62.5`. Bangumi ZH within-title `n = 60` (`12/format`): shift **`−0.555` (`95% CI [−0.780, −0.331]`)**, Kruskal–Wallis **`H = 2.1171, p = 0.7142`** (`GLOBAL_SHIFT_CONSISTENT`).)*
- **End-of-Year 2026 & Open Dataset Releases:** Frozen **`retro_2026_final_snapshot.json`** (`SHA-256: 34b76249bd6e…`, `/api/v1/retro-2026-final.json`, full summary in [`docs/YEAR_2026_SUMMARY.md`](docs/YEAR_2026_SUMMARY.md), publishable RU+EN article pack in [`docs/PUBLISH_ARTICLE_2026_RU_EN.md`](docs/PUBLISH_ARTICLE_2026_RU_EN.md), launch pack in [`docs/PUBLISH_PACK_V155.md`](docs/PUBLISH_PACK_V155.md)); every `v*` GitHub Release automatically attaches `animetop-dataset-vX.Y.Z.tar.gz`, `SHA256SUMS`, and `datapackage.json` (`20` resources, `6.02 MB`, CC-BY-4.0) via [`.github/workflows/release-dataset.yml`](.github/workflows/release-dataset.yml) — permanent download link: **[`releases/latest`](https://github.com/ArtemChik103/animetop/releases/latest)**.
- **v1.58 English-Default Root (`/`), Russian `/ru/` & Canonical `/en/*` Redirects:** Swapped all 22 mirrored routes (`5,527` pages) so English is served at `/` (`hreflang="x-default"`), Russian lives at `/ru/` (`hreflang="ru"`), and legacy `/en/*` links redirect cleanly via `RedirectStub.astro` (preserving query/hash); updated `i18n.js`, `Layout.astro`, `sitemap.xml`, `llms.txt`, RSS feeds, `sw.js`, and **Extension / Userscript v2.20.0**.
- **v1.57 Within-Franchise Sequel Decay, ABSA 5D Decomposition & Ext v2.19.0:** Added `franchise_sequel_decay_report.json` (`216` franchises / `560` paired sequels vs own S1 root: `ΔMAL = +0.080` vs `ΔCQI = −0.207`, `ex-funnel = −0.132`), `absa_impact_report.json` (standardized Ridge + bootstrap 95% CI: Animation drives Western lift `β = −0.156*` on `E−W` and MAL bonus `β = −0.098*` on `CQI−MAL`), PNG charts `15–16`, curated DuckDB SQL recipes + `Cite (DOI)` button, `t0`/`v2_t0` SHA-256 verification badges on `/movers/`, **Extension / Userscript v2.19.0** (0 `innerHTML` sinks, polarization & sequel pills, SQL deep link), `840×441 q=48` progressive OG cards (`~−31 MB` full build), CI `check_dist_budget.py` guard, `sync_hf_dataset.py`, `build_monday_cron_digest.py`, and `appStateHelpers.js` refactor (`23` open-dataset resources).
- **v1.56 Length & Format Audit, Charts 13–14 & `dist/` Slimming:** Added `length_format_report.json` (`Standalone Δ = +0.380` vs `Sequel Δ = −0.153`, TV mean episodes `1960s: 64.3 → 2020s: 14.3`), inline SVG Reading-vs-Anime trend chart, PNG charts `13–14`, DuckDB-WASM `#sql=` share links + `Copy Markdown` + 3 extra presets (`2026 Hype Drops`, `Top Adapted Pairs`, `Format Breakdown`), and deduplicated Astro's `4.9 KB` inline `astro-island` runtime into a single cached `/_astro/astro-island-rt.js` across 7,700 HTML pages (`−35.86 MB` deployment savings; `21` open-dataset resources).
- **v1.55 Interactive SQL & 3 New Science Reports:** Lazy browser-only **DuckDB-WASM SQL Sandbox** on [`/en/developers/`](https://artemchik103.github.io/animetop/en/developers/) (`0 KB` initial load impact; queries `catalog.parquet` & `reading.parquet` with 5 presets and CSV export); **Reading vs Anime Score Trends** (`1990s→2020s` opposite sign: Reading Bangumi **`−1.160`** vs Anime **`+0.321`**), **Studio × Genre EB Specialization** (`77` studios, `721` pairs, `k=4.0`), and **Most Divisive & Culturally Polarizing (`1960–2026`)** (`1,897` notable `≥25k`) on [`/en/insights/`](https://artemchik103.github.io/animetop/en/insights/) and `/api/v1/`.
- **Performance & SEO:** `AnimeModal.js` slimmed from `773.0 KB → 70.1 KB` (`−90.9%`, all `dist/_astro/*.js` chunks `< 180 KB` enforced by CI test), `reading_lite.json` slimmed `1,012.8 KB → 745.7 KB` (`−26.4%`) via lazy `reading_text.json`, `catalog_lite.json` slimmed **`3,346.8 KB → 3,233.6 KB` (`−113.2 KB` lossless)** by omitting default `/posters/{mal_id}.webp`, `data/reading_raw_cache.json` minified `4.67 MB → 2.53 MB`, `sitemap.xml` expanded to `9,754` URLs.
- **Statistical Audits:**
  - **2–4Y Rating Decay (clean chronological 2006–2019):** `N = 826`, `OOT = 230`, `RMSE = 0.8842` vs zero `0.9895` / const `1.0176`, `ρ = 0.3905`, centered `ρ = 0.4063`, metadata-only `ρ = 0.0366`. Post-2020 `sort=suggested` vs `sort=newest` confounding is explicitly isolated.
  - **Studio Adaptation Index:** `313` paired works (`292` franchise-deduplicated `(studio, franchise)` pairs) with EB uplift and per-axis Z-shifts (`plot`, `characters`, `pacing`, `visuals`).
  - **Inter-model Blind ABSA (`Qwen vs Gemini`):** `N = 3,620`, `ρ = 0.7686`, `ICC(2,1) = 0.7604`, `MAE = 0.635`.
  - **MAL Sort Bias:** `sort=suggested` vs `sort=newest` (`std −17.8%` on Anime, `−32.2%` on Reading Edition).
  - **Frozen 2027 Pre-season Forecasts:** SHA-256 locked `winter_t0`, `winter_v2_t0`, `spring_t0`, and `adaptation_2027_predictions_t0.json` (`12` adaptation pairs).

## Main Routes
| Section | English | Russian |
| :--- | :--- | :--- |
| Dashboard | [`/en/`](https://artemchik103.github.io/animetop/en/) | [`/`](https://artemchik103.github.io/animetop/) |
| Global Catalog | [`/en/catalog/`](https://artemchik103.github.io/animetop/en/catalog/) | [`/catalog/`](https://artemchik103.github.io/animetop/catalog/) |
| Reading Edition | [`/en/reading/`](https://artemchik103.github.io/animetop/en/reading/) | [`/reading/`](https://artemchik103.github.io/animetop/reading/) |
| 2026 Year in Review | [`/en/retro-2026/`](https://artemchik103.github.io/animetop/en/retro-2026/) | [`/retro-2026/`](https://artemchik103.github.io/animetop/retro-2026/) |
| Winter / Spring 2027 | [`/en/winter-2027/`](https://artemchik103.github.io/animetop/en/winter-2027/) | [`/winter-2027/`](https://artemchik103.github.io/animetop/winter-2027/) |
| Open Validation Lab | [`/en/lab/`](https://artemchik103.github.io/animetop/en/lab/) | [`/lab/`](https://artemchik103.github.io/animetop/lab/) |
| Methodology | [`/en/methodology/`](https://artemchik103.github.io/animetop/en/methodology/) | [`/methodology/`](https://artemchik103.github.io/animetop/methodology/) |
| Static API v1 & Docs | [`/en/developers/`](https://artemchik103.github.io/animetop/en/developers/) | [`/developers/`](https://artemchik103.github.io/animetop/developers/) |

## Browser Extension & Userscript (`v2.18.0`)
Overlays Honest CQI ratings, `conf90 ±` intervals, `2–4Y` decay forecasts, `3M Arb` links, `Sort Bias` banners, `2026 Summary / Final JSON` links, and Reading Edition hover tooltips (including **`ZH +0.555`** Bangumi badge from `n=60` Kruskal–Wallis audit and `main_complaint_en`) on MAL, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB, and NovelUpdates. Built from a single source of truth ([`extension/content.js`](extension/content.js) via [`scripts/build_userscript.py`](scripts/build_userscript.py)). Install via **[Greasy Fork](https://greasyfork.org/ru/scripts/613818-animetop-honest-cqi-overlay)** (Tampermonkey / Violentmonkey) or download Chrome/Firefox ZIPs from [releases/latest](https://github.com/ArtemChik103/animetop/releases/latest).

- **Winter 2027 Runbook & Charts:** Operational checklist at [`docs/WINTER_2027_LAUNCH_RUNBOOK.md`](docs/WINTER_2027_LAUNCH_RUNBOOK.md), plus 14 publication PNG charts in `docs/release_v140/` (including [`13_reading_vs_anime_trends.png`](docs/release_v140/13_reading_vs_anime_trends.png) and [`14_length_and_format_effect.png`](docs/release_v140/14_length_and_format_effect.png)).
- **Machine-Readable API v1 & Open Dataset**
- Summary & OpenAPI 3.1: `/api/v1/summary.json`, `/api/v1/openapi.json`
- Flat tables (UTF-8 CSV & Snappy Parquet): `/api/v1/catalog.csv`, `/api/v1/catalog.parquet`, `/api/v1/reading.csv`, `/api/v1/reading.parquet`
- Per-title JSON (including lazy `pros_en`/`cons_en`, `decay_2_4y`, `studio_adapt`, `arb_3m`): `/api/v1/anime/{mal_id}.json`
- AI/Research brief: `/llms.txt` · Sitemap: `/sitemap.xml`
- Dataset card, Zenodo & citation: [`docs/DATASET_CARD.md`](docs/DATASET_CARD.md) · [`.zenodo.json`](.zenodo.json) · [`CITATION.cff`](CITATION.cff)
- Reproducibility notebook: [`notebooks/reproduce_honest_cqi.ipynb`](notebooks/reproduce_honest_cqi.ipynb)

## Local Development
```bash
pnpm install
pnpm run check          # astro check + tsc --noEmit + svelte-check
pnpm run test:frontend  # Node frontend unit tests
pnpm run build          # Static build + WebP posters + API v1 + OG cards
python -m pytest -n auto -m "not e2e"
```

## License
MIT License. See [`LICENSE`](LICENSE).
