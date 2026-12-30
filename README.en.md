# AnimeTop — Honest CQI (v1.52)

**Language:** **EN** · [RU (README.md)](README.md)

**Live Demo:** [https://artemchik103.github.io/animetop/en/](https://artemchik103.github.io/animetop/en/) (Russian: [https://artemchik103.github.io/animetop/](https://artemchik103.github.io/animetop/))

Open-source, zero-backend statistical audit and interactive web dashboard for **Anime (1960–2026)** and **Reading Edition** (manga, light novels, manhwa, manhua, web novels). It calibrates real observed ratings across MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex, combining review retention, franchise funnel attrition, Empirical Bayes shrinkage, and blind two-model 5D LLM-ABSA. **Zero synthetic scores or fabricated reviews.**

## Key Datasets & Metrics
- **Anime Archive:** `3,835` unique titles across `83` collections (`5,222` ranked slots, `1960–2026`, `9,028` all-time candidates, `0` `"Unknown"` studios, **`2,003` `high` confidence**, **`861` `5/5` platforms**, `obs=2: 445`, **100% Filmarks checked** with `2,071` active / `2,226` valid, **`3,342` Bangumi cached / `3,174` active**, `3,629` dual-model blind `Qwen + Gemini` ensembles, `3,682/3,682` `why_loved_en`, `3,650/3,650` `main_complaint_en`, **`3,835/3,835` `pros_en`/`cons_en`**).
- **Reading Edition:** `1,024` titles (`manga`, `manhwa`, `light_novel`, `manhua`, `web_novel`), `998+` linked creators, **`897/1,024` (`87.6%`) Bangumi scores**, **`986/1,024` (`96.3%`) multi-platform**, **`877/1,024` (`85.6%`) blind 2M ABSA** (`764` MAL/AniList + **`113/113` uniform `Qwen + Gemini` Bangumi Chinese comment threads**, `834` active 2M pairs, **`ρ = 0.8622`**, **`MAE = 0.4335`**, `2,564` shared axes, `323` source↔anime pairs, `721` MAL reactions), **`860` `main_complaint_en`**, **`877` `why_loved_en`**, `332` anime adaptations linked (`266` linked to Studio Adaptation Index). *(Bangumi ABSA audit: `111` paired 2M, `ρ(Q,G) = 0.8768`, `MAE = 0.553`, `ρ` vs real Bangumi score `= 0.7298`; naive cross-set shift `−1.015` decomposed via stratified **`n = 60` (`12/format`) within-title audit** into **`−0.555` (`95% CI [−0.780, −0.331]`)** true ZH harshness + `45.3%` catalog-composition bias; Kruskal–Wallis **`H = 2.1171, p = 0.7142`** (`GLOBAL_SHIFT_CONSISTENT`, `0/10` pairwise CIs exclude zero); 5-fold OOF MAE `0.850 → 0.723 (shift) → 0.686 (affine)`. Non-destructive `aspects_aligned (+0.555)` layer is exposed separately while raw blind scores remain primary: all-pool `n=877` `ρ` vs `ref_score` is `0.3841` raw vs `0.3419` shifted.)*
- **End-of-Year 2026 & Open Dataset Releases:** Frozen **`retro_2026_final_snapshot.json`** (`SHA-256: 07130e14db2d…`, `/api/v1/retro-2026-final.json`, full summary in [`docs/YEAR_2026_SUMMARY.md`](docs/YEAR_2026_SUMMARY.md)); every `v*` GitHub Release automatically attaches `animetop-dataset-vX.Y.Z.tar.gz`, `SHA256SUMS`, and `datapackage.json` (`16` resources, `5.71 MB`, CC-BY-4.0) via [`.github/workflows/release-dataset.yml`](.github/workflows/release-dataset.yml) — permanent download link: **[`releases/latest`](https://github.com/ArtemChik103/animetop/releases/latest)**.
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

## Browser Extension & Userscript (`v2.17.0`)
Overlays Honest CQI ratings, `conf90 ±` intervals, `2–4Y` decay forecasts, `3M Arb` links, `Sort Bias` banners, and Reading Edition hover tooltips (including `ZH +0.584` Bangumi badge and `main_complaint_en`) on MAL, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB, and NovelUpdates. Built from a single source of truth ([`extension/content.js`](extension/content.js) via [`scripts/build_userscript.py`](scripts/build_userscript.py)).

## Machine-Readable API v1 & Open Dataset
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
