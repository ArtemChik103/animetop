"""Invariants for v1.80.0: powered 3-5y sort=newest check, verified Bangumi closure, api_v1_manifest split, Story Ch.05 & Chart 35."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v180_audits_bangumi_and_chart35() -> None:
    imp = json.loads((PUB / "v180_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v180_audit_impact_v1"
    assert imp["anime_bangumi_added"] == 9
    assert imp["reading_bangumi_added"] == 5
    assert imp["mal_newest_2022_2024_mirrored"] == 24
    assert imp["astro_config_lines_after"] < 260

    rv = json.loads((PUB / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))
    b35 = next(b for b in rv["buckets"] if b["bucket"].startswith("3–5y"))
    assert b35["n_newest_vs_mal"] >= 35

    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    for mid, bid in (
        ("37936", 305515),
        ("60108", 518603),
        ("50672", 366566),
        ("27947", 115661),
        ("27663", 113906),
        ("137", 10356),
        ("2355", 24154),
        ("1316", 47534),
        ("5306", 4480),
    ):
        assert bgm[mid]["bangumi_id"] == bid

    raw_r = json.loads((ROOT / "data" / "reading_raw_cache.json").read_text(encoding="utf-8"))["bangumi"]
    for rid, bid in (("33006", 52968), ("138072", 347031), ("33008", 52969), ("30872", 52967), ("100068", 208489)):
        assert raw_r[rid]["bgm_id"] == bid

    assert not (ROOT / "data" / "jikan_reviews_supplement.json").exists()
    assert (ROOT / "docs" / "release_v140" / "35_v180_newest_cause_powered_and_arc_summary.png").exists()


def test_v180_manifest_story_and_readiness_guards() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    assert astro_only.count("\n") < 260
    assert "buildApiV1Manifest" in astro_only

    manifest = (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "v180_audit_impact_report.json" in manifest
    assert "v180-audit-impact.json" in manifest

    story = (ROOT / "src" / "components" / "StoryPage.astro").read_text(encoding="utf-8")
    assert 'id="arc-summary"' in story
    assert "V2_SPEC_RFC.md" in story
    assert "#v179-audits" in story

    ready = (ROOT / "scripts" / "verify_winter_2027_readiness.py").read_text(encoding="utf-8")
    assert "verify_repo_guards" in ready
    assert "sync_ext_offline_tables.py" in ready
