# AnimeTop Honest CQI v1.55.0 Publish Pack

Full step-by-step publishing guide for every platform: [`docs/FULL_PUBLISH_GUIDE.md`](FULL_PUBLISH_GUIDE.md).

## What Changed in v1.55.0
- Added a lazy **DuckDB-WASM SQL sandbox** on `/developers/` and `/en/developers/`. The engine loads from jsDelivr only after a click (`0 KB` initial bundle cost). It includes 5 SQL presets over `catalog.parquet` (3,835 x 56) and `reading.parquet` (1,024 x 47), an editable query box, and CSV copy.
- Added **3 new reports** on `/insights/`, `/api/v1/`, and `dist_dataset/` (now 20 resources, 6.02 MB):
  1. `reading_vs_anime_inflation_report.json`: compares 1990s to 2020s trends. Reading drops on Bangumi (-1.160), AniList (-0.322), and Honest CQI (-0.477). Anime rises on Bangumi (+0.321), AniList (+1.468), and Honest CQI (+0.487).
  2. `studio_genre_specialization.json`: Empirical Bayes specialization matrix (k=4.0) for 77 studios and 721 studio-genre pairs.
  3. `most_divisive_report.json`: 1,897 notable titles (25k+ members) ranked by East-West gap and blind Qwen/Gemini ABSA disagreement. Top overall: No Game, No Life (2.887). Top East: FMAB 4-Koma (+1.872). Top West: Gintama: THE VERY FINAL (-1.872).
- Added charts `docs/release_v140/11_studio_genre_specialization.png` and `12_most_divisive_1960_2026.png`.
- Updated `release-dataset.yml` and `release-extension.yml` with `--clobber` upload fallbacks so simultaneous tag runs do not fail on HTTP 422.

## Short English Note (GitHub Release / Show HN)
> AnimeTop v1.55.0 adds a lazy in-browser DuckDB-WASM SQL sandbox on `/en/developers/` and three new reports across 3,835 anime (1960–2026) and 1,024 manga/novel titles: Reading vs Anime decade trends (opposite sign on Bangumi: -1.160 vs +0.321), Studio x Genre Empirical Bayes specialization (77 studios, 721 pairs), and the most culturally polarizing notable titles.
>
> Demo: https://artemchik103.github.io/animetop/en/
> Dataset (CC-BY-4.0, 20 files, SHA-256): https://github.com/ArtemChik103/animetop/releases/latest

## Manual External Uploads
- **Zenodo and Hugging Face Datasets:** upload `dist_dataset/` using [`docs/ZENODO_HF_CHECKLIST.md`](ZENODO_HF_CHECKLIST.md).
- **Chrome Web Store, Edge, Firefox AMO:** upload `animetop-extension-v2.18.0.zip` and `animetop-extension-firefox-v2.18.0.zip` from the repo root using [`docs/store/SUBMISSION_CHECKLIST.md`](store/SUBMISSION_CHECKLIST.md).
- **Habr, Show HN, Reddit, Dev.to:** copy drafts from [`docs/FULL_PUBLISH_GUIDE.md`](FULL_PUBLISH_GUIDE.md) and attach PNG charts from `docs/release_v140/`.
