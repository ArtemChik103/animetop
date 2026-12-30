# Zenodo & Hugging Face Checklist (`v1.55.0`)

All files are ready locally in `dist_dataset/` (20 resources, 6.02 MB), plus `.zenodo.json`, `CITATION.cff`, and `docs/DATASET_CARD.md`.

## 1. Rebuild and Check Bundle
```powershell
python scripts/build_open_dataset_bundle.py
python -c "import hashlib, pathlib; d=pathlib.Path('dist_dataset'); [print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12]) for p in sorted(d.iterdir()) if p.is_file()]"
```
Check that `dist_dataset/` includes:
- `catalog.parquet`, `catalog.csv`, `reading.parquet`, `reading.csv`, `reading_catalog.json`
- All audit JSON reports (`oot_ablation_report.json`, `decade_inflation_report.json`, `reading_vs_anime_inflation_report.json`, `studio_adaptation_index.json`, `studio_genre_specialization.json`, `most_divisive_report.json`, `rating_decay_report.json`, `retro_2026_report.json`, `retro_2026_final_snapshot.json`, `absa_disagreement_report.json`, `conformal_calibration_report.json`, `adaptation_2027_predictions_t0.json`, `reading_bangumi_absa_audit.json`, `reading_bangumi_within_title_audit.json`, `reading_bangumi_impact_report.json`)
- `README.md` (with Hugging Face YAML header), `CITATION.cff`, `.zenodo.json`, `datapackage.json`, `SHA256SUMS.txt`

## 2. Zenodo Deposit (Mint DOI)
1. Open https://zenodo.org/uploads/new and sign in with GitHub.
2. Upload all files from `dist_dataset/` (or attach `animetop-dataset-v1.55.0.tar.gz` from GitHub Releases).
3. Copy metadata from `.zenodo.json` (`license: cc-by-4.0`, `upload_type: dataset`).
4. Click **Publish** and copy the issued DOI (for example, `10.5281/zenodo.XXXXXXX`).

## 3. Hugging Face Datasets
1. Create a public dataset repository named `ArtemChik103/animetop-honest-cqi`.
2. Upload `dist_dataset/` contents:
   ```powershell
   huggingface-cli upload ArtemChik103/animetop-honest-cqi dist_dataset/ . --repo-type dataset
   ```
3. Check that Dataset Viewer displays both configs (`anime_catalog` from `catalog.parquet` and `reading_catalog` from `reading.parquet`).

## 4. Save DOI in Repo
- Add `doi: "10.5281/zenodo.XXXXXXX"` to `CITATION.cff`.
- Add the Zenodo DOI and Hugging Face badges to `README.md` and `README.en.md`.
- Do not add placeholder DOIs before publishing.
