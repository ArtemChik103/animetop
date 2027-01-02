"""Invariants for v1.82.0: apples-to-apples live review-sort mechanics (n>=110), Reading ABSA ceiling, Story Ch.06, Promotion Gate & Ext v2.30.0."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v182_review_mechanics_and_reading_ceiling() -> None:
    mech = json.loads((PUB / "review_sort_mechanics_v182.json").read_text(encoding="utf-8"))
    assert mech["schema"] == "review_sort_mechanics_v182"
    assert mech["total_live_paired_anime"] >= 110
    assert len(mech["anime_live_buckets"]) == 5
    for b in mech["anime_live_buckets"]:
        assert b["newest_minus_suggested"] > 0.0
        assert b["suggested_low4_pct"] > b["newest_low4_pct"]
        assert b["suggested_score_std"] > b["newest_score_std"]

    ceil = json.loads((PUB / "reading_absa_ceiling_v182.json").read_text(encoding="utf-8"))
    assert ceil["schema"] == "reading_absa_ceiling_v182"
    assert ceil["reading_with_absa"] == 877
    assert ceil["no_absa_bgm_comments_ge2"] == 0
    assert ceil["no_absa_anilist_nonempty"] == 0
    assert ceil["no_absa_mal_nonempty"] == 0

    imp = json.loads((PUB / "v182_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v182_audit_impact_v1"
    assert imp["suggested_cache_keys"] >= 140
    assert imp["live_paired_anime"] >= 110

    assert (ROOT / "docs" / "release_v140" / "37_v182_review_mechanics_and_reading_ceiling.png").exists()
    assert not (ROOT / "data" / "jikan_reviews_supplement.json").exists()


def test_v182_runner_rfc_extension_and_mirrors() -> None:
    assert (ROOT / "scripts" / "build_all_scientific_audits.py").exists()
    rfc = (ROOT / "docs" / "V2_SPEC_RFC.md").read_text(encoding="utf-8")
    assert "RFC (v1.1)" in rfc
    assert "scraper-era confound" in rfc

    manifest = (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    for fn in ("review_sort_mechanics_v182.json", "reading_absa_ceiling_v182.json", "v182_audit_impact_report.json"):
        assert fn in manifest

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 30, 0)
    content = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML"):
        assert bad not in content
