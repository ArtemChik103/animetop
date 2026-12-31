"""Invariants for v1.66.0: AniDB obs=4 priority (+92), Dr. STONE S2 Filmarks, 100% pros_cons_en, minified caches, HF EDA v1.66, 35 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v166_anidb_filmarks_and_pros_cons_en() -> None:
    adb_src = (ROOT / "scripts" / "fetch_anidb_cache.py").read_text(encoding="utf-8")
    assert "--prefer-obs4" in adb_src

    adb = json.loads((ROOT / "data" / "anidb_cache.json").read_text(encoding="utf-8"))
    aids = [int(v["anidb_id"]) for v in adb.values() if isinstance(v, dict) and v.get("anidb_id")]
    valid_adb = sum(
        1 for v in adb.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0 and int(v.get("votes") or 0) >= 20
    )
    assert len(aids) == len(set(aids)) and valid_adb >= 1735

    fm = json.loads((ROOT / "data" / "filmarks_cache.json").read_text(encoding="utf-8"))
    assert int(fm["40852"]["votes"]) == 21064
    assert not [k for k, v in fm.items() if isinstance(v, dict) and "/vod" in str(v.get("url") or "")]

    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    pc = json.loads((ROOT / "data" / "pros_cons_en_cache.json").read_text(encoding="utf-8"))
    missing_pc = [str(x["mal_id"]) for x in cat if str(x["mal_id"]) not in pc]
    assert not missing_pc, f"Active catalog titles missing pros_cons_en: {missing_pc[:10]}"


def test_v166_hygiene_eda_and_impact_report() -> None:
    for fn in (
        "absa_en_cache.json",
        "absa_gemini_audit_cache.json",
        "anilist_2026_seasons.json",
        "anilist_staff_cache.json",
        "anime_bangumi_dedup_report.json",
        "canonical_summer_2026_raw.json",
        "posters_cache.json",
        "posters_verified.json",
    ):
        assert (ROOT / "data" / fn).read_text(encoding="utf-8").count("\n") == 0, f"{fn} not minified"

    imp = json.loads((ROOT / "public" / "data" / "v166_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v166_audit_impact_v1"
    assert imp["obs_after"]["5"] >= 1230
    assert imp["newly_gained_anidb_titles"] >= 85

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "v166_audit_impact_report.json" in bundle

    eda = (ROOT / "notebooks" / "animetop_honest_cqi_eda.ipynb").read_text(encoding="utf-8")
    assert "v166_audit_impact_report.json" in eda
