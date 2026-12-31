"""Invariants for v1.64.0: anime Bangumi dedup (0 dup IDs), Filmarks /vod fix, AniDB backfill, radar schema, 33 dataset resources."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v164_bangumi_cache_strictly_deduplicated() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    bids = [int(v["bangumi_id"]) for v in bgm.values() if isinstance(v, dict) and v.get("bangumi_id")]
    dups = {bid: cnt for bid, cnt in Counter(bids).items() if cnt > 1}
    assert not dups, f"Shared bangumi_id collisions found: {list(dups.items())[:5]}"

    # Key canonical separations & recoveries
    assert bgm["40456"]["bangumi_id"] == 291494  # Demon Slayer Mugen Train Movie
    assert bgm["49926"]["bangumi_id"] == 350764  # Demon Slayer Mugen Train TV Arc
    assert bgm["5341"]["bangumi_id"] == 1512     # Spice and Wolf II
    assert bgm["2966"]["bangumi_id"] == 282      # Spice and Wolf S1
    assert bgm["1889"]["bangumi_id"] == 288      # When They Cry Kai
    assert bgm["934"]["bangumi_id"] == 289       # When They Cry S1
    assert bgm["5114"]["bangumi_id"] == 1428     # FMAB
    assert "6421" not in bgm or bgm["6421"]["bangumi_id"] != 1428
    assert "7902" not in bgm or bgm["7902"]["bangumi_id"] != 1428
    assert bgm["46095"]["bangumi_id"] == 325286  # Vivy -Fluorite Eye's Song-


def test_v164_filmarks_vod_stripped_and_anidb_expanded() -> None:
    fm = json.loads((ROOT / "data" / "filmarks_cache.json").read_text(encoding="utf-8"))
    vods = [k for k, v in fm.items() if isinstance(v, dict) and "/vod" in str(v.get("url") or "")]
    assert not vods, f"Found /vod URLs in filmarks_cache.json: {vods[:5]}"
    assert int(fm["1130"]["votes"]) < 5000  # Once Upon A Time (1986), repaired from 299,129 -> 181
    assert int(fm["3886"]["votes"]) < 5000  # Super Mario Bros (1986), repaired from 165,243 -> 269
    assert int(fm["3475"]["votes"]) < 2000  # Muramasa (1987), repaired from 7,319 -> 111

    fm_src = (ROOT / "scripts" / "fetch_filmarks_cache.py").read_text(encoding="utf-8")
    assert "/vod/?" in fm_src or 'r"/vod/?$"' in fm_src
    assert 'payload.get("movie_id")' in fm_src

    adb = json.loads((ROOT / "data" / "anidb_cache.json").read_text(encoding="utf-8"))
    valid_adb = sum(
        1 for v in adb.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0 and int(v.get("votes") or 0) >= 20
    )
    assert valid_adb >= 1540


def test_v164_radars_runbook_dataset_and_impact_reports() -> None:
    for rname in ("winter_2027_radar.json", "spring_2027_radar.json", "summer_2027_radar.json", "fall_2027_radar.json"):
        doc = json.loads((ROOT / "public" / "data" / rname).read_text(encoding="utf-8"))
        assert doc.get("fetched_at"), f"Missing fetched_at in {rname}"
        assert doc.get("source"), f"Missing source in {rname}"

    runbook = (ROOT / "docs" / "WINTER_2027_LAUNCH_RUNBOOK.md").read_text(encoding="utf-8")
    assert "/en/winter-2027/" not in runbook
    assert "/ru/winter-2027/" in runbook
    assert "summer_2027_predictions_t0.json" in runbook

    bundle_src = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    for fname in ("bangumi_jp_impact_report.json", "anime_bangumi_dedup_report.json", "v164_audit_impact_report.json"):
        assert fname in bundle_src, f"Missing in build_open_dataset_bundle.py: {fname}"

    dedup = json.loads((ROOT / "public" / "data" / "anime_bangumi_dedup_report.json").read_text(encoding="utf-8"))
    assert dedup["schema"] == "anime_bangumi_dedup_v1"
    assert dedup["entries_removed"] >= 180

    imp = json.loads((ROOT / "public" / "data" / "v164_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v164_audit_impact_v1"
    assert imp["newly_gained_filmarks_titles"] >= 80
    assert imp["newly_gained_anidb_titles"] >= 70
