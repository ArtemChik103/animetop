# Zenodo & Hugging Face Publishing Checklist (`v1.50.0`)

All release metadata files are already prepared locally (`dist_dataset/`, `.zenodo.json`, `CITATION.cff`, `docs/DATASET_CARD.md`). Follow these steps to mint a permanent DOI and publish the open dataset:

## 1. Build & Verify Bundle
```bash
python scripts/build_open_dataset_bundle.py
python -c "import hashlib, pathlib; d=pathlib.Path('dist_dataset'); [print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12]) for p in sorted(d.iterdir()) if p.is_file()]"
```
Confirm `dist_dataset/` contains:
- `catalog.parquet`, `catalog.csv`, `reading.parquet`, `reading.csv`, `reading_catalog.json`
- All statistical audit JSONs (`oot_ablation_report.json`, `decade_inflation_report.json`, `studio_adaptation_index.json`, `rating_decay_report.json`, `retro_2026_report.json`, `absa_disagreement_report.json`, `conformal_calibration_report.json`, `adaptation_2027_predictions_t0.json`, `reading_bangumi_absa_audit.json`, `reading_bangumi_within_title_audit.json`)
- `README.md` (with Hugging Face YAML dataset card header), `CITATION.cff`, `.zenodo.json`, `datapackage.json`, `SHA256SUMS.txt`

## 2. Zenodo Deposit (Mint DOI)
1. Go to https://zenodo.org/uploads/new (sign in via GitHub).
2. Upload all files inside `dist_dataset/` (or attach the GitHub release tarball `v1.50.0` via Zenodo–GitHub integration).
3. Copy metadata from `.zenodo.json` (`license: cc-by-4.0`, `upload_type: dataset`).
4. Click **Publish** and copy the minted concept/version DOI (e.g. `10.5281/zenodo.XXXXXXX`).

## 3. Hugging Face Datasets
1. Create a public Dataset repo (e.g. `ArtemChik103/animetop-honest-cqi`).
2. Upload `dist_dataset/` contents (`huggingface-cli upload ArtemChik103/animetop-honest-cqi dist_dataset/ . --repo-type dataset`).
3. Verify the Dataset Viewer renders both configs (`anime_catalog` from `catalog.parquet`, `reading_catalog` from `reading.parquet`).

## 4. Wire DOI Back Into Repo
- Add `doi: "10.5281/zenodo.XXXXXXX"` to `CITATION.cff`.
- Add the Zenodo DOI badge and HF Dataset badge to `README.md` and `README.en.md`.
- Note: Do NOT fabricate placeholder DOIs before actually publishing.
