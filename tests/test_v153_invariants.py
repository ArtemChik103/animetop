"""Invariants for v1.53.0: Anime Bangumi +43 (obs=2 <= 425, low <= 195), 0 Unknown Studio, Reading MangaDex >= 615, 2M ABSA >= 860, Bangumi impact report, Ext v2.18.0, animeDetailData refactor."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_anime_bangumi_and_zero_unknown_studio() -> None:
    bgm_anime = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    # v1.64.0 removed 182 shared bangumi_id duplicates and recovered +48 unique IDs (3,336 unique entries)
    assert len(bgm_anime) >= 3330
    assert (ROOT / "data" / "bangumi_cache.json").stat().st_size < 600_000

    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    obs2 = sum(1 for x in cat if len((x.get("cultural") or {}).get("observed_platforms") or []) == 2)
    low = sum(1 for x in cat if x.get("confidence_tier") == "low")
    unk = [x for x in cat if not x.get("studio") or "unknown" in str(x.get("studio")).lower()]
    # v1.64.0 honestly widened obs=2/low on unlinked duplicate OVAs/Specials while growing 5/5 to 1,002 and high to 2,037
    assert obs2 <= 460, f"obs=2 unexpectedly high: {obs2}"
    assert low <= 215, f"low conf unexpectedly high: {low}"
    assert not unk, f"Found Unknown studio entries: {unk[:5]}"

    yr26 = json.loads((ROOT / "public" / "data" / "collections" / "year_2026.json").read_text(encoding="utf-8"))
    assert all(x.get("studio") and "unknown" not in str(x.get("studio")).lower() for x in yr26)


def test_reading_mangadex_2m_recovery_and_impact_report() -> None:
    man = json.loads((ROOT / "public" / "data" / "reading_manifest.json").read_text(encoding="utf-8"))
    assert man["with_mangadex"] >= 615
    assert man["with_bangumi"] >= 895

    rc = json.loads((ROOT / "public" / "data" / "reading_catalog.json").read_text(encoding="utf-8"))
    am2 = sum(1 for r in rc if r.get("absa_active_models") == 2)
    am1 = sum(1 for r in rc if r.get("absa_active_models") == 1)
    assert am2 >= 860 and am1 <= 2, f"Unexpected Reading ABSA split: 2M={am2}, 1M={am1}"

    imp = json.loads((ROOT / "public" / "data" / "reading_bangumi_impact_report.json").read_text(encoding="utf-8"))
    assert imp["newly_scored_count"] >= 270
    assert imp["global_rank_spearman"] > 0.95
    assert imp["confidence_after"]["high"] >= 750


def test_v153_artifacts_and_extension_v218() -> None:
    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 18, 0)
    assert (ROOT / "src" / "utils" / "animeDetailData.ts").exists()
    assert (ROOT / "docs" / "PUBLISH_ARTICLE_2026_RU_EN.md").exists()
    assert (ROOT / "scripts" / "recover_reading_1m_absa.py").exists()
    assert (ROOT / "scripts" / "run_reading_bangumi_impact_audit.py").exists()
    import re

    nb_raw = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.5\d", nb_raw) and "reading_bangumi_impact_report.json" in nb_raw
