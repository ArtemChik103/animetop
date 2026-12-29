"""Invariants for v1.42.0: edge_item_type, priority backfill wiring, slice audit, lazy disagreement JSON, and forest plot."""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def test_v142_edge_item_type_and_priority_ci() -> None:
    dhm = json.loads((BASE_DIR / "public" / "data" / "data_health_matrix.json").read_text(encoding="utf-8"))
    for row in dhm.get("boundary_truncated_collections") or []:
        assert row.get("edge_item_type"), f"Missing edge_item_type on {row.get('id')}"
    wf = (BASE_DIR / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "backfill_priority_gaps.py" in wf
    assert "run_arbitration_slice_audit.py" in wf
    bp = (BASE_DIR / "scripts" / "backfill_priority_gaps.py").read_text(encoding="utf-8")
    assert "abs(bgm_year - target_year) > 1" in bp
    assert "jikan_reviews_supplement.json.gz" in bp
    tc = json.loads((BASE_DIR / "data" / "anilist_tags_cache.json").read_text(encoding="utf-8"))
    assert all(isinstance(v, dict) for v in tc.values()), "anilist_tags_cache entries must be dicts"
    bgm = json.loads((BASE_DIR / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    assert "62419" not in bgm or bgm["62419"].get("bangumi_id") != 132372, "Tom & Jerry 132372 must not match 2025 Quiet Please!"


def test_v142_lazy_disagreement_json_slice_audit_and_forest_plot() -> None:
    dj = json.loads((BASE_DIR / "public" / "data" / "disagreement_explorer_data.json").read_text(encoding="utf-8"))
    assert len(dj) >= 4000
    assert {"id", "c", "en", "sub", "y", "mae", "cqi"}.issubset(dj[0].keys())
    sl = json.loads((BASE_DIR / "public" / "data" / "absa_arbitration_slice_audit.json").read_text(encoding="utf-8"))
    assert len(sl["slices"]) >= 6
    fp = BASE_DIR / "docs" / "release_v140" / "04_dispute_odds_ratios.png"
    assert fp.is_file() and fp.stat().st_size > 20_000
    e2e = (BASE_DIR / "tests" / "test_extension_e2e.py").read_text(encoding="utf-8")
    assert "3M Arb → Gemini" in e2e
