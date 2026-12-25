"""Readiness & freeze integrity checks for Winter 2027 t=0 pre-season predictions."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_winter_2027_t0_freeze_integrity():
    t0_path = os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json")
    assert os.path.exists(t0_path), "winter_2027_predictions_t0.json must exist"
    t0 = json.load(open(t0_path, encoding="utf-8"))
    assert t0["season"] == "WINTER 2027"
    assert len(t0["sha256"]) == 64
    assert t0["total_titles"] >= 35
    assert t0["predicted_titles"] >= 30
    assert len(t0["items"]) == t0["total_titles"]

    radar_path = os.path.join(BASE_DIR, "public", "data", "winter_2027_radar.json")
    if os.path.exists(radar_path):
        radar = json.load(open(radar_path, encoding="utf-8"))
        canonical = json.dumps(radar.get("items") or [], sort_keys=True, ensure_ascii=False).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        # Only assert match when radar was fetched on the same baseline date
        if radar.get("fetched_at") == t0.get("frozen_at"):
            assert digest == t0["sha256"], "Winter 2027 t=0 SHA-256 mismatch against same-date radar"


def test_refresh_data_workflow_has_winter_2027_trigger():
    yml = open(os.path.join(BASE_DIR, ".github", "workflows", "refresh-data.yml"), encoding="utf-8").read()
    assert "20270115" in yml
    assert "fetch_season_candidates.py --season WINTER --year 2027" in yml
    assert "evaluate_winter_2027_predictions.py --checkpoint auto" in yml


def test_evaluate_winter_2027_script_runs_cleanly():
    res = subprocess.run(
        [sys.executable, os.path.join(BASE_DIR, "scripts", "evaluate_winter_2027_predictions.py"), "--checkpoint", "auto"],
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res.returncode == 0, f"evaluate_winter_2027_predictions failed: {res.stderr}"


def test_winter_2027_week2_mock_head_to_head_scoring():
    """Dry-run stress test of the paired t0 vs v2_t0 evaluator without touching frozen files."""
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    import evaluate_winter_2027_predictions as ev  # noqa: E402

    t0 = json.load(open(os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json"), encoding="utf-8"))
    v2 = json.load(open(os.path.join(BASE_DIR, "data", "winter_2027_predictions_v2_t0.json"), encoding="utf-8"))
    act_by_mal: dict = {}
    act_by_al: dict = {}
    for idx, it in enumerate(t0["items"]):
        row = {
            "mal_id": it.get("mal_id"),
            "anilist_id": it.get("anilist_id"),
            "en": it.get("en"),
            "cqi_rank": round(8.5 - idx * 0.03, 3),
        }
        if it.get("mal_id"):
            act_by_mal[str(it["mal_id"])] = row
        if it.get("anilist_id"):
            act_by_al[str(it["anilist_id"])] = row

    m1, p1 = ev._score_model(t0["items"], "expectation_index", act_by_mal, act_by_al)
    m2, p2 = ev._score_model(v2["items"], "v2_expectation", act_by_mal, act_by_al)
    assert m1 is not None and m2 is not None
    assert m1["matched_titles"] >= 30 and m2["matched_titles"] >= 30
    assert -1.0 <= ev._kendall_tau([r["pred"] for r in p1], [r["actual"] for r in p1]) <= 1.0
    assert ev._top_k_hit_rate(p1, 10) is not None
    assert len(ev._calibration_bins(p2, 4)) == 4


def test_winter_2027_live_collector_mock(monkeypatch, tmp_path):
    """Verify fetch_winter_2027_live computes preview metrics with mocked APIs and leaves frozen files untouched."""
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    import fetch_winter_2027_live as live  # noqa: E402

    t0 = json.load(open(os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json"), encoding="utf-8"))
    monkeypatch.setattr(
        live,
        "_fetch_anilist",
        lambda ids: {
            int(it["anilist_id"]): {"id": int(it["anilist_id"]), "status": "RELEASING", "averageScore": max(60, 86 - i), "popularity": 10000}
            for i, it in enumerate(t0["items"])
            if it.get("anilist_id")
        },
    )
    monkeypatch.setattr(
        live,
        "_fetch_shikimori",
        lambda ids: {
            int(it["mal_id"]): {"id": int(it["mal_id"]), "status": "ongoing", "score": round(max(6.0, 8.5 - i * 0.05), 2)}
            for i, it in enumerate(t0["items"])
            if it.get("mal_id")
        },
    )
    out_fp = tmp_path / "mock_snap.json"
    monkeypatch.setattr(sys, "argv", ["fetch_winter_2027_live.py", "--out", str(out_fp)])
    live.main()
    snap = json.load(open(out_fp, encoding="utf-8"))
    assert snap["tracked_titles"] == t0["total_titles"]
    assert snap["rated_titles"] >= 30
    assert snap["preview_metrics"] is not None
    assert -1.0 <= snap["preview_metrics"]["v2_spearman"] <= 1.0
