"""Invariants for v1.81.0: powered disjoint newest-vs-suggested (n>=800), final Bangumi ceiling, v2-shadow UI/Ext v2.29.0, Chart 36."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v181_audits_ceiling_and_chart36() -> None:
    imp = json.loads((PUB / "v181_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v181_audit_impact_v1"
    assert imp["total_disjoint_pairs"] >= 800
    assert imp["suggested_cache_keys"] >= 80

    ceil = json.loads((PUB / "bangumi_ceiling_v181.json").read_text(encoding="utf-8"))
    assert ceil["schema"] == "bangumi_ceiling_v181"
    assert ceil["anime_active_bangumi"] >= 3351
    assert ceil["reading_active_bangumi"] >= 902

    rv = json.loads((PUB / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))
    assert rv["suggested_cache_keys"] >= 80
    b02 = next(b for b in rv["buckets"] if b["bucket"].startswith("0–2y"))
    b35 = next(b for b in rv["buckets"] if b["bucket"].startswith("3–5y"))
    assert b02["n_paired_helpful"] >= 20
    assert b35["n_paired_helpful"] >= 25
    assert b02["mean_newest_minus_helpful"] > 0.3
    assert b35["mean_newest_minus_helpful"] > 0.3

    assert not (ROOT / "data" / "jikan_reviews_supplement.json").exists()
    assert (ROOT / "data" / "mal_reviews_suggested_cache.json.gz").exists()
    assert (ROOT / "docs" / "release_v140" / "36_v181_newest_vs_suggested_powered_and_bangumi_ceiling.png").exists()


def test_v181_mcp_extension_mirrors_and_archive() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import animetop_mcp as mcp

    assert hasattr(mcp, "audit_mal_xml")
    assert "v2_shadow_biggest_shifts" in (ROOT / "scripts" / "animetop_mcp.py").read_text(encoding="utf-8")

    manifest = (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "bangumi_ceiling_v181.json" in manifest
    assert "v181_audit_impact_report.json" in manifest

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 29, 0)
    content = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    assert "v2-shadow " in content
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML"):
        assert bad not in content

    assert (ROOT / "docs" / "ARCHIVE_RELEASES.md").exists()
    assert (ROOT / "scripts" / "build_winter_2027_checkpoint_chart.py").exists()
