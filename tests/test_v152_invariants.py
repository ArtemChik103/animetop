"""Invariants for v1.52.0: Anime + Reading Bangumi backfill, fixed Frozen 2026 Final Snapshot, YEAR_2026_SUMMARY.md, MethodologyCharts refactor, and v1.52 notebook."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_reading_and_anime_bangumi_v152_coverage() -> None:
    rep = json.loads((ROOT / "data" / "reading_bangumi_all_search_report.json").read_text(encoding="utf-8"))
    assert rep["matched"] >= 180 and rep["stopped_reason"] == "completed"

    man = json.loads((ROOT / "public" / "data" / "reading_manifest.json").read_text(encoding="utf-8"))
    assert man["total_titles"] == 1024
    assert man["with_bangumi"] >= 890
    assert man["multi_platform_titles"] >= 980

    bgm_anime = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    # v1.64.0 removed 182 shared bangumi_id duplicates and recovered +48 unique IDs (3,336 unique entries)
    assert len(bgm_anime) >= 3330
    assert (ROOT / "data" / "bangumi_cache.json").stat().st_size < 650_000


def test_retro_2026_snapshot_seasons_non_null_and_summary_doc() -> None:
    snap = json.loads((ROOT / "public" / "data" / "retro_2026_final_snapshot.json").read_text(encoding="utf-8"))
    seasons = snap.get("seasons_summary") or []
    assert len(seasons) == 4
    for s in seasons:
        assert s.get("season") and s.get("top1_overall") and s.get("top1_newcomer"), f"Null in seasons_summary: {s}"

    summary_md = (ROOT / "docs" / "YEAR_2026_SUMMARY.md").read_text(encoding="utf-8")
    assert snap["snapshot_sha256"] in summary_md
    assert "Top-10 Anime of 2026" in summary_md
    assert "Journal with Witch" in summary_md


def test_notebook_and_methodology_charts_refactor() -> None:
    import re

    nb_raw = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.5\d", nb_raw) and "kruskal_wallis_by_category" in nb_raw and "retro_2026_final_snapshot.json" in nb_raw
    assert (ROOT / "src" / "components" / "MethodologyCharts.astro").exists()
    assert (ROOT / "scripts" / "merge_reading_bangumi_scores.py").exists()
    assert (ROOT / "scripts" / "build_year_2026_summary.py").exists()
