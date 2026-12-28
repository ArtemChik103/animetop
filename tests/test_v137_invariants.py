"""Offline pytest guards for v1.37.0: Boundary Truncation Check and anime_to_reading continuation metadata."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_data_health_matrix_has_boundary_truncation_fields() -> None:
    dhm = json.loads((PUB / "data_health_matrix.json").read_text(encoding="utf-8"))
    annual = [r for r in dhm["rows"] if r["id"].endswith("-year") and int(r["id"][:4]) >= 2015]
    assert len(annual) >= 12
    for row in annual:
        assert "boundary_truncated" in row
        assert "max_pop_rank_in_top" in row
        assert "tail_headroom" in row
        assert isinstance(row["boundary_truncated"], bool)


def test_anime_to_reading_includes_continuation_metadata() -> None:
    a2r = json.loads((PUB / "anime_to_reading.json").read_text(encoding="utf-8"))
    assert len(a2r) >= 250
    sample_has_status = sum(1 for v in a2r.values() if isinstance(v, dict) and "st" in v and "ch" in v and "vol" in v)
    assert sample_has_status == len(a2r)
