"""Invariants for v1.76.0: CI/digest fixes, sequel/remake/rev-age audits, Chart 31, API mirrors & refactors."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_cron_digest_and_mcp_json_fallback() -> None:
    digest = json.loads((PUB / "cron_health_digest.json").read_text(encoding="utf-8"))
    assert digest["baselines_ok"] is True
    assert digest["catalog"]["reading_total"] == 1024
    assert digest["catalog"]["reading_multi_platform"] >= 980

    # Verify animetop_mcp audit_mal_xml works even on nested JSON schema (no flat z_east column)
    sys.path.insert(0, str(ROOT / "scripts"))
    import animetop_mcp as mcp_mod

    orig_cache = mcp_mod._ANIME_CACHE
    try:
        mcp_mod._ANIME_CACHE = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
        import tempfile

        xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
<myanimelist>
  <anime><series_animedb_id>1</series_animedb_id><my_score>9</my_score><my_status>Completed</my_status></anime>
  <anime><series_animedb_id>52299</series_animedb_id><my_score>8</my_score><my_status>Completed</my_status></anime>
</myanimelist>"""
        with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as tf:
            tf.write(xml_sample)
            p = tf.name
        try:
            au = mcp_mod.audit_mal_xml(p, limit=3)
        finally:
            Path(p).unlink(missing_ok=True)
        assert au["mean_east_minus_west"] is not None
    finally:
        mcp_mod._ANIME_CACHE = orig_cache


def test_v176_controlled_audits_and_chart31() -> None:
    sq = json.loads((PUB / "franchise_sequel_controlled.json").read_text(encoding="utf-8"))
    assert sq["schema"] == "franchise_sequel_controlled_v1"
    assert sq["n_pairs"] >= 550
    assert sq["targets"]["d_cqi"]["adj_cluster_ci95"][1] < 0
    assert sq["targets"]["d_mal"]["adj_mean_centered"] > 0

    rm = json.loads((PUB / "remake_comparison_audit.json").read_text(encoding="utf-8"))
    assert rm["schema"] == "remake_comparison_audit_v1"
    assert rm["n_pairs"] >= 15

    ag = json.loads((PUB / "rev_adj_age_curve.json").read_text(encoding="utf-8"))
    assert ag["schema"] == "rev_adj_age_curve_v1"
    assert len(ag["buckets"]) >= 5
    b_3_5 = next(b for b in ag["buckets"] if b["age_min"] == 3)
    assert b_3_5["hurts_sig"] is True

    wn = json.loads((PUB / "reading_web_novel_ceiling.json").read_text(encoding="utf-8"))
    assert wn["schema"] == "reading_web_novel_ceiling_v1"
    assert wn["web_novel_count"] == 84

    ceil = json.loads((PUB / "absa_ceiling_report.json").read_text(encoding="utf-8"))
    assert ceil["absa_0m_breakdown"]["in_absa_cache_but_sparse"] == 20

    assert (ROOT / "docs" / "release_v140" / "31_v176_sequel_remake_and_rev_age.png").exists()
    assert (ROOT / "scripts" / "candidate_pool_queries.py").exists()

    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert astro_only.count("\n") < 640
    for fn in (
        "franchise_sequel_controlled.json",
        "remake_comparison_audit.json",
        "rev_adj_age_curve.json",
        "reading_web_novel_ceiling.json",
    ):
        assert fn in astro
