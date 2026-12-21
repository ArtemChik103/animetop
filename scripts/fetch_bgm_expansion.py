"""
Strict, single-threaded Bangumi backfill with 7s timeouts and wall-clock budget.
Reuses _score_candidate() from fetch_bangumi_cache.py so sequels/seasons never mismatch.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import expand_catalog_pool as exp
import fetch_bangumi_cache as fbc

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BGM_PATH = os.path.join(BASE_DIR, "data", "bangumi_cache.json")
AL_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
AT_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")
URL = "https://api.bgm.tv/v0/search/subjects?limit=8"


def _search(keyword: str, air_date_range: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    if not keyword or len(keyword.strip()) < 2:
        return []
    payload: Dict[str, Any] = {"keyword": keyword, "sort": "heat", "filter": {"type": [2]}}
    if air_date_range:
        payload["filter"]["air_date"] = air_date_range
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "AnimeTop/1.6 (+https://github.com/ArtemChik103/animetop)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=7) as r:
            return (json.loads(r.read().decode("utf-8")).get("data")) or []
    except urllib.error.HTTPError as he:
        if he.code == 429:
            time.sleep(3.0)
        return []
    except Exception:
        return []


def _save(cache: Dict[str, Any]) -> None:
    tmp = BGM_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, BGM_PATH)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-sec", type=int, default=90)
    ap.add_argument("--limit", type=int, default=200)
    args = ap.parse_args()

    cache = json.load(open(BGM_PATH, encoding="utf-8")) if os.path.exists(BGM_PATH) else {}
    al_cache = json.load(open(AL_PATH, encoding="utf-8")) if os.path.exists(AL_PATH) else {}
    at = json.load(open(AT_PATH, encoding="utf-8"))

    targets: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for it in at:
        mid = str(it.get("mal_id") or "")
        if mid.isdigit() and mid not in cache and mid not in seen:
            seen.add(mid)
            aid = str(it.get("anilist_id") or it.get("id") or "")
            targets.append({"mal_id": mid, "en": str(it.get("en") or ""), "jp": str(it.get("jp") or ""), "aid": aid})

    for c in exp.collect_expansion_candidates(limit=args.limit):
        mid = str(c["mal_id"])
        if mid not in cache and mid not in seen:
            seen.add(mid)
            aid = str(c.get("anilist_id") or "")
            ae = al_cache.get(aid) or {}
            _t = ae.get("title") if isinstance(ae, dict) else None
            jp = str(_t.get("native") or "") if isinstance(_t, dict) else ""
            targets.append({"mal_id": mid, "en": str(c["en"]), "jp": jp, "aid": aid})

    t0 = time.monotonic()
    added = 0
    for idx, t in enumerate(targets, 1):
        if time.monotonic() - t0 >= args.budget_sec:
            print(f"Budget {args.budget_sec}s reached at {idx}/{len(targets)}.")
            break
        ae = al_cache.get(t["aid"]) or {}
        sd = (ae.get("startDate") or {}) if isinstance(ae, dict) else {}
        al_date = None
        air_range = None
        if sd.get("year"):
            y = int(sd["year"])
            m = int(sd.get("month") or 1)
            d = int(sd.get("day") or 1)
            try:
                al_date = datetime.date(y, m, d)
            except Exception:
                al_date = datetime.date(y, 1, 1)
            air_range = [f">={y - 1}-01-01", f"<={y + 1}-12-31"]
        al_fmt = str(ae.get("format") or "") if isinstance(ae, dict) else ""

        q = t["jp"] or t["en"]
        cands = _search(q, air_range)
        if not cands and t["jp"] and t["en"]:
            cands = _search(t["en"], air_range)

        best_cand = None
        best_sc = -1e9
        for cand in cands:
            sc = fbc._score_candidate(cand, t["en"], t["jp"], al_date, al_fmt)
            if sc > best_sc:
                best_sc = sc
                best_cand = cand
        # Strict threshold matching fetch_bangumi_cache.py quality bar
        if best_cand is not None and best_sc >= 3.0:
            rt = best_cand.get("rating") or {}
            score = float(rt.get("score") or 0.0)
            votes = int(rt.get("total") or 0)
            if 1.0 <= score <= 10.0 and votes >= 20:
                cache[t["mal_id"]] = {
                    "score": round(score, 2),
                    "votes": votes,
                    "bgm_id": best_cand.get("id"),
                    "name": best_cand.get("name"),
                }
                added += 1
        if idx % 20 == 0:
            _save(cache)
            print(f"  Progress {idx}/{len(targets)}: +{added} strictly matched Bangumi scores")
        time.sleep(0.35)

    _save(cache)
    print(f"Done! Added +{added} strictly matched Bangumi entries (total cached: {len(cache)}) in {time.monotonic() - t0:.1f}s")


if __name__ == "__main__":
    main()
