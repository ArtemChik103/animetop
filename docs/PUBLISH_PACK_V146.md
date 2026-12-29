# Publish Pack — AnimeTop Honest CQI v1.46.0

## Key Verified Headlines (2026-12-30)
- **De-confounded 2–4Y Rating Aging Model:** clean chronological `2006–2019` cohort with fixed `+2..4y` horizon (`N=826`, `OOT=230`): `RMSE=0.8842` vs `zero=0.9895` (`const=1.0176`), `ρ=0.3905`, year-centered `ρ=0.4063`, metadata-only `ρ=0.0366` (explicitly showing mean reversion drives almost all gain). Post-2020 mixed-sort slice (`n=123`, raw `+0.40`) is excluded and documented as `sort=suggested` vs `sort=newest` confounding.
- **Studio Adaptation Index (Franchise-Dedup + Axis Z-Shifts):** `314` unique anime pairs / `292` unique `(studio, franchise)` pairs. Dedup EB leaders: `Artland (+0.201)`, `ufotable (+0.170)`, `Studio Pierrot (+0.153, n=11)`, `Kyoto Animation (+0.147, n=8; visuals +0.932!)`, `Hal Film Maker (+0.147, n=3)`, `Bones (+0.146, n=8)`.
- **Full EN Coverage & Data Backfills:** Anime `pros_en`/`cons_en` doubled **`1 000 → 2 000`** (`Top-2000`), `main_complaint_en: 3 650/3 650`, Reading `main_complaint_en: 754/754`, Reading `mal_id` search checked `199/199` (`+5` exact matches, `+2` RU titles).
- **UI + Extension `v2.15.0`:** `2–4Y` forecast & `Adapt` chips on `/anime/[id]/`, `ModalOverviewTab`, and browser extension/userscript `v2.15.0` (with `main_complaint_en` hover + `/retro-2026/` link).
- **SEO & CI Automation:** `sitemap.xml` (11K+ URLs), `robots.txt`, dedicated `og/retro-2026.jpg`, `/retro-2026/` covered in `audit_a11y.py` & `test_browser_e2e.py`, `e2e.yml` auto-runs on `v*` tags.

## Release Assets (`docs/release_v140/`)
- `07_studio_adaptation_index.png` (Franchise-Dedup)
- `08_recency_decay_forecast.png` (De-confounded 2006–2019 + confounded 2020s* footnote)
