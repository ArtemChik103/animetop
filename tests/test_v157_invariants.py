"""Invariants for v1.57.0: within-franchise sequel decay, ABSA 5D impact decomposition,
charts 15-16, Extension v2.19.0 zero innerHTML, OG 840x441, dist budget & HF sync scripts, cron digest."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v157_franchise_sequel_decay_report() -> None:
    rep = json.loads((PUB / "franchise_sequel_decay_report.json").read_text(encoding="utf-8"))
    assert rep["schema"] == "franchise_sequel_decay_v1"
    assert rep["franchises_count"] >= 200
    assert rep["paired_sequels_count"] >= 500
    ov = rep["overall_paired"]
    assert ov["mean_d_mal"] > 0.0
    assert ov["mean_d_cqi"] < -0.10
    assert ov["mean_d_cqi_ex_discount"] < -0.05
    assert ov["mean_funnel_discount"] > 0.0
    assert len(rep["by_step"]) == 3


def test_v157_absa_impact_report() -> None:
    rep = json.loads((PUB / "absa_impact_report.json").read_text(encoding="utf-8"))
    assert rep["schema"] == "absa_impact_decomposition_v1"
    by_id = {t["id"]: t for t in rep["targets"]}
    assert "east_minus_west" in by_id and "delta_vs_mal" in by_id
    ew_anim = next(a for a in by_id["east_minus_west"]["aspects"] if a["aspect"] == "animation")
    assert ew_anim["beta_std"] < -0.10 and ew_anim["significant_95"] is True
    dm_anim = next(a for a in by_id["delta_vs_mal"]["aspects"] if a["aspect"] == "animation")
    assert dm_anim["beta_std"] < -0.05 and dm_anim["significant_95"] is True


def test_v157_charts_and_extension_zero_innerhtml() -> None:
    for fn in ("15_franchise_sequel_decay.png", "16_absa_impact_decomposition.png"):
        p = ROOT / "docs" / "release_v140" / fn
        assert p.exists() and p.stat().st_size > 15_000

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert re.match(r"^2\.(19|[2-9]\d)\.\d+$", mf["version"])
    assert mf["browser_specific_settings"]["gecko"]["data_collection_permissions"] == {"required": ["none"]}

    for rel in ("extension/content.js", "extension/popup/popup.js"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert re.search(r"\.(innerHTML|outerHTML|insertAdjacentHTML)\b|document\.write\(", src) is None, f"Unsafe HTML sink in {rel}"


def test_v157_automation_budget_and_metadata() -> None:
    for rel in (
        "scripts/check_dist_budget.py",
        "scripts/sync_hf_dataset.py",
        "scripts/build_monday_cron_digest.py",
        "public/data/cron_health_digest.json",
        "src/utils/appStateHelpers.js",
        "docs/PUBLISH_PACK_V157.md",
    ):
        assert (ROOT / rel).exists(), f"Missing {rel}"

    digest = json.loads((PUB / "cron_health_digest.json").read_text(encoding="utf-8"))
    assert digest["baselines_ok"] is True
    assert digest["winter_2027"]["radar_tracked"] >= 35

    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    assert re.match(r"^1\.(5[7-9]|[6-9]\d)\.\d+$", pkg["version"])

    dp_path = ROOT / "dist_dataset" / "datapackage.json"
    if dp_path.exists():
        dp = json.loads(dp_path.read_text(encoding="utf-8"))
        assert len(dp["resources"]) >= 23
