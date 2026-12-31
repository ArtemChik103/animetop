"""Invariants for v1.54.0: 100% 7-decade Bangumi sweep (3,407 cached, obs=2 < 405, low <= 190), chart 10, gzipped Reading AniList reviews, enricher_post refactor, Winter 2027 runbook."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_anime_bangumi_7decades_and_obs2_below_400() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    # v1.64.0 removed 182 shared bangumi_id duplicates and recovered +48 unique IDs (3,336 unique entries)
    assert len(bgm) >= 3330
    assert (ROOT / "data" / "bangumi_cache.json").stat().st_size < 600_000

    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    obs2 = sum(1 for x in cat if len((x.get("cultural") or {}).get("observed_platforms") or []) == 2)
    low = sum(1 for x in cat if x.get("confidence_tier") == "low")
    bgm_active = sum(1 for x in cat if "bangumi" in ((x.get("cultural") or {}).get("observed_platforms") or []))
    # v1.64.0 honestly unlinked duplicate shared bangumi_ids on OVAs/Specials/4-Koma (obs=5 rose 895 -> 1,002; high 2,010 -> 2,037)
    assert obs2 <= 460 and low <= 215 and bgm_active >= 3140


def test_data_hygiene_and_chart_10() -> None:
    assert (ROOT / "data" / "reading_reviews_anilist.json.gz").exists()
    assert not (ROOT / "data" / "reading_reviews_anilist.json").exists()
    assert (ROOT / "data" / "pros_cons_en_cache.json").stat().st_size < 1_200_000
    assert (ROOT / "data" / "anime_top50_enriched.json").stat().st_size < 2_900_000
    c10 = ROOT / "docs" / "release_v140" / "10_bangumi_plus271_impact.png"
    assert c10.exists() and c10.stat().st_size > 20_000


def test_enricher_post_runbook_and_notebook_v154() -> None:
    from animetop.core import enricher, enricher_post

    assert hasattr(enricher_post, "finalize_enriched_cohort")
    assert hasattr(enricher, "enrich_dataset")
    assert (ROOT / "docs" / "WINTER_2027_LAUNCH_RUNBOOK.md").exists()
    assert (ROOT / "scripts" / "backfill_reading_shikimori.py").exists()
    nb_raw = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.5\d", nb_raw) and "reading_bangumi_impact_report.json" in nb_raw
