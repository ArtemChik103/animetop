---
license: cc-by-4.0
task_categories:
  - tabular-regression
  - text-classification
language:
  - en
  - ru
tags:
  - anime
  - manga
  - ranking
  - debiasing
  - empirical-bayes
  - llm-evaluation
  - cross-cultural
size_categories:
  - 1K<n<10K
pretty_name: AnimeTop Honest CQI Dataset
configs:
  - config_name: anime_catalog
    data_files:
      - split: train
        path: catalog.parquet
  - config_name: reading_catalog
    data_files:
      - split: train
        path: reading.parquet
---

# AnimeTop — Honest CQI Dataset Card (v1.72.0)

> Reproducible EDA notebook (loads `catalog.parquet` & `reading.parquet` from Hugging Face): [`notebooks/animetop_honest_cqi_eda.ipynb`](https://github.com/ArtemChik103/animetop/blob/master/notebooks/animetop_honest_cqi_eda.ipynb)

Open, reproducible cross-platform quality audit for **Anime (1960–2026: `3,838` unique titles, `83` collections, `5,222` ranked slots)**. **Reading Edition (`1,024` titles):** manga `340`, light novels `200`, manhwa `200`, manhua `200`, web novels `84`. Zero synthetic ratings or reviews. Every score, vote count, snippet, comment, and timestamp comes strictly from observed public sources.

**1-Click Archive Download (CC-BY-4.0, `.tar.gz` + `SHA256SUMS`):** [github.com/ArtemChik103/animetop/releases/latest](https://github.com/ArtemChik103/animetop/releases/latest) · **Zenodo DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25789759.svg)](https://doi.org/10.5281/zenodo.25789759) · **Hugging Face:** [pechkurofff/animetop-honest-cqi](https://huggingface.co/datasets/pechkurofff/animetop-honest-cqi)

## Coverage Highlights (`v1.72.0`)
- **Anime (`3,838` titles):** **`0` unknown studios**, **`2,140` `high` / `1,521` `medium` / `177` `low`**, **`1,246` `5/5` platforms**, **`obs=2: 417`** (`obs=3: 952`, `obs=4: 1,223`). Blind 2-model ABSA covers **`3,670` catalog titles** (`0M: 168`, `1M: 0`, **`3,821` ensemble keys**, `MAE = 0.725`, `no_wl: 145`). Filmarks holds **`2,484` valid scores** (`0` `/vod`, `0` zero-vote, year-mismatch guard enabled, minified). AniDB holds **`1,740` valid scores** (`0` duplicates, cool-down after HTTP `500: banned`). Bangumi holds **`3,420` unique `bangumi_id` entries** (`0` duplicates, year-mismatch guard enabled). Pool coverage has `modern_under_3x_count = 0` (`2001–2005` capped at AniList `pop >= 500`), across `47` CC-BY-4.0 resources (`6.00 MB`).
- **v1.61–v1.72 Additions:** `v172_audit_impact_report.json` (`ensemble: 3,821`, `2M: 3,668` to `3,670`, `0M: 170` to `168`, `high: 2,135` to `2,140`, `obs=2: 423` to `417`, `Bangumi +12` cached / `+11` active, `updated: 13`). `east_west_decade_shift.json` (`n=3,421`, 60-year East−West gap `1960s +0.8940` to `2020s −0.1156`, `2020s−1990s all = −0.9141 [−0.9634, −0.8654]`, `standalone = −0.8235`, `obs=5 = −0.5765`). `v171_audit_impact_report.json` (`ensemble: 3,819`, `2M: 3,659` to `3,668`, `0M: 179` to `170`, `low: 186` to `177`, `5/5: 1,243` to `1,246`, `high: 2,124` to `2,135`, `obs=2: 436` to `423`, `Bangumi +31/−2`, `9` collision fixes, `updated: 1,238`). `genre_adaptation_matrix.json` (`pairs=314`, `17` genres with `n >= 8`, top `Music +0.0089`, bottom `Horror −0.4571`). `v170_audit_impact_report.json` (`ensemble: 3,807`, `2M: 3,656` to `3,659`, `0M: 182` to `179`, `5/5: 1,240` to `1,243`, `high: 2,118` to `2,124`, `obs=2: 443` to `436`, `Bangumi +17` and 2 collision fixes, `Filmarks +1` *Pom Poko*). `studio_source_selection_bias.json` (`dedup_n=292`, `OLS slope = −0.0160`, `R² = 0.0001`, `ρ(src,Δ) = 0.0351`, `ρ(src,anime) = 0.5269`, `19` studios with `n >= 4`, top `Bones +0.228`). `v169_audit_impact_report.json` (`ensemble: 3,804`, `Filmarks 2000–2019 obs=4: 0/86` ceiling). `rev_sensitivity_and_classic_gaps.json` (`rev_adj` ON vs OFF: global `ρ = 0.9965`, Top-100 churn `17/100`, `897` pre-2000 classics missing East platforms). `missing_platform_bias_report.json` (`obs=2/obs=5` CI width ratio `1.457x`, `delta(obs2−obs5) = −0.1979`). Earlier reports include `v168_audit_impact_report.json`, `v167_audit_impact_report.json`, `year_2026_post_audit_diff.json`, `anime_bangumi_dedup_report.json`, `rating_decay_oot_2022_2023.json`, `reading_format_calibration_report.json`, `lopo_ablation_report.json`, `era_calibration_stability_report.json`, `bootstrap_ci_report.json`, and `dataset_changelog.json`.
- **Reading Edition (`1,024` titles):** `986` multi-platform (`96.3%`), `897` Bangumi (`87.6%`), `618` MangaDex, `714` Shikimori/MAL, `752` RU titles, `332` anime adaptations, `721` MAL reactions. Confidence tiers: `759` `high`, `223` `medium`, `42` `low`. Blind ABSA covers `877/1,024` (`85.6%`) titles, including `865/877` active two-model pairs (`ρ(Q,G) = 0.8496`, `MAE = 0.4435`, `2,627` shared axes, `323` source-to-anime pairs `ρ(z) = 0.3312`). Text fields cover `877` `why_loved_en` and `860` `main_complaint_en`. Bangumi ZH covers `113/113` `Qwen + Gemini` deduplicated threads (`111` paired 2M, `ρ(Q,G) = 0.8768`, `MAE = 0.553`, validity vs `bgm_score` `ρ = 0.7298`).
- **Paired Bangumi `+271` Impact Audit (`reading_bangumi_impact_report.json`):** global rank `ρ = 0.9793`, `high: 620 → 759 (+22.4%)`, `low: 83 → 42 (−49.4%)`; `manhwa (n=74): BGM−ref = −1.289, ΔCQI = −0.0687, rank gain = −62.5`.
- **Within-Title Bangumi ZH Calibration (`n = 60`, stratified `12/category`, uniform `Qwen + Gemini`):** naive cross-set shift is **`−1.020`** (`MAL/AL 8.220 vs BGM 7.200`), whereas true within-title shift on the exact same 60 works is **`−0.555` (`95% CI [−0.780, −0.331]`)**. **Kruskal–Wallis across 5 formats:** **`H = 2.1171, p = 0.7142`** (`GLOBAL_SHIFT_CONSISTENT`).
- **End-of-Year 2026 Final Snapshot:** `retro_2026_final_snapshot.json` (`SHA-256: 34b76249bd6e…`, full report in `docs/YEAR_2026_SUMMARY.md`) locks the `year_2026` Top-10 and seasonal retrospective winners (`20` resources, `6.02 MB`).
- **v1.55.0 Additions:** `reading_vs_anime_inflation_report.json` (1990s to 2020s opposite trends: Reading Bangumi `−1.160` vs Anime `+0.321`), `studio_genre_specialization.json` (`77` studios, `721` EB pairs, `k=4.0`), and `most_divisive_report.json` (`1,897` notable `≥25k` titles ranked by `East−West` times ABSA MAE).
- **v1.56.0 Additions:** `length_format_report.json` (Standalone `n=3,175, Δ=+0.380` vs Sequel `n=660, Δ=−0.153`; TV mean episodes `1960s: 64.3 → 2020s: 14.3`; `21` resources, `6.02 MB`).

## Included Files (built via `python scripts/build_open_dataset_bundle.py`)
| File | Description |
| --- | --- |
| `catalog.parquet` / `catalog.csv` | Deduplicated Anime catalog (1960–2026, `3,838` rows) with observed MAL, AniList, Bangumi, AniDB, Filmarks scores, robust Z-scores, `cqi_rank`, 95% CIs, sequel funnel adjustment, and 2-model blind ABSA aspects. |
| `reading.parquet` / `reading.csv` | Flat Reading Edition table (`1,024 × 47`). |
| `reading_catalog.json` | Full Reading Edition JSON with observed AniList, Shikimori/MAL (single axis — never double-counted), Bangumi, and MangaDex scores plus anime adaptation links and `absa_review_source` tags. |
| `decade_inflation_report.json` | Cross-platform rating inflation summary across 7 decades (1960s–2020s). |
| `studio_adaptation_index.json` | Paired source→anime `Δ CQI` (`314` works, **`292` franchise-deduplicated `(studio, franchise)` pairs**) and per-axis Z-shifts (`plot`, `characters`, `pacing`, `visuals`) with EB shrinkage and 95% bootstrap CIs. |
| `rating_decay_report.json` | Deconfounded chronological **`2006–2019`** **`2–4Y` Rating Decay** Ridge model (`N = 826, OOT = 230: RMSE = 0.8842 vs zero = 0.9895 / const = 1.0176, ρ = 0.3905, centered ρ = 0.4063, metadata-only ρ = 0.0366`). Post-2020 `sort=suggested` vs `sort=newest` confounding is isolated explicitly. |
| `retro_2026_report.json` | Aggregate 2026 Year in Review report (overall, newcomers, seasonal snapshots). |
| `oot_ablation_report.json` | Zero-leakage holdout validation & paired bootstrap CIs. |
| `absa_disagreement_report.json` | Blind Qwen vs Gemini 5D ABSA inter-rater agreement audit. |
| `reading_bangumi_absa_audit.json` | Blind 2-model ABSA audit of `113` Reading entries backed by real Bangumi ZH comments. |
| `reading_bangumi_within_title_audit.json` | Stratified `60`-title within-title shift calibration (Bangumi ZH vs MAL/AniList ABSA, 95% bootstrap CI & 5-fold CV). |
| `reading_bangumi_impact_report.json` | Paired before-vs-after impact of merging `+271` real Bangumi scores into Reading Edition. |
| `reading_vs_anime_inflation_report.json` | Cross-era score trend contrast between Reading Edition (`1980s–2020s`) and Anime (`1960s–2020s`). |
| `studio_genre_specialization.json` | Empirical Bayes Studio × Genre specialization matrix (`77` studios, `721` pairs, `k=4.0`). |
| `most_divisive_report.json` | Most divisive and culturally polarizing notable anime (`1960–2026`, `n=1,897 ≥25k` members). |
| `length_format_report.json` | Episode length, format, and sequel bias audit across `3,838` anime (`1960–2026`). |
| `conformal_calibration_report.json` | 5-fold OOF split-conformal prediction interval calibration. |
| `adaptation_2027_predictions_t0.json` | SHA-256 frozen pre-airing Winter/Spring 2027 source→anime adaptation forecast (`12` pairs). |
| `datapackage.json` / `SHA256SUMS.txt` | Frictionless Data descriptor and SHA-256 integrity checksums. |

## Methodology & Limitations
- **Zero anchoring:** Blind LLM-ABSA prompts omit external MAL/AniList/Bangumi scores (`ref_mal_omitted=true` / `ref_score_omitted=true`).
- **Shikimori & MAL in Reading Edition:** Shikimori mirrors MyAnimeList manga/novel votes, so Reading Edition intentionally includes **Shikimori only** (never both MAL + Shikimori) to prevent double-counting.
- **Bangumi ZH raw preservation:** Blind Bangumi ZH aspect scores remain raw and tagged (`absa_review_source="bangumi_comments"`) in `reading_absa_cache.json` and `reading_catalog.json`; the validated `−0.584` within-title shift is published separately in `reading_bangumi_within_title_audit.json`.
- **Missing platforms stay missing:** Titles absent from Filmarks, AniDB, or Bangumi are never imputed with synthetic scores; Empirical Bayes uncertainty intervals widen accordingly.

## Publishing to Hugging Face / Zenodo
1. Run `python scripts/build_open_dataset_bundle.py`.
2. Upload the contents of `dist_dataset/` to a Zenodo deposit (minting a DOI) or a Hugging Face dataset repository.
3. Add the resulting DOI badge to `README.md` and `CITATION.cff`.

## License & Citation
Code is MIT-licensed; derived tabular dataset files are published under CC-BY-4.0 (respecting upstream platforms' attribution). See `CITATION.cff` and `.zenodo.json`.
