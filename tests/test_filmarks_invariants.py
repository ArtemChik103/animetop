"""Deterministic data-integrity invariants for external platform caches (Filmarks, Bangumi, AniDB)."""

from __future__ import annotations

import json
import os
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_filmarks_cache_has_no_duplicate_urls():
    """Prevent OVA/Special/Cour-2 entries from sharing the same Filmarks TV URL."""
    path = os.path.join(BASE_DIR, "data", "filmarks_cache.json")
    assert os.path.exists(path), "data/filmarks_cache.json must exist"
    with open(path, encoding="utf-8") as f:
        cache = json.load(f)

    url_to_keys: dict[str, list[str]] = defaultdict(list)
    for key, val in cache.items():
        if not isinstance(val, dict):
            continue
        url = str(val.get("url") or "").strip().rstrip("/")
        if url:
            url_to_keys[url].append(str(key))

    dups = {u: ks for u, ks in url_to_keys.items() if len(ks) > 1}
    assert not dups, f"Duplicate Filmarks URLs detected ({len(dups)}): {list(dups.items())[:10]}"


def test_filmarks_cache_scores_and_votes_are_valid():
    """All matched Filmarks entries must have realistic 1.0..5.0 scores and non-negative integer votes."""
    path = os.path.join(BASE_DIR, "data", "filmarks_cache.json")
    with open(path, encoding="utf-8") as f:
        cache = json.load(f)

    bad = []
    for key, val in cache.items():
        if not isinstance(val, dict):
            continue
        sc = val.get("score")
        if sc is not None and float(sc) != 0.0 and not (1.0 <= float(sc) <= 5.0):
            bad.append((key, "score", sc))
        votes = val.get("votes")
        if votes is not None and (int(votes) < 0 or int(votes) > 5_000_000):
            bad.append((key, "votes", votes))
    assert not bad, f"Invalid Filmarks entries: {bad[:10]}"
