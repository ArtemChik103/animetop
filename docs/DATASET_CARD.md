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

# AnimeTop — Honest CQI Dataset Card (v1.83.0)

> Reproducible EDA notebook (loads `catalog.parquet` & `reading.parquet` from Hugging Face): [`notebooks/animetop_honest_cqi_eda.ipynb`](https://github.com/ArtemChik103/animetop/blob/master/notebooks/animetop_honest_cqi_eda.ipynb)

Open, reproducible cross-platform quality audit for **Anime (1960–2026: `3,838` unique titles, `83` collections, `5,222` ranked slots)**. **Reading Edition (`1,024` titles):** manga `340`, light novels `200`, manhwa `200`, manhua `200`, web novels `84`. Zero synthetic ratings or reviews. Every score, vote count, snippet, comment, and timestamp comes strictly from observed public sources.

**1-Click Archive Download (CC-BY-4.0, `.tar.gz` + `SHA256SUMS`):** [github.com/ArtemChik103/animetop/releases/latest](https://github.com/ArtemChik103/animetop/releases/latest) · **Zenodo DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25789759.svg)](https://doi.org/10.5281/zenodo.25789759) · **Hugging Face:** [pechkurofff/animetop-honest-cqi](https://huggingface.co/datasets/pechkurofff/animetop-honest-cqi)

## Coverage Highlights (`v1.83.0`)
- **Anime (`3,838` titles):** **`0` unknown studios**, **`2,167` `high` / `1,500` `medium` / `171` `low`**, **`1,248` `5/5` platforms**, **`obs=2: 346`** (`obs=3: 965`, `obs=4: 1,279`). Blind 2-model ABSA covers **`3,673` catalog titles** (`0M: 165`, `1M: 0`, **`3,825` ensemble keys**, `MAE = 0.724`, `no_wl: 144`). Filmarks holds **`2,488` valid scores** (`0` `/vod`, `0` zero-vote, year-mismatch guard enabled, minified). AniDB holds **`1,740` valid scores** (`0` duplicates, cool-down after HTTP `500: banned`). Bangumi holds **`3,604` unique `bangumi_id` entries** (`0` duplicates, year-mismatch guard enabled, `3,354` active). Pool coverage has `modern_under_3x_count = 0` (`2001–2005` capped at AniList `pop >= 500`), across `84` CC-BY-4.0 resources (`6.17 MB`).
- **v1.83.0 Provenance Audit & Live Probes:** `rev_adj_provenance_audit.json` (`<2000: 82.4% supp_only` vs `2022–2026: 73.0% none`; `newest_only Δρ = -0.0244` vs `supp_only Δρ = -0.0006`; `97` triple-cached anime `Jikan − live suggested = +0.225★`). `rev_source_map.json` (`2,988` keys). Added `25` live `2022–26` `sort=newest` caches (`1,096`) and `24` live Reading `sort=suggested` pairs (`16+y: +0.817★*`). Live `Reading no_absa` returned `0/134` AniList and `0/15` MAL manga reviews.
- **v1.82.0 Review-Sort Mechanics & Ceiling:** `review_sort_mechanics_v182.json` (`115` live HTML pairs, zero Jikan mixing; `newest−suggested` stays `+0.245★` to `+0.699★`, `≤4★` share rises `12.5–13.5% → 21.2–25.8%`). `reading_absa_ceiling_v182.json` (`877/1,024`, `0/147` `no_absa` have `>=2` Bangumi comments). `v182_audit_impact_report.json` (`suggested_cache_keys = 149`, `Extension v2.30.0`).
- **v1.81.0 Powered Audit & Ceiling:** `v181_audit_impact_report.json` (`868` disjoint pairs; `newest−suggested`: `0–2y +0.699★`, `3–5y +0.600★`, `16+y −0.383★`). `bangumi_ceiling_v181.json` (`+12` anime / `+4` Reading; `49` true unmatched anime, `906/1,024` Reading Bangumi).
- **v1.80.0 Powered Check & Closure:** `v180_audit_impact_report.json` (`+9` anime / `+5` Reading verified Bangumi matches; `Reading 902/1,024`). `rev_adj_newest_vs_suggested.json` (`n=963`, `3–5y: n=37, newest−MAL: −0.799★`).
- **v1.79.0 Missingness & Cause Audits:** `bangumi_missingness_taxonomy.json` (`496` missing at `v1.79`, `103` structural/merged/filtered, `69` true unmatched), `reading_platform_composition.json` (`n=1,024`, `adj R²: 0.3165 → 0.3178`), and `rev_adj_newest_vs_suggested.json`.
- **v1.78.0 RFC & Composition Audits:** `platform_composition_audit.json` (`Bangumi +0.3835*`, `adj R²: 0.4067 → 0.5027`, `era_2020s` unattenuated `−0.3826 → −0.3840`), `studio_olm_lofo_audit.json` (`OLM` ex-*Pokémon* `+0.211*`), and `v2_shadow_catalog_diff.json` (`half_under_6`: `ρ=0.99956`, `churn=1`, `v1.x` frozen).
- **v1.77.0 Audits & Natural Experiment:** `rev_adj_v2_shadow_age_gate.json` (`half_under_6`: `+0.0125` in `3–5y`, `-0.0002` overall, churn `1`, `v1.x` frozen), `studio_length_controlled.json` (`n=3,838`, `4/16` studios significant, `adj R²=0.4692`), `adaptation_gap_controlled.json` (`n=330`, `raw=-0.2103`, `obs_eq=-0.3644`), `obs_gain_natural_experiment.json` (`v1.64.0` to current, `467` gains, `2→3+: +0.418`, `Top-100 overlap: 97%`), and `winter_2026_1yr_decay.json` (`n=148`).
- **v1.76.0 Controlled Audits:** `franchise_sequel_controlled.json` (`n=563`, `216` IPs, `ΔCQI = -0.1988 [-0.2488, -0.1396]*` vs `ΔMAL = +0.0799`), `remake_comparison_audit.json` (`16` pairs, `ΔCQI = -0.0359`, `ΔMAL = +0.0906`), `rev_adj_age_curve.json` (`3–5y: Δρ = -0.0176*`, crossover `6–10y`), and `reading_web_novel_ceiling.json` (`84` web novels, `0` cached `no_absa` reviews).
- **v1.75.0 Controlled Audits & Ceilings:** `v175_audit_impact_report.json` (`+73` Wikidata Bangumi IDs, `+27` newly active, `42` updated, `mean ΔCQI = +0.2235`), `east_west_absa_controlled.json` (`n=1,342`, `adj R²: 0.131 → 0.574`, `characters p_perm=0.0849`), `reading_status_controlled.json` (`n=1,002`, `RELEASING−FINISHED: −0.2245* → −0.0589*`), `mnar_sensitivity_bounds.json` (`±0.50 SD` Top-100 overlap `92–96%`), `rev_adj_oot_validation.json`, `rev_adj_2020s_ablation.json` (`OFF 2020s` `+0.0087*` in 2020s / `−0.0012*` overall), `adaptation_2027_predictions_v3_shadow.json` (`t0` untouched), `platform_pilot_report.json` (`AOD 2026-27`: `0/399` Bangumi links), and `absa_ceiling_report.json` (`165` `0M`, `84` `web_novel`).
- **v1.61–v1.74 Additions:** `v174_audit_impact_report.json` (`5/5: 1,247`, `high: 2,153` to `2,158`, `low: 175` to `173`, `obs=2: 394` to `363`, `Bangumi +47` active, `updated: 561`). `reading_status_and_decade_shift.json` (`n=1,024`, `ew=897`, `2020s−1990s = −0.7454 [−0.9514, −0.5338]*`; `RELEASING−FINISHED CQI = −0.2243*`, `manga_only = +0.0330` non-significant). `v173_audit_impact_report.json` (`total: 3,838` to `3,839`, `ensemble: 3,825`, `Bangumi +43` cached / `+42` active, `Filmarks +4`). `east_west_absa_drivers.json` (`n=1,338`, `characters: −0.3486` to `−0.0392`, `diff = +0.3094 [+0.0103, +0.5980]*`; `animation: −0.0074` to `−0.1734`; `plot: +0.0006` to `+0.1454`). `east_west_decade_shift.json` (`n=3,476`, `2020s−1990s all = −0.9212 [−0.9725, −0.8716]`, `standalone = −0.8279`, `obs=5 = −0.5757`). Earlier reports include `v172`, `v171`, `genre_adaptation_matrix`, `studio_source_selection_bias`, `rev_sensitivity_and_classic_gaps`, `missing_platform_bias_report`, `v170`, `v169`, `v168`, `v167`, `year_2026_post_audit_diff`, `anime_bangumi_dedup_report`, `rating_decay_oot_2022_2023`, `reading_format_calibration_report`, `lopo_ablation_report`, `era_calibration_stability_report`, `bootstrap_ci_report`, and `dataset_changelog`.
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
- **Bangumi ZH raw preservation:** Blind Bangumi ZH aspect scores remain raw and tagged (`absa_review_source="bangumi_comments"`) in `reading_absa_cache.json` and `reading_catalog.json`; the validated `−0.555` within-title shift is published separately in `reading_bangumi_within_title_audit.json`.
- **Missing platforms stay missing:** Titles absent from Filmarks, AniDB, or Bangumi are never imputed with synthetic scores; Empirical Bayes uncertainty intervals widen accordingly.

## Publishing to Hugging Face / Zenodo
1. Run `python scripts/build_open_dataset_bundle.py`.
2. Upload the contents of `dist_dataset/` to a Zenodo deposit (minting a DOI) or a Hugging Face dataset repository.
3. Add the resulting DOI badge to `README.md` and `CITATION.cff`.

## License & Citation
Code is MIT-licensed; derived tabular dataset files are published under CC-BY-4.0 (respecting upstream platforms' attribution). See `CITATION.cff` and `.zenodo.json`.
