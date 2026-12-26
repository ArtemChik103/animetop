"""End-to-end fixture rehearsal test for Winter 2027 week2/week6/final checkpoint evaluation.
Uses isolated tmp_path files so frozen data/winter_2027_predictions_t0.json and v2_t0.json are never mutated."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import evaluate_winter_2027_predictions as ev  # noqa: E402


def test_winter_2027_week2_rehearsal_head_to_head(tmp_path: Path, monkeypatch) -> None:
    t0_src = BASE_DIR / "data" / "winter_2027_predictions_t0.json"
    v2_t0_src = BASE_DIR / "data" / "winter_2027_predictions_v2_t0.json"
    assert t0_src.exists() and v2_t0_src.exists()

    t0_data = json.loads(t0_src.read_text(encoding="utf-8"))
    v2_data = json.loads(v2_t0_src.read_text(encoding="utf-8"))
    assert len(t0_data.get("items") or []) >= 20
    assert len(v2_data.get("items") or []) >= 20

    # Build a synthetic week2 actual season fixture aligned close to v2 expectations
    v2_by_al = {int(x["anilist_id"]): x for x in v2_data["items"] if x.get("anilist_id")}
    actual_items = []
    for idx, row in enumerate(t0_data["items"]):
        if row.get("expectation_index") is None:
            continue
        aid = int(row["anilist_id"])
        v2_row = v2_by_al.get(aid) or {}
        base_sc = float(v2_row.get("v2_expectation") or row.get("expectation_index") or 7.4)
        actual_cqi = round(max(6.2, min(9.1, base_sc + ((idx % 5) - 2) * 0.11)), 3)
        actual_items.append({
            "id": int(row.get("mal_id") or aid),
            "mal_id": int(row.get("mal_id") or aid),
            "anilist_id": aid,
            "en": row.get("en") or f"Title {aid}",
            "cqi": actual_cqi,
            "cqi_rank": actual_cqi,
            "mal_score": round(actual_cqi + 0.08, 2),
        })
        if len(actual_items) >= 25:
            break

    actual_path = tmp_path / "season_2027_winter.json"
    report_path = tmp_path / "winter_2027_eval_report.json"
    pub_report_path = tmp_path / "pub_winter_2027_eval_report.json"
    actual_path.write_text(json.dumps(actual_items, ensure_ascii=False), encoding="utf-8")

    t0_sha_before = hashlib.sha256(t0_src.read_bytes()).hexdigest()
    v2_sha_before = hashlib.sha256(v2_t0_src.read_bytes()).hexdigest()

    monkeypatch.setattr(ev, "BASE_DIR", str(tmp_path))
    monkeypatch.setattr(ev, "ACTUAL_PATH", str(actual_path))
    monkeypatch.setattr(ev, "REPORT_PATH", str(report_path))
    monkeypatch.setattr(ev, "PUB_REPORT_PATH", str(pub_report_path))
    monkeypatch.setattr(sys, "argv", ["evaluate_winter_2027_predictions.py", "--checkpoint", "week2"])

    ev.main()
    assert report_path.exists() and pub_report_path.exists()
    res = json.loads(report_path.read_text(encoding="utf-8"))
    assert res["status"] == "evaluated"
    assert res["checkpoint"] == "week2"
    assert res["matched_titles"] == len(actual_items)
    h2h = res["head_to_head"]
    assert h2h is not None
    assert "spearman_rho" in h2h["t0"] and "kendall_tau" in h2h["t0"]
    assert "spearman_rho" in h2h["v2_t0"] and "kendall_tau" in h2h["v2_t0"]
    assert h2h["v2_t0"]["spearman_rho"] > 0.35
    assert h2h["v2_t0"]["rmse"] < h2h["t0"]["rmse"]
    assert h2h["leader"] == "v2_t0"
    assert h2h["v2_t0"]["top_k"] is not None
    assert len(h2h["v2_t0"]["calibration_bins"]) >= 3
    assert (tmp_path / "data" / "winter_2027_checkpoints" / "week2.json").exists()
    assert any(c["id"] == "week2" and c["status"] == "done" for c in res["checkpoints"])
    assert any(c["id"] == "week6" and c["status"] == "pending" for c in res["checkpoints"])

    # Frozen baselines must remain bit-for-bit untouched
    assert hashlib.sha256(t0_src.read_bytes()).hexdigest() == t0_sha_before
    assert hashlib.sha256(v2_t0_src.read_bytes()).hexdigest() == v2_sha_before
