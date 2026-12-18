"""
Polite, resumable AniDB HTTP API fetcher using the registered client `animetop` (v1).
Maps MAL IDs -> AniDB IDs via Fribb/anime-lists and caches permanent/temporary ratings
into data/anidb_cache.json with a strict >= 2.4s delay per request.
Stops immediately on any AniDB ban/error code (500/555).
"""

from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import re
import sys
import time
import urllib.request
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(BASE_DIR, "data", "anidb_cache.json")
FRIBB_URL = "https://raw.githubusercontent.com/Fribb/anime-lists/master/anime-list-mini.json"
CLIENT_NAME = os.environ.get("ANIDB_CLIENT", "animetop")
CLIENT_VER = os.environ.get("ANIDB_CLIENT_VER", "1")
DELAY_SECONDS = 2.4


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def _save_cache(cache: Dict[str, Any]) -> None:
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CACHE_PATH)


def _load_mal_to_anidb() -> Dict[int, int]:
    req = urllib.request.Request(FRIBB_URL, headers={"User-Agent": "animetop/1.2"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    mapping: Dict[int, int] = {}
    for row in data:
        mid = row.get("mal_id")
        aid = row.get("anidb_id")
        if mid and aid:
            mapping[int(mid)] = int(aid)
    return mapping


def _collect_target_items() -> List[Dict[str, Any]]:
    """Prioritizes All-Time Top-100 first, then remaining active collection entries."""
    seen: set[str] = set()
    ordered: List[Dict[str, Any]] = []

    top_path = os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")
    for it in _load_json(top_path, []):
        mid = str(it.get("mal_id") or it.get("id") or "")
        if mid.isdigit() and mid not in seen:
            seen.add(mid)
            ordered.append({"mal_id": int(mid), "title": it.get("en") or it.get("title") or mid})

    for p in sorted(glob.glob(os.path.join(BASE_DIR, "public", "data", "collections", "*.json"))):
        if p.endswith("all_time_top100.json"):
            continue
        for it in _load_json(p, []):
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid.isdigit() and mid not in seen:
                seen.add(mid)
                ordered.append({"mal_id": int(mid), "title": it.get("en") or it.get("title") or mid})

    return ordered


def _parse_anidb_ratings(xml_text: str) -> Optional[Dict[str, Any]]:
    perm_m = re.search(r'<permanent\s+count="(\d+)">([0-9.]+)</permanent>', xml_text)
    temp_m = re.search(r'<temporary\s+count="(\d+)">([0-9.]+)</temporary>', xml_text)
    rev_m = re.search(r'<review\s+count="(\d+)">([0-9.]+)</review>', xml_text)
    title_m = re.search(r'<title\s+xml:lang="x-jat"\s+type="main">([^<]+)</title>', xml_text)

    if perm_m and int(perm_m.group(1)) >= 20:
        score = float(perm_m.group(2))
        votes = int(perm_m.group(1))
        kind = "permanent"
    elif temp_m and int(temp_m.group(1)) >= 20:
        score = float(temp_m.group(2))
        votes = int(temp_m.group(1))
        kind = "temporary"
    else:
        return None

    return {
        "score": round(score, 2),
        "votes": votes,
        "rating_kind": kind,
        "temporary_score": round(float(temp_m.group(2)), 2) if temp_m else None,
        "temporary_votes": int(temp_m.group(1)) if temp_m else 0,
        "review_score": round(float(rev_m.group(2)), 2) if rev_m else None,
        "review_votes": int(rev_m.group(1)) if rev_m else 0,
        "anidb_title": title_m.group(1) if title_m else "",
    }


def _fetch_one(aid: int) -> tuple[str, Optional[str]]:
    url = (
        f"http://api.anidb.net:9001/httpapi?request=anime"
        f"&client={CLIENT_NAME}&clientver={CLIENT_VER}&protover=1&aid={aid}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "animetop/1.2", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
        try:
            text = gzip.decompress(raw).decode("utf-8", errors="replace")
        except Exception:
            text = raw.decode("utf-8", errors="replace")
    err_m = re.search(r'<error\s+code="(\d+)">([^<]*)</error>', text)
    if err_m:
        return f"ERROR_{err_m.group(1)}", err_m.group(2)
    return "OK", text


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="Max new requests (0 = all missing)")
    parser.add_argument("--delay", type=float, default=DELAY_SECONDS, help="Min seconds between requests (>= 2.2)")
    args = parser.parse_args()
    delay = max(2.2, float(args.delay))

    cache: Dict[str, Any] = _load_json(CACHE_PATH, {})
    mapping = _load_mal_to_anidb()
    targets = _collect_target_items()
    print(f"Loaded {len(mapping)} MAL->AniDB mappings, {len(targets)} target titles, {len(cache)} already cached.")

    pending = [t for t in targets if str(t["mal_id"]) not in cache and t["mal_id"] in mapping]
    if args.limit > 0:
        pending = pending[: args.limit]
    print(f"Fetching {len(pending)} new AniDB entries (delay={delay:.1f}s)...")

    fetched_ok = 0
    for idx, t in enumerate(pending, 1):
        mid_s = str(t["mal_id"])
        aid = mapping[t["mal_id"]]
        t0 = time.monotonic()
        try:
            status, payload = _fetch_one(aid)
        except Exception as exc:
            print(f"  [{idx}/{len(pending)}] {t['title']} (aid={aid}): network err {exc}")
            time.sleep(delay * 2.0)
            continue

        if status.startswith("ERROR_"):
            code = status.split("_", 1)[1]
            print(f"  [{idx}/{len(pending)}] AniDB error {code}: {payload}")
            if code in ("500", "501", "503", "504", "555"):
                print("Aborting immediately to respect AniDB rate-limit/ban policy.")
                _save_cache(cache)
                sys.exit(2)
            cache[mid_s] = {"anidb_id": aid, "error": f"{code}:{payload}", "votes": 0, "score": 0.0}
        elif payload:
            parsed = _parse_anidb_ratings(payload)
            if parsed:
                cache[mid_s] = {"anidb_id": aid, **parsed}
                fetched_ok += 1
                print(f"  [{idx}/{len(pending)}] {t['title'][:38]:38s} aid={aid:5d} -> {parsed['score']:.2f} ({parsed['votes']} {parsed['rating_kind']})")
            else:
                cache[mid_s] = {"anidb_id": aid, "score": 0.0, "votes": 0, "rating_kind": "insufficient"}
                print(f"  [{idx}/{len(pending)}] {t['title'][:38]:38s} aid={aid:5d} -> insufficient votes")

        if idx % 10 == 0 or idx == len(pending):
            _save_cache(cache)

        elapsed = time.monotonic() - t0
        if idx < len(pending) and elapsed < delay:
            time.sleep(delay - elapsed)

    _save_cache(cache)
    valid = sum(1 for v in cache.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0 and int(v.get("votes") or 0) >= 20)
    print(f"Done! New valid: {fetched_ok}. Total valid AniDB entries cached: {valid}/{len(cache)}.")


if __name__ == "__main__":
    main()
