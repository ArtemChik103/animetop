# AnimeTop Honest CQI v1.55.0 — Publish Pack

## What's New
- **Browser-only DuckDB-WASM SQL Sandbox** on `/developers/` (`/en/developers/`): lazy CDN import on click (`0 KB` initial bundle cost), 5 curated SQL presets over `catalog.parquet` (`3,835 × 56`) and `reading.parquet` (`1,024 × 47`), editable SQL editor, and CSV copy.
- **3 New Scientific Reports** (live on `/insights/`, mirrored to `/api/v1/`, bundled in `dist_dataset/` → `20` resources, `6.02 MB`):
  1. `reading_vs_anime_inflation_report.json` — opposite-sign cross-era trend (`1990s → 2020s`): Reading **Bangumi `−1.160`** (`slope −0.425/dec, ρ = −0.5260`), AniList `−0.322`, CQI `−0.477` vs Anime Bangumi `+0.321`, AniList `+1.468`, CQI `+0.487`.
  2. `studio_genre_specialization.json` — Empirical Bayes (`k=4.0`) specialization matrix across `77` studios and `721` pairs.
  3. `most_divisive_report.json` — `1,897` notable (`≥25k` members) titles ranked by `|East − West|` × blind Qwen↔Gemini ABSA MAE (`#1 div = No Game, No Life`, `2.887`; `#1 East = FMAB 4-Koma`, `+1.872`; `#1 West = Gintama: THE VERY FINAL`, `−1.872`).
- **2 New Publication Charts (`1200×675`):** `docs/release_v140/11_studio_genre_specialization.png` and `12_most_divisive_1960_2026.png`.
- **Race-safe GitHub Releases:** Both `release-dataset.yml` and `release-extension.yml` now share the `--clobber` upload fallback on simultaneous tag triggers.

## Short English Announcement (Show HN / Reddit / GitHub Release)
> **AnimeTop Honest CQI v1.55.0** adds a zero-backend **DuckDB-WASM SQL sandbox** directly in the browser (`0 KB` initial load; lazy-loads Parquet files `catalog.parquet` & `reading.parquet` only when clicked) plus three new empirical audits across 3,835 anime (1960–2026) and 1,024 manga/novel entries:
> - Reading vs Anime score trends move in opposite directions (`1990s→2020s` Bangumi: Reading **`−1.160`** vs Anime **`+0.321`**).
> - Empirical Bayes Studio × Genre specialization matrix (`77` studios, `721` pairs).
> - Most culturally polarizing anime (`East−West` gap × blind Qwen/Gemini ABSA disagreement).
>
> Live demo: https://artemchik103.github.io/animetop/en/ · SQL Sandbox: `/en/developers/` · Dataset release (CC-BY-4.0, 20 resources, SHA-256): https://github.com/ArtemChik103/animetop/releases/latest

## External Submissions (Manual User Uploads — Packs Ready)
The following external actions require personal account credentials and are intentionally left for manual upload:
- **Zenodo / Hugging Face Datasets:** upload `dist_dataset/` (`20` resources, `6.02 MB`, `datapackage.json`, `SHA256SUMS.txt`, `CITATION.cff`, `.zenodo.json`, `README.md` with HF YAML frontmatter). See `docs/ZENODO_HF_CHECKLIST.md`.
- **Chrome Web Store:** upload `dist_extension/animetop-extension-v2.18.0.zip` using `extension/SUBMISSION_CHECKLIST.md` and screenshots in `docs/store/`.
- **Habr / Show HN / Reddit:** use `docs/PUBLISH_ARTICLE_2026_RU_EN.md` + `docs/release_v140/01..12_*.png`.
