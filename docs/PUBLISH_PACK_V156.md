# AnimeTop Honest CQI v1.56.0 Release Notes

## Changes
- Added **Length, Format & Sequel Effect Audit** (`scripts/build_length_format_report.py`, `public/data/length_format_report.json`, `/api/v1/length-format.json`, panel `#length-format-effect` on `/insights/`).
  - Standalone entries (`n=3,175`): Honest CQI `7.667` vs MAL `7.287` (`Δ=+0.380`, East−West `+0.601`, retention `91.9%`).
  - Sequels (`n=660`): Honest CQI `7.907` vs MAL `8.060` (`Δ=−0.153`, East−West `−0.050`, retention `95.9%`).
  - Mean TV series length dropped from `64.3` episodes (1960s) to `14.3` episodes (2020s).
- Added inline SVG Reading vs Anime trend chart to `V155SciencePanels.svelte` and two PNG charts in `docs/release_v140/`: `13_reading_vs_anime_trends.png` and `14_length_and_format_effect.png`.
- Upgraded `DuckDbSandbox.svelte` on `/developers/`: shareable `#sql=` URL hashes, `Copy Markdown` export, and 3 presets (`2026 Hype Drops`, `Top Adapted Pairs`, `Format Breakdown`).
- Externalized Astro's repeated `4.9 KB` inline `astro-island` runtime into a single cached `/_astro/astro-island-rt.js` file inside `astro.config.mjs` (saves **`35.86 MB`** across `7,700` HTML pages).
- Retried the single `status=0` Bangumi comment entry (`129341` / `bgm=466006`, HTTP 200, 0 comments); verified `207/207` cache entries are HTTP 200. Confirmed `122` missing MangaDex comics and Reading Shikimori RU gaps (`batches 2–3: 0 hits`) are at their natural source ceiling.
- Added `docs/store/habr_cover_780x440.png` and verified Winter 2027 dry-run (`40 tracked, 1 rated`, frozen baselines untouched).
- Extended `dist_dataset/` to `21` resources (`6.02 MB`).
