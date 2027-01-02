"""Schema integrity guards for all mutable upstream cache files under data/."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(name: str) -> Any:
    p = DATA_DIR / name
    assert p.exists(), f"Missing cache file: {p}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_anilist_tags_cache_schema() -> None:
    tc = _load("anilist_tags_cache.json")
    assert isinstance(tc, dict) and len(tc) > 2000
    for k, v in tc.items():
        assert isinstance(v, dict), f"anilist_tags_cache[{k}] must be dict, got {type(v).__name__}"
        if "tags" in v and v["tags"] is not None:
            assert isinstance(v["tags"], list), f"anilist_tags_cache[{k}].tags must be list"


def test_bangumi_cache_schema() -> None:
    bgm = _load("bangumi_cache.json")
    assert isinstance(bgm, dict) and len(bgm) > 2500
    seen_bgm_ids: dict[int, str] = {}
    for k, v in bgm.items():
        assert isinstance(v, dict), f"bangumi_cache[{k}] must be dict, got {type(v).__name__}"
        assert "bgm_id" not in v, f"bangumi_cache[{k}] uses deprecated key 'bgm_id' instead of 'bangumi_id'"
        if v.get("score") is not None:
            assert isinstance(v["score"], (int, float)), f"bangumi_cache[{k}].score invalid"
            assert 1.0 <= float(v["score"]) <= 10.0, f"bangumi_cache[{k}].score out of range"
        if v.get("votes") is not None:
            assert isinstance(v["votes"], int) and v["votes"] >= 0, f"bangumi_cache[{k}].votes invalid"
        if v.get("bangumi_id") is not None:
            bid = int(v["bangumi_id"])
            assert bid not in seen_bgm_ids, f"Duplicate anime bangumi_id {bid}: {seen_bgm_ids[bid]} vs {k}"
            seen_bgm_ids[bid] = str(k)
    # Guard verified 2025 BL ONA Quiet Please! against 1945 Tom & Jerry collision (bgm 132372)
    assert "62419" not in bgm or bgm["62419"].get("bangumi_id") != 132372


def test_ru_titles_cache_schema() -> None:
    ru = _load("ru_titles_cache.json")
    assert isinstance(ru, dict) and len(ru) > 3000
    for k, v in ru.items():
        assert isinstance(v, str), f"ru_titles_cache[{k}] must be str, got {type(v).__name__}"


def test_filmarks_cache_schema_no_dupes() -> None:
    fm = _load("filmarks_cache.json")
    assert isinstance(fm, dict) and len(fm) > 1500
    seen_urls: dict[str, str] = {}
    for k, v in fm.items():
        if not isinstance(v, dict):
            continue
        url = str(v.get("url") or "").strip().rstrip("/")
        if url:
            assert "/vod" not in url.lower(), f"Filmarks URL contains /vod subpage for {k}: {url}"
            assert url not in seen_urls, f"Duplicate Filmarks URL {url}: {seen_urls[url]} vs {k}"
            seen_urls[url] = str(k)
        if not v.get("miss") and v.get("score") is not None and float(v["score"]) > 0:
            votes = int(v.get("votes") or 0)
            assert votes > 0, f"Filmarks valid entry {k} ({url}) has zero/missing votes"


def test_reading_bangumi_cache_no_shared_bgm_ids() -> None:
    raw = _load("reading_raw_cache.json")
    bgm = raw.get("bangumi") or {}
    assert isinstance(bgm, dict) and len(bgm) > 400
    seen_bids: dict[int, str] = {}
    for aid, ent in bgm.items():
        if not isinstance(ent, dict) or not ent.get("bgm_id"):
            continue
        bid = int(ent["bgm_id"])
        assert bid not in seen_bids, f"Duplicate Reading bgm_id {bid}: {seen_bids[bid]} vs {aid}"
        seen_bids[bid] = str(aid)


def test_bangumi_year_mismatch_guard() -> None:
    """Prevent silent season/OVA year mismatches in data/bangumi_cache.json (exempt known long-running broadcasts)."""
    bgm = _load("bangumi_cache.json")
    cat = json.loads((DATA_DIR.parent / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    exempt = {"966", "8687", "53876", "51836", "59953", "1951", "365"}
    bad = []
    for x in cat:
        mid = str(x.get("mal_id") or "")
        if mid in exempt or mid not in bgm:
            continue
        v = bgm[mid]
        if not isinstance(v, dict) or not v.get("bangumi_id"):
            continue
        ds = str(v.get("date") or "")
        cy = int(x.get("year") or 0)
        if len(ds) >= 4 and ds[:4].isdigit() and cy > 0:
            by = int(ds[:4])
            if abs(by - cy) >= 2:
                bad.append((mid, x.get("en"), cy, by, v.get("bangumi_id")))
    assert not bad, f"Unexpected Bangumi |year_diff|>=2 mismatches: {bad}"


def test_filmarks_year_mismatch_guard() -> None:
    """Prevent silent movie/season year mismatches in data/filmarks_cache.json (exempt known ongoing broadcasts)."""
    fm = _load("filmarks_cache.json")
    cat = json.loads((DATA_DIR.parent / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    exempt = {"8687", "53876"}
    bad = []
    for x in cat:
        mid = str(x.get("mal_id") or "")
        if mid in exempt or mid not in fm:
            continue
        v = fm[mid]
        if not isinstance(v, dict) or v.get("miss") or not v.get("score"):
            continue
        fy = v.get("year")
        cy = int(x.get("year") or 0)
        if fy and str(fy).isdigit() and cy > 0 and abs(int(fy) - cy) >= 2:
            bad.append((mid, x.get("en"), cy, int(fy), v.get("url")))
    assert not bad, f"Unexpected Filmarks |year_diff|>=2 mismatches: {bad}"


def test_mal_reviews_no_sort_collision() -> None:
    """Guard separate MAL review sort caches so sort=newest and sort=suggested never collide."""
    import gzip

    newest_p = DATA_DIR / "mal_reviews_newest_cache.json.gz"
    if newest_p.exists():
        with gzip.open(newest_p, "rt", encoding="utf-8") as f:
            newest = json.load(f)
        assert isinstance(newest, dict) and len(newest) >= 1000
        bad_n = [
            (mid, r.get("sort"))
            for mid, revs in newest.items()
            if isinstance(revs, list)
            for r in revs
            if isinstance(r, dict) and r.get("sort") not in (None, "", "newest")
        ]
        assert not bad_n, f"Non-newest sort leaked into mal_reviews_newest_cache: {bad_n[:5]}"

    sugg_p = DATA_DIR / "mal_reviews_suggested_cache.json.gz"
    if sugg_p.exists():
        with gzip.open(sugg_p, "rt", encoding="utf-8") as f:
            sugg = json.load(f)
        assert isinstance(sugg, dict)
        bad_s = [
            (mid, r.get("sort"))
            for mid, revs in sugg.items()
            if isinstance(revs, list)
            for r in revs
            if isinstance(r, dict) and r.get("sort") not in (None, "", "suggested")
        ]
        assert not bad_s, f"Non-suggested sort leaked into mal_reviews_suggested_cache: {bad_s[:5]}"
