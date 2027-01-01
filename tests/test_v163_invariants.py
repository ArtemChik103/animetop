"""Invariants for v1.63.0: mega-hit Bangumi JP/CN + Filmarks movie recoveries, impact audit, workflow sync, DATASET_CARD 50/50."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v163_impact_report_and_bangumi_mega_hits() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    for mid, expected_bid in (
        ("51009", 369304),  # JUJUTSU KAISEN S2
        ("2251", 965),      # Baccano!
        ("58567", 487630),  # Solo Leveling S2
        ("38408", 262162),  # My Hero Academia S4
        ("49918", 236657),  # My Hero Academia S6
        ("33486", 185761),  # My Hero Academia S2 (deduped from S1)
        ("263", 10419),     # Hajime no Ippo
    ):
        assert isinstance(bgm.get(mid), dict) and bgm[mid]["bangumi_id"] == expected_bid

    imp = json.loads((ROOT / "public" / "data" / "bangumi_jp_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v163_east_backfill_impact_v1"
    assert imp["newly_gained_bangumi_titles"] >= 15
    assert imp["newly_gained_platforms_titles"] >= 35


def test_v163_workflow_sync_and_compact_filmarks_writer() -> None:
    rw = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    for tok in (
        "backfill_bangumi_jp_native.py",
        "fetch_fall_2027_radar.py",
        "build_rating_decay_oot_2022_2023.py",
        "build_reading_format_calibration.py",
    ):
        assert tok in rw, f"Missing in refresh-data.yml: {tok}"

    e2e = (ROOT / ".github" / "workflows" / "e2e.yml").read_text(encoding="utf-8")
    assert "check_api_v1_schema.py" in e2e

    fm_src = (ROOT / "scripts" / "fetch_filmarks_cache.py").read_text(encoding="utf-8")
    assert 'separators=(",", ":")' in fm_src

    dc = (ROOT / "docs" / "DATASET_CARD.md").read_text(encoding="utf-8")
    assert re.search(r"1\.(6[2-9]|[7-9]\d)\.", dc)
