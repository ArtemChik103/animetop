"""Smoke tests verifying Winter 2027 T+7 (week2, rated > 0) checkpoint evaluation & chart scripts never crash or touch frozen baselines."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_winter_2027_t7_rated_smoke(monkeypatch, capsys) -> None:
    t0_path = ROOT / "data" / "winter_2027_predictions_t0.json"
    v2_path = ROOT / "data" / "winter_2027_predictions_v2_t0.json"
    sha_t0_before = _sha256(t0_path)
    sha_v2_before = _sha256(v2_path)

    t0 = json.loads(t0_path.read_text(encoding="utf-8"))
    preds = t0.get("items") or []
    assert len(preds) >= 40

    # Verify evaluate_winter_2027_predictions._score_model handles T+7 (rated > 0) cleanly in-memory
    sys.path.insert(0, str(ROOT / "scripts"))
    import evaluate_winter_2027_predictions as ev

    act_mal = {}
    act_al = {}
    for i, row in enumerate(preds[:12]):
        base = float(row.get("expectation_index") or 7.2)
        ent = {"mal_id": row.get("mal_id"), "anilist_id": row.get("anilist_id"), "en": row.get("en"), "cqi_rank": round(base + (0.14 if i % 2 == 0 else -0.09), 3)}
        if row.get("mal_id"):
            act_mal[str(row["mal_id"])] = ent
        if row.get("anilist_id"):
            act_al[str(row["anilist_id"])] = ent
    metrics, _ = ev._score_model(preds, "expectation_index", act_mal, act_al)
    assert int(metrics.get("matched_titles") or 0) == 12

    if importlib.util.find_spec("matplotlib") is not None:
        import build_winter_2027_checkpoint_chart as cp_chart

        monkeypatch.setattr(sys, "argv", ["build_winter_2027_checkpoint_chart.py", "--dry-run"])
        cp_chart.main()
        out = capsys.readouterr().out
        assert "dry-run PASSED" in out and "v2_t0 RMSE=" in out

    # Frozen baselines must remain byte-for-byte identical
    assert _sha256(t0_path) == sha_t0_before
    assert _sha256(v2_path) == sha_v2_before
