"""Invariants for v1.79.0: Bangumi taxonomy, Reading composition, newest-vs-helpful cause, Chart 34, MCP/DuckDB & Ext v2.28.0."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v179_audits_and_chart34() -> None:
    bt = json.loads((PUB / "bangumi_missingness_taxonomy.json").read_text(encoding="utf-8"))
    assert bt["schema"] == "bangumi_missingness_taxonomy_v1"
    assert bt["missing_bangumi_total"] >= 450
    assert bt["structural_or_merged_count"] >= 90
    assert set(bt["verified_merged_ids"]) == {"11741", "10863", "37095", "50360"}

    rc = json.loads((PUB / "reading_platform_composition.json").read_text(encoding="utf-8"))
    assert rc["schema"] == "reading_platform_composition_v1"
    assert rc["n_titles"] == 1024

    rv = json.loads((PUB / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))
    assert rv["schema"] == "rev_adj_newest_vs_suggested_v1"
    assert rv["matched_catalog_titles"] >= 800
    assert rv["worst_newest_gap_bucket"].startswith("3–5y")

    assert (ROOT / "docs" / "release_v140" / "34_v179_bangumi_taxonomy_reading_comp_and_rev_cause.png").exists()


def test_v179_mcp_extension_refactors_and_mirrors() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import animetop_mcp as mcp

    sh = mcp.compare_v1_vs_v2("52991")
    assert "cqi_v2_half_under_6" in sh and "delta_ramp_4_7" in sh
    pl = mcp.explain_missing_platforms("11741")
    assert pl["bangumi_verified_merged"] is True

    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert astro_only.count("\n") < 640
    for fn in (
        "bangumi_missingness_taxonomy.json",
        "reading_platform_composition.json",
        "rev_adj_newest_vs_suggested.json",
    ):
        assert fn in astro

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 28, 0)
    content = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    assert "Merged BGM" in content and "WEST ONLY" in content
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML"):
        assert bad not in content

    for p in ("src/utils/easternCombo.js", "src/utils/exportListCards.js", "src/utils/appCollectionLoader.js", "src/animetop/core/enricher_output.py"):
        assert (ROOT / p).exists()
