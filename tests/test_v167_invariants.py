"""Invariants for v1.67.0: blind 2M ABSA gap recovery, Filmarks 2020-2026 pass, year_2026 post-audit diff, cache guards, Ext v2.23.0, 37 resources."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v167_absa_recovery_and_filmarks_pass() -> None:
    imp = json.loads((ROOT / "public" / "data" / "v167_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v167_audit_impact_v1"
    assert imp["absa_2m_after"] >= 3640
    assert imp["absa_0m_after"] <= 198
    assert imp["absa_1m_after"] == 0
    assert imp["newly_gained_2m_absa_titles"] >= 40
    assert imp["newly_gained_filmarks_titles"] >= 10
    assert imp["newly_gained_anidb_titles"] == 0
    assert imp["ensemble_dual_model_titles"] >= 3790

    fm = json.loads((ROOT / "data" / "filmarks_cache.json").read_text(encoding="utf-8"))
    for mid in ("41168", "51367", "61967", "61323", "52747", "59841", "64266"):
        assert mid in fm and float(fm[mid]["score"]) > 0 and int(fm[mid]["votes"]) > 0

    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    pc = json.loads((ROOT / "data" / "pros_cons_en_cache.json").read_text(encoding="utf-8"))
    assert all(str(x["mal_id"]) in pc for x in cat)


def test_v167_year2026_post_audit_diff_and_frozen_guard() -> None:
    diff = json.loads((ROOT / "public" / "data" / "year_2026_post_audit_diff.json").read_text(encoding="utf-8"))
    assert diff["schema"] == "year_2026_post_audit_diff_v1"
    assert diff["top1_unchanged"] is True
    assert len(diff["current_top10_vs_frozen"]) == 10

    frz_src = (ROOT / "scripts" / "freeze_retro_2026_final.py").read_text(encoding="utf-8")
    assert '"--force" not in sys.argv' in frz_src

    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "audit_dedup_anime_bangumi.py --apply" in wf
    assert "backfill_filmarks_obs4.py --limit 30 --delay 1.2 --apply" in wf
    assert "build_year_2026_post_audit_diff.py" in wf


def test_v167_hygiene_extension_chart22_and_bundle() -> None:
    for fn in (
        "absa_arbitration_cache.json",
        "collections_manifest.json",
        "data_health_matrix.json",
        "posters_by_id.json",
        "reading_bangumi_all_search_report.json",
        "reading_bangumi_reviews_pilot.json",
        "reading_complaints_en_cache.json",
        "summer_2026_raw.json",
    ):
        assert (ROOT / "data" / fn).read_text(encoding="utf-8").count("\n") == 0, f"{fn} not minified"

    chart = ROOT / "docs" / "release_v140" / "22_v167_absa_and_year2026_diff.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    ver_parts = tuple(int(x) for x in mf["version"].split("."))
    assert ver_parts >= (2, 23, 0)
    assert not re.search(r"\.(innerHTML|outerHTML|insertAdjacentHTML)\b", (ROOT / "extension" / "content.js").read_text(encoding="utf-8"))

    astro = (ROOT / "astro.config.mjs").read_text(encoding="utf-8") + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "v167-audit-impact.json" in astro
    assert "year-2026-post-audit-diff.json" in astro

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "v167_audit_impact_report.json" in bundle
    assert "year_2026_post_audit_diff.json" in bundle
