"""Invariants for v1.75.0 tracks: controlled audits, MNAR bounds, shadow v3, platform pilot, CLI/MCP & docs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_controlled_scientific_reports_valid() -> None:
    ew = json.loads((PUB / "east_west_absa_controlled.json").read_text(encoding="utf-8"))
    assert ew["schema"] == "east_west_absa_controlled_v1"
    assert ew["n"] >= 1300
    assert ew["models"]["controlled_additive"]["adj_r2"] > ew["models"]["raw_aspects_only"]["adj_r2"]
    assert "_unused_note" not in ew
    assert set(ew["interaction_2020s_vs_pre2000"].keys()) == {"plot", "animation", "sound", "characters", "pacing"}

    rd = json.loads((PUB / "reading_status_controlled.json").read_text(encoding="utf-8"))
    assert rd["schema"] == "reading_status_controlled_v1"
    assert rd["n_dated_fin_rel"] >= 990
    assert abs(rd["targets"]["cqi_rank"]["full"]["releasing_coef"]) < abs(rd["targets"]["cqi_rank"]["raw"]["releasing_coef"])

    mnar = json.loads((PUB / "mnar_sensitivity_bounds.json").read_text(encoding="utf-8"))
    assert mnar["schema"] == "mnar_sensitivity_bounds_v1"
    assert len(mnar["ipw_by_platform"]) == 3
    assert all(b["spearman_rho_vs_base"] >= 0.98 for b in mnar["mnar_bounds"])

    rv = json.loads((PUB / "rev_adj_oot_validation.json").read_text(encoding="utf-8"))
    assert rv["schema"] == "rev_adj_oot_validation_v1"
    assert len(rv["by_era"]) == 4


def test_shadow_v3_and_platform_pilot_valid() -> None:
    v3 = json.loads((PUB / "adaptation_2027_predictions_v3_shadow.json").read_text(encoding="utf-8"))
    assert v3["schema"] == "adaptation_2027_v3_shadow_v1"
    assert len(v3["items"]) == 12
    assert v3["cv_results"]["v3_genre_eb_only"]["rmse"] <= v3["cv_results"]["naive_source_copy"]["rmse"]

    # Frozen adaptation t0 must stay intact
    t0 = json.loads((PUB / "adaptation_2027_predictions_t0.json").read_text(encoding="utf-8"))
    assert t0["sha256"].startswith("8b7ebcced725")

    pilot = json.loads((PUB / "platform_pilot_report.json").read_text(encoding="utf-8"))
    assert pilot["schema"] == "platform_pilot_report_v1"
    assert pilot["decision"] == "NO_NEW_RATING_PLATFORM_ADDED_USE_CROSS_ID"
    wd = next(x for x in pilot["cross_id_sources"] if "Wikidata" in x["source"])
    assert wd["verified_added_to_bangumi_cache"] == 73


def test_animetop_mcp_cli_functions() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import animetop_mcp as mcp_mod

    st = mcp_mod.dataset_stats()
    assert st["anime_count"] >= 3838
    assert st["reading_count"] == 1024

    hits = mcp_mod.search_anime("Cowboy Bebop", limit=3)
    assert hits and hits[0]["mal_id"] == "1"
    assert hits[0]["en"] == "Cowboy Bebop"

    cmp_res = mcp_mod.compare_anime("52299", "57658")
    assert "diff_a_minus_b" in cmp_res
    top_off = mcp_mod.top_anime(include_rev_adj=False, limit=5)
    assert len(top_off) == 5

    rd = mcp_mod.search_reading("Berserk", adapted_only=True, limit=3)
    assert rd and rd[0]["id"] == "30002"

    # Test MAL XML offline audit on a temporary export
    import tempfile

    xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
<myanimelist>
  <anime><series_animedb_id>1</series_animedb_id><my_score>9</my_score><my_status>Completed</my_status></anime>
  <anime><series_animedb_id>52299</series_animedb_id><my_score>8</my_score><my_status>Completed</my_status></anime>
  <anime><series_animedb_id>5114</series_animedb_id><my_score>0</my_score><my_status>Plan to Watch</my_status></anime>
</myanimelist>"""
    with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as tf:
        tf.write(xml_sample)
        xml_path = tf.name
    try:
        au = mcp_mod.audit_mal_xml(xml_path, limit=5)
    finally:
        Path(xml_path).unlink(missing_ok=True)
    assert au["watched_entries_in_xml"] == 2
    assert au["matched_in_catalog"] == 2
    assert au["mean_east_minus_west"] is not None
    assert "recommended_unwatched_gems" in au


def test_v175_ablation_ceiling_impact_and_audits_split() -> None:
    ab = json.loads((PUB / "rev_adj_2020s_ablation.json").read_text(encoding="utf-8"))
    assert ab["schema"] == "rev_adj_2020s_ablation_v1"
    assert ab["formula_changed"] is False
    assert len(ab["variants"]) == 6

    ceil = json.loads((PUB / "absa_ceiling_report.json").read_text(encoding="utf-8"))
    assert ceil["schema"] == "absa_ceiling_report_v1"
    assert ceil["remaining_platform_gaps"]["aod_2026_27_missing_bgm_hits"] == 0

    imp = json.loads((PUB / "v175_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v175_audit_impact_v1"
    assert imp["bangumi_unique_ids_after"] == 3583

    pilot = json.loads((PUB / "platform_pilot_report.json").read_text(encoding="utf-8"))
    aod = next(x for x in pilot["cross_id_sources"] if "anime-offline-database" in x["source"])
    assert aod["status"] == "AUDITED_NO_BANGUMI_KEY"

    assert (ROOT / "scripts" / "audits" / "ew_absa.py").exists()
    assert (ROOT / "scripts" / "audits" / "mnar.py").exists()
    runner_lines = len((ROOT / "scripts" / "build_controlled_audits.py").read_text(encoding="utf-8").splitlines())
    assert runner_lines < 80

    assert (ROOT / "docs" / "release_v140" / "30_v175_controlled_audits_and_mnar.png").exists()

    astro_cfg = (ROOT / "astro.config.mjs").read_text(encoding="utf-8") + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    for fn in (
        "rev_adj_2020s_ablation.json",
        "absa_ceiling_report.json",
        "v175_audit_impact_report.json",
        "mnar_sensitivity_bounds.json",
    ):
        assert fn in astro_cfg
