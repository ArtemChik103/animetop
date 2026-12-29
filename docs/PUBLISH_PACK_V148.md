# AnimeTop Honest CQI v1.48.0 — Release Highlights

## What Changed in `v1.48.0`
- **Bangumi Reading Edition ABSA (`764 → 834 / 1,024`, `miss_absa: 260 → 190`):**
  - Audited and deduplicated **`31` shared `bgm_id` collisions** (`40` mismatched spin-offs/other-medium links removed via `api.bgm.tv/v0/subjects/{id}` in `scripts/audit_dedup_reading_bangumi.py`, guarded in `tests/test_cache_schemas.py`).
  - Fetched **`70/70` (`100%`)** real rated Chinese Bangumi reader-comment threads (`0` HTTP 403/429) into compressed `data/reading_bangumi_reviews.json.gz`.
  - Scored all **`70/70`** with blind two-model ABSA (`Qwen + Gemini`, zero rating anchoring): **`ρ(Q,G) = 0.8811`**, `MAE = 0.543`, external validity vs real Bangumi score **`ρ = 0.8147`**, honest raw domain shift **`−0.881`** (`MAL/AL 8.215 vs BGM 7.334`) recorded in `public/data/reading_bangumi_absa_audit.json`.
  - Overall Reading Edition improved to **`793` active 2M pairs** (`ρ = 0.8537`, `2,448` axis pairs), **`321` paired source↔anime works**, **`823` `main_complaint_en`**, **`834` `why_loved_en`**, with a transparent `Bangumi comments (ZH)` badge on `/reading/[id]/`.
- **2027 Pre-Flight & Reproducibility:** Added `scripts/evaluate_adaptation_2027_predictions.py` (hooked into `refresh-data.yml`, `pending_airing 0/12 hash_ok=True`), confirmed Anime single-model ABSA cache ceiling (`+0/14` Gemini, `+0/15` Qwen at HTTP 200), and re-executed `notebooks/reproduce_honest_cqi.ipynb` for `v1.48`.
- **Zenodo / Hugging Face Dataset Bundle & Hygiene:** Added `.zenodo.json`, bumped `CITATION.cff`, added HF YAML dataset card + `reading.parquet`/`reading.csv` to `build_open_dataset_bundle.py` (`dist_dataset/`: `13` resources, `5.63 MB`), refreshed `docs/store/05_tierlist_maker.png` (auto-filled Top-16) and `06_5d_similarity_graph.png`, and extracted `src/animetop/core/enricher_scoring.py` from `enricher.py` (kept `asyncio_default_fixture_loop_scope` omitted per `v1.34` CI contract).

## Links
- Live Dashboard: https://artemchik103.github.io/animetop/en/
- Reading Bangumi ABSA Audit: https://artemchik103.github.io/animetop/api/v1/reading-bangumi-absa-audit.json
- Adaptation 2027 Eval: https://artemchik103.github.io/animetop/api/v1/adaptation-2027-eval.json
- Notebook: https://github.com/ArtemChik103/animetop/blob/master/notebooks/reproduce_honest_cqi.ipynb
