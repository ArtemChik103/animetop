"""
Polite direct fetcher for MAL `sort=newest` reviews strictly on the capped (==20)
Reading Edition titles in `data/reading_mal_reviews.json.gz`.
Reuses verified parser, honest User-Agent, and stop-on-403/429/503/challenge guards
from `fetch_mal_manga_reviews_direct.py`. Writes `data/reading_mal_reviews_newest.json.gz`.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

from fetch_mal_manga_reviews_direct import fetch_manga_reviews  # noqa: E402
from fetch_mal_reviews_direct import USER_AGENT, _sleep_polite  # noqa: E402

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
SUG_GZ = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json.gz")
OUT_GZ = os.path.join(BASE_DIR, "data", "reading_mal_reviews_newest.json.gz")


def _save_gz(data: Dict[str, List[Dict[str, Any]]]) -> None:
    tmp = OUT_GZ + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as gf:
        json.dump(data, gf, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_GZ)


def main() -> None:
    import requests

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    items = json.load(open(READING_PATH, encoding="utf-8"))
    by_id = {str(x["id"]): x for x in items}
    sug: Dict[str, List[Dict[str, Any]]] = json.load(gzip.open(SUG_GZ, "rt", encoding="utf-8"))
    out: Dict[str, List[Dict[str, Any]]] = {}
    if os.path.exists(OUT_GZ):
        out = json.load(gzip.open(OUT_GZ, "rt", encoding="utf-8"))

    targets = [
        (rid, int(by_id[rid]["mal_id"]), str(by_id[rid].get("en") or rid))
        for rid, revs in sug.items()
        if isinstance(revs, list)
        and len(revs) == 20
        and rid not in out
        and rid in by_id
        and str(by_id[rid].get("mal_id") or "").isdigit()
    ]
    print(f"Reading MAL sort=newest fetch: cached={len(out)}, targeting {len(targets)} capped (==20) titles...", flush=True)
    if not targets:
        return

    sess = requests.Session()
    sess.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"})
    fetched = 0
    for idx, (rid, mid, en) in enumerate(targets, 1):
        rows, status = fetch_manga_reviews(sess, mid, pages=1, sort="newest", delay=1.0, jitter=0.35)
        if status in ("stop_blocked", "stop_challenge"):
            print(f"  Stopping cleanly ({status}) at {idx}/{len(targets)}; saving {len(out)} entries.", flush=True)
            break
        if status == "ok":
            out[rid] = rows
            fetched += 1
        if idx % 20 == 0 or idx == len(targets):
            _save_gz(out)
            print(f"  [{idx}/{len(targets)}] fetched={fetched} (last: {en[:32]} -> {len(rows)})", flush=True)
        if idx < len(targets):
            _sleep_polite(1.0, 0.35)
    _save_gz(out)
    print(f"[OK] Saved {len(out)} Reading sort=newest entries (+{fetched}) -> {OUT_GZ}", flush=True)


if __name__ == "__main__":
    main()
