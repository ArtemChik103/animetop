"""Invariants for v1.83.0: rev_adj provenance audit, rev_source_map, Reading live check, cron sync, helper split & Ext v2.31.0."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v183_provenance_audit_and_chart38() -> None:
    prov = json.loads((PUB / "rev_adj_provenance_audit.json").read_text(encoding="utf-8"))
    assert prov["schema"] == "rev_adj_provenance_audit_v1"
    assert len(prov["era_provenance_matrix"]) == 4
    assert prov["rev_source_map_keys"] >= 2900

    src_map = json.loads((PUB / "rev_source_map.json").read_text(encoding="utf-8"))
    assert set(src_map.values()).issubset({"S", "B", "N"})
    assert len(src_map) == prov["rev_source_map_keys"]

    imp = json.loads((PUB / "v183_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v183_audit_impact_v1"
    assert imp["extension_version"] == "2.31.0"

    assert (ROOT / "docs" / "release_v140" / "38_v183_rev_provenance_and_reading_apples.png").exists()
    assert not (ROOT / "data" / "jikan_reviews_supplement.json").exists()


def test_v183_cron_rfc_split_and_extension() -> None:
    ry = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_all_scientific_audits.py" in ry
    assert "build_v183_provenance_audit.py" in ry
    assert "build_winter_2027_checkpoint_chart.py" in ry

    rfc = (ROOT / "docs" / "V2_SPEC_RFC.md").read_text(encoding="utf-8")
    assert "RFC (v1.2)" in rfc

    assert (ROOT / "src" / "animetop" / "core" / "enricher_review_metrics.py").exists()
    eh_lines = len((ROOT / "src" / "animetop" / "core" / "enricher_helpers.py").read_text(encoding="utf-8").splitlines())
    assert eh_lines < 500, f"Expected enricher_helpers.py < 500 lines, got {eh_lines}"

    manifest = (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    for fn in ("rev_adj_provenance_audit.json", "rev_source_map.json", "v183_audit_impact_report.json"):
        assert fn in manifest

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 31, 0)
    content = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    assert "rev-source-map.json" in content
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML"):
        assert bad not in content
