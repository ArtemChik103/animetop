"""Invariant guard tests for committed gzipped direct-MAL review caches."""

from __future__ import annotations

import gzip
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPP_GZ = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json.gz")
NEWEST_GZ = os.path.join(BASE_DIR, "data", "mal_reviews_newest_cache.json.gz")
READING_GZ = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json.gz")

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
_BUCKETS = ("nice", "love_it", "funny", "confusing", "informative", "well_written", "creative")


def _load_gz(path: str) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as gf:
        data = json.load(gf)
    assert isinstance(data, dict)
    return data


def _check_reviews_dict(data: dict, *, require_newest: bool = False, min_keys: int = 1) -> None:
    assert len(data) >= min_keys, f"Expected >= {min_keys} keys, got {len(data)}"
    bad_dates = 0
    bad_scores = 0
    bad_rx = 0
    bad_sort = 0
    for key, revs in data.items():
        assert isinstance(key, str) and key, f"Invalid cache key: {key!r}"
        assert isinstance(revs, list), f"Expected list for key {key}"
        for r in revs:
            assert isinstance(r, dict)
            dt = str(r.get("date") or "")
            if dt and not _DATE_RE.match(dt):
                bad_dates += 1
            sc = r.get("score")
            if sc is not None:
                fv = float(sc)
                if not (1.0 <= fv <= 10.0):
                    bad_scores += 1
            rx = r.get("reactions")
            if rx is not None:
                if not isinstance(rx, dict):
                    bad_rx += 1
                else:
                    for b in _BUCKETS:
                        val = rx.get(b, 0)
                        if not isinstance(val, int) or val < 0:
                            bad_rx += 1
                    ov = rx.get("overall", 0)
                    if not isinstance(ov, int) or ov < 0:
                        bad_rx += 1
            if require_newest and r.get("sort") != "newest":
                bad_sort += 1
    assert bad_dates == 0, f"Found {bad_dates} malformed review dates"
    assert bad_scores == 0, f"Found {bad_scores} out-of-range review scores"
    assert bad_rx == 0, f"Found {bad_rx} malformed reaction payloads"
    if require_newest:
        assert bad_sort == 0, f"Found {bad_sort} non-newest reviews leaked into newest cache"


def test_jikan_reviews_supplement_gz_invariants() -> None:
    if not os.path.exists(SUPP_GZ):
        return
    data = _load_gz(SUPP_GZ)
    _check_reviews_dict(data, min_keys=2000)


def test_mal_reviews_newest_cache_gz_invariants() -> None:
    if not os.path.exists(NEWEST_GZ):
        return
    data = _load_gz(NEWEST_GZ)
    _check_reviews_dict(data, require_newest=True, min_keys=800)


def test_reading_mal_reviews_gz_invariants() -> None:
    if not os.path.exists(READING_GZ):
        return
    data = _load_gz(READING_GZ)
    _check_reviews_dict(data, min_keys=700)


def test_capped_supplement_keys_backed_by_newest_cache() -> None:
    if not (os.path.exists(SUPP_GZ) and os.path.exists(NEWEST_GZ)):
        return
    supp = _load_gz(SUPP_GZ)
    newest = _load_gz(NEWEST_GZ)
    capped = {k for k, v in supp.items() if isinstance(v, list) and len(v) == 20}
    missing = sorted(capped - set(newest.keys()))
    assert not missing, f"{len(missing)} capped (==20) supplement keys missing sort=newest backup: {missing[:10]}"


def test_compressed_historical_and_anilist_review_caches() -> None:
    for fn, min_k in (("historical_reviews_cache.json.gz", 100), ("anilist_reviews_supplement.json.gz", 1)):
        gz_p = os.path.join(BASE_DIR, "data", fn)
        raw_p = gz_p[:-3]
        assert os.path.exists(gz_p), f"Missing compressed archive: {fn}"
        assert not os.path.exists(raw_p), f"Duplicate uncompressed cache should be removed: {raw_p}"
        data = _load_gz(gz_p)
        assert isinstance(data, dict) and len(data) >= min_k
