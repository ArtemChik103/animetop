"""Invariants for v1.59.0: Summer 2027 t0 freeze, LOPO ablation, era calibration stability,
consolidated bootstrap 95% CIs, dataset changelog, and scripts index integrity."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v159_summer_2027_t0_and_readiness() -> None:
    radar = json.loads((PUB / "summer_2027_radar.json").read_text(encoding="utf-8"))
    assert radar["season"] == "SUMMER" and radar["year"] == 2027
    assert len(radar["items"]) >= 10
    assert (ROOT / "data" / "summer_2027_predictions_t0.json").exists()
    assert (PUB / "summer_2027_predictions_t0.json").exists()
    ev = json.loads((PUB / "summer_2027_eval_report.json").read_text(encoding="utf-8"))
    assert len(ev["sha256"]) == 64


def test_v159_lopo_ablation_report() -> None:
    rep = json.loads((PUB / "lopo_ablation_report.json").read_text(encoding="utf-8"))
    assert rep["schema"] == "lopo_ablation_v1"
    assert rep["anime_5of5_subset_n"] >= 700
    assert len(rep["anime_lopo_5of5_subset"]) == 5
    assert len(rep["reading_lopo_3plus_subset"]) == 4
    for row in rep["anime_lopo_5of5_subset"]:
        assert 0.90 <= row["spearman_rho"] <= 1.0
        assert 0.80 <= row["kendall_tau"] <= 1.0


def test_v159_era_stability_and_bootstrap_ci_reports() -> None:
    era = json.loads((PUB / "era_calibration_stability_report.json").read_text(encoding="utf-8"))
    assert era["schema"] == "era_calibration_stability_v1"
    assert len(era["eras"]) == 4
    by_e = {r["era"]: r for r in era["eras"]}
    assert by_e["2001_2009"]["n_titles"] >= 700
    assert by_e["2020_2026"]["spearman_east_west"] > 0.5

    boot = json.loads((PUB / "bootstrap_ci_report.json").read_text(encoding="utf-8"))
    assert boot["schema"] == "bootstrap_ci_summary_v1"
    for key in (
        "standalone_vs_sequel_delta_cqi_minus_mal",
        "tv_vs_ona_delta_cqi_minus_mal",
        "reading_to_anime_adaptation_delta",
        "reading_anilist_minus_bangumi",
    ):
        c = boot["claims"][key]
        assert len(c["ci95"]) == 2 and c["ci95"][0] is not None and c["ci95"][1] is not None


def test_v159_dataset_changelog_and_scripts_index() -> None:
    cl = json.loads((PUB / "dataset_changelog.json").read_text(encoding="utf-8"))
    assert cl["schema"] == "dataset_changelog_v1"
    assert (ROOT / "docs" / "DATASET_CHANGELOG.md").exists()
    idx_txt = (ROOT / "docs" / "SCRIPTS_INDEX.md").read_text(encoding="utf-8")
    assert "run_lopo_ablation.py" in idx_txt
    assert "freeze_summer_2027_t0.py" in idx_txt
    assert "build_dataset_changelog.py" in idx_txt
    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert re.match(r"^2\.(2[1-9]|[3-9]\d)\.\d+$", mf["version"])
