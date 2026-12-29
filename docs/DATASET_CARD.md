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
---

# AnimeTop — Honest CQI Dataset Card

Open, reproducible cross-platform quality audit for **Anime (1960–2026)** and **Reading Edition** (manga, light novels, manhwa, manhua, web novels). **Zero synthetic ratings or reviews** — every platform score, vote count, review snippet, and timestamp comes strictly from observed public sources.

## Included Files (built via `python scripts/build_open_dataset_bundle.py`)
| File | Description |
| --- | --- |
| `catalog.parquet` / `catalog.csv` | Deduplicated Anime catalog (1960–2026) with observed MAL, AniList, Bangumi, AniDB, Filmarks scores, robust Z-scores, `cqi_rank`, 95% CIs, sequel funnel adjustment, and 2-model blind ABSA aspects. |
| `reading_catalog.json` | Reading Edition (manga, light novels, manhwa, manhua, web novels) with observed AniList, Shikimori (MAL mirror — explicitly not double-counted), Bangumi, and MangaDex scores plus anime adaptation links. |
| `decade_inflation_report.json` | Cross-platform rating inflation summary across 7 decades (1960s–2020s). |
| `studio_adaptation_index.json` | Paired source→anime `Δ CQI` and within-corpus Z-scored axis shifts grouped by studio and director with Empirical Bayes shrinkage and 95% bootstrap CIs. |
| `rating_decay_report.json` | Out-of-time (OOT) validated 2-year rating aging / recency hype decay Ridge model trained on real review timelines. |
| `retro_2026_report.json` | Aggregate 2026 Year in Review report (overall, newcomers, seasonal snapshots). |
| `oot_ablation_report.json` | Zero-leakage holdout validation & paired bootstrap CIs. |
| `absa_disagreement_report.json` | Blind Qwen vs Gemini 5D ABSA inter-rater agreement audit. |
| `adaptation_2027_predictions_t0.json` | SHA-256 frozen pre-airing Winter/Spring 2027 source→anime adaptation forecast. |
| `datapackage.json` / `SHA256SUMS.txt` | Frictionless Data descriptor and SHA-256 integrity checksums. |

## Methodology & Limitations
- **Zero anchoring:** Blind LLM-ABSA prompts omit external MAL/AniList scores (`ref_mal_omitted=true`).
- **Shikimori & MAL in Reading Edition:** Shikimori mirrors MyAnimeList manga/novel votes, so Reading Edition intentionally includes **Shikimori only** (never both MAL + Shikimori) to prevent double-counting.
- **Missing platforms stay missing:** Titles absent from Filmarks, AniDB, or Bangumi are never imputed with synthetic scores; Empirical Bayes uncertainty intervals widen accordingly.

## Publishing to Hugging Face / Zenodo
1. Run `python scripts/build_open_dataset_bundle.py`.
2. Upload the contents of `dist_dataset/` to a Zenodo deposit (minting a DOI) or a Hugging Face dataset repository.
3. Add the resulting DOI badge to `README.md` and `CITATION.cff`.

## License & Citation
Code is MIT-licensed; derived tabular dataset files are published under CC-BY-4.0 (respecting upstream platforms' attribution). See `CITATION.cff`.
