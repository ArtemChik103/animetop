"""Invariants for v1.38.0: userscript single source, EB-smoothed Mondrian, Spring 2027 audit, store prefixes, Winter 2027 week2 dry-run."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def test_userscript_matches_single_source() -> None:
    proc = subprocess.run(
        [sys.executable, str(BASE_DIR / "scripts" / "build_userscript.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout


def test_store_screenshot_prefixes_unique() -> None:
    store_dir = BASE_DIR / "docs" / "store"
    prefixes = [p.name[:3] for p in sorted(store_dir.glob("[0-9][0-9]_*.png"))]
    assert len(prefixes) == len(set(prefixes)), f"Duplicate screenshot prefixes in docs/store/: {prefixes}"


def test_conformal_eb_smoothed_low_tier() -> None:
    rep = json.loads((BASE_DIR / "public" / "data" / "conformal_calibration_report.json").read_text(encoding="utf-8"))
    mond = rep["mondrian_by_confidence"]
    assert mond["cov_90_oof_smoothed"] >= 0.89
    low = mond["tiers"]["low"]
    assert low["q90_halfwidth"] >= low["q90_halfwidth_raw"]
    assert low["q90_halfwidth"] >= 0.43, f"Small low tier must not under-cover: {low}"


def test_v138_reports_and_spring_audit_integrity() -> None:
    rx = json.loads((BASE_DIR / "public" / "data" / "reaction_cqi_ablation_report.json").read_text(encoding="utf-8"))
    assert rx["n_titles"] >= 1500
    assert len(rx["schemes"]) == 4

    s27 = json.loads((BASE_DIR / "public" / "data" / "spring_2027_audit.json").read_text(encoding="utf-8"))
    assert s27["hashes_match"] is True
    assert s27["unknown_studios_in_frozen_t0"] == s27["unknown_studios_resolved_non_destructively"]

    cc = json.loads((BASE_DIR / "public" / "data" / "reading_absa_cross_corpus_calibration.json").read_text(encoding="utf-8"))
    assert cc["n_paired_titles"] >= 200
    assert cc["validity_vs_cqi_delta"]["rho_within_corpus_z_delta"] > cc["validity_vs_cqi_delta"]["rho_raw_axis_delta"]


def test_winter_2027_week2_evaluation_dry_run(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("ev_w27", BASE_DIR / "scripts" / "evaluate_winter_2027_predictions.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    t0 = json.loads((BASE_DIR / "data" / "winter_2027_predictions_t0.json").read_text(encoding="utf-8"))
    v2 = json.loads((BASE_DIR / "data" / "winter_2027_predictions_v2_t0.json").read_text(encoding="utf-8"))
    fake_actual = [
        {"mal_id": x["mal_id"], "anilist_id": x["anilist_id"], "cqi_rank": float(x["v2_expectation"] or 7.5)}
        for x in v2["items"][:20]
    ]
    act_by_mal = {str(a["mal_id"]): a for a in fake_actual if a.get("mal_id")}
    act_by_al = {str(a["anilist_id"]): a for a in fake_actual if a.get("anilist_id")}
    m_t0, _ = mod._score_model(t0["items"], "expectation_index", act_by_mal, act_by_al)
    m_v2, _ = mod._score_model(v2["items"], "v2_expectation", act_by_mal, act_by_al)
    assert m_t0 is not None and m_t0["matched_titles"] >= 15
    assert m_v2 is not None and m_v2["matched_titles"] >= 18
    assert m_v2["rmse"] == 0.0
