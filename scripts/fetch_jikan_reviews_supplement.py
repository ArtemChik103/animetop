"""
Optional polite supplement fetcher for Jikan v4 authored reviews (with username + score)
for classic titles missing reviewer baselines in full_aggregated_reviews.json.

Note: data/real_mal_reviews.parquet (135,203 rows) and data/historical_reviews_cache.json
(8,074 rows) do NOT include reviewer usernames upstream, so reviewer-mean-centering
only activates where usernames exist (full_aggregated_reviews.json + this optional file).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json")
TOP_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--delay", type=float, default=1.5)
    args = parser.parse_args()

    out: Dict[str, List[Dict[str, Any]]] = _load_json(OUT_PATH, {})
    items = _load_json(TOP_PATH, [])
    targets = [
        int(x["mal_id"])
        for x in items
        if x.get("mal_id")
        and int((x.get("bayesian_core") or {}).get("centered_reviews_count") or 0) == 0
        and str(x["mal_id"]) not in out
    ][: args.limit]

    print(f"Jikan supplement: {len(out)} cached, targeting {len(targets)} titles (delay={args.delay:.1f}s)...")
    ok = 0
    for idx, mid in enumerate(targets, 1):
        url = f"https://api.jikan.moe/v4/anime/{mid}/reviews?preliminary=false"
        req = urllib.request.Request(url, headers={"User-Agent": "AnimeTop/1.3 (+https://github.com/animetop)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                payload = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [{idx}/{len(targets)}] HTTP {he.code} — stopping politely.")
                break
            continue
        except Exception as exc:
            print(f"  [{idx}/{len(targets)}] mal_id={mid} unreachable ({exc}) — stopping.")
            break

        rows = []
        for rev in payload.get("data") or []:
            u = (rev.get("user") or {}).get("username")
            sc = rev.get("score")
            if u and sc is not None:
                rows.append({
                    "username": str(u),
                    "score": float(sc),
                    "date": str(rev.get("date") or "")[:10],
                    "helpful_count": int((rev.get("reactions") or {}).get("overall") or 0),
                    "text": str(rev.get("review") or "")[:500],
                    "source": "jikan_v4",
                })
        out[str(mid)] = rows
        ok += 1
        print(f"  [{idx}/{len(targets)}] mal_id={mid}: +{len(rows)} authored reviews")
        if idx < len(targets):
            time.sleep(max(1.0, float(args.delay)))

    if ok > 0:
        tmp = OUT_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        os.replace(tmp, OUT_PATH)
    print(f"Done! Updated {ok} titles in data/jikan_reviews_supplement.json")


if __name__ == "__main__":
    main()
