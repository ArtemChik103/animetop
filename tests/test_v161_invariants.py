"""Invariants for v1.61.0: parallel all-time build split, 2022-2023 decay OOT, Reading format calibration, charts 19-20, 30 dataset resources, API v1 full report mirrors, Ext v2.22.0."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v161_new_reports_and_charts() -> None:
    oot = json.loads((ROOT / "public" / "data" / "rating_decay_oot_2022_2023.json").read_text(encoding="utf-8"))
    assert oot["schema"] == "rating_decay_oot_2022_2023_v1"
    assert oot["cohorts"]["new_2022_2023"]["n"] >= 30
    assert oot["cohorts"]["clean_2016_2019"]["n"] >= 150

    rfc = json.loads((ROOT / "public" / "data" / "reading_format_calibration_report.json").read_text(encoding="utf-8"))
    assert rfc["schema"] == "reading_format_calibration_v1"
    assert rfc["total_titles"] >= 1000
    assert len(rfc["formats"]) == 5

    for chart in ("19_rating_decay_2022_2023_oot.png", "20_reading_format_calibration.png"):
        p = ROOT / "docs" / "release_v140" / chart
        assert p.exists() and p.stat().st_size > 20_000


def test_v161_parallel_split_api_bundle_and_extension() -> None:
    bc = (ROOT / "scripts" / "build_all_collections.py").read_text(encoding="utf-8")
    assert "heavy_ids" in bc and "all-time" in bc

    dhm = json.loads((ROOT / "public" / "data" / "data_health_matrix.json").read_text(encoding="utf-8"))
    assert dhm["modern_under_3x_count"] == 0

    astro_cfg = (ROOT / "astro.config.mjs").read_text(encoding="utf-8") + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    for ep in (
        "rating-decay-oot-2022-2023.json",
        "reading-format-calibration.json",
        "fall-2027-radar.json",
        "absa-disagreement.json",
        "shrinkage-audit.json",
    ):
        assert ep in astro_cfg, f"Missing API v1 mirror: {ep}"

    dp_path = ROOT / "dist_dataset" / "datapackage.json"
    if dp_path.exists():
        dp = json.loads(dp_path.read_text(encoding="utf-8"))
        assert re.match(r"^1\.(6[1-9]|[7-9]\d)\.\d+$", dp["version"])
        assert len(dp["resources"]) >= 30

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert re.match(r"^2\.(2[2-9]|[3-9]\d)\.\d+$", mf["version"])
    content_js = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    assert "PRE-2001" in content_js
    assert not re.search(r"\.(innerHTML|outerHTML|insertAdjacentHTML)\b", content_js)
