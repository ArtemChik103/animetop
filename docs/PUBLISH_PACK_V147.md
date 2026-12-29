# AnimeTop Honest CQI v1.47.0 — Release Highlights (`Ext v2.16.0`)

## What Changed in `v1.47.0`
- **91% smaller modal JS bundle:** `AnimeModal.js` dropped from `773.0 KB → 70.1 KB` (`−90.9%`) by removing 4 static JSON imports from `ModalOverviewTab.svelte` and serving `pros_en`, `cons_en`, `arb_3m`, `decay_2_4y`, and `studio_adapt` lazily via the existing `/api/v1/anime/{mal_id}.json` fetch. Enforced by a `< 180 KB` chunk-size guard in `tests/test_astro_build.py`.
- **100% English pros & cons (`3,835 / 3,835`):** Translated all remaining `1,835` titles (`92/92` batches, zero gaps) with Gemini 3.5 Flash Lite + Groq `openai/gpt-oss-120b` fallback.
- **Bangumi Reading pilot (`48/48` hit rate):** Sampled `490` real rated comments and `34` reviews (`9/48`) for missing-ABSA `manhua` (`25/25`) and `web_novel` (`23/23`) entries with `bgm_id` (`0` HTTP 403/429). Logged 2 shared `bgm_id` collisions (`290411`, `118878`) for deduplication before full ABSA integration in `v1.48`.
- **English README & Shareable 2026 Recap:** Added `README.en.md` (with RU/EN switcher in `README.md`), `Share 2026 Recap PNG` + copy-link bar (`Retro2026ShareBar.svelte`) on `/retro-2026/` and `/en/retro-2026/`, and clickable `#studio-adaptation-index` links on `ReadingDetailPage.astro` (`266/332` adaptations matched).
- **Browser Extension & Userscript `v2.16.0`:** Added `mc_en` (`main_complaint_en`) into `reading_lookup.json` and Reading hover tooltips (`SCHEMA_VERSION = 17`), rebuilt both ZIP packages, and refreshed `docs/store/` promo screenshots.
- **Full `sitemap.xml` (`9,754` URLs):** Removed the shadowing manual `sitemap.xml` overwrite in `astro.config.mjs` so `src/pages/sitemap.xml.ts` publishes `/retro-2026/`, `/en/retro-2026/`, and all `2,048` Reading Edition pages.
- **Cohesive Refactoring & Winter 2027 Dry-Run:** Extracted `LabResearchAccordions.astro` from `LabPage.astro` and `cqi_models.py` from `cqi.py` (with full re-exports). Verified live AniList GraphQL schema compatibility via `fetch_season_candidates.py --season WINTER --year 2027 --limit 25 --dry-run`.

## Links
- Live Dashboard: https://artemchik103.github.io/animetop/en/
- 2026 Year in Review: https://artemchik103.github.io/animetop/en/retro-2026/
- Open API v1: https://artemchik103.github.io/animetop/api/v1/summary.json
- English README: https://github.com/ArtemChik103/animetop/blob/master/README.en.md
