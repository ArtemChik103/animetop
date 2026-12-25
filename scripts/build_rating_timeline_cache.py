"""
Builds data/rating_timeline_cache.json ('Time Machine') from real timestamped reviews:
- data/real_mal_reviews.parquet (135,203 rows, 2006-2026)
- data/full_aggregated_reviews.json (22,417 rows)

Outputs per mal_id:
  [{"year": 2008, "mean": 9.12, "count": 14}, ...]
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET_PATH = os.path.join(BASE_DIR, "data", "real_mal_reviews.parquet")
AGG_PATH = os.path.join(BASE_DIR, "data", "full_aggregated_reviews.json")
SUPP_PATH = os.path.join(BASE_DIR, "data", "anilist_reviews_supplement.json")
JIKAN_SUPP_PATH = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "rating_timeline_cache.json")


def main() -> None:
    buckets: Dict[str, Dict[int, List[float]]] = defaultdict(lambda: defaultdict(list))
    seen_sigs: Dict[str, set[str]] = defaultdict(set)

    # 1. Load historical parquet reviews
    if os.path.exists(PARQUET_PATH):
        import pyarrow.parquet as pq

        tbl = pq.read_table(PARQUET_PATH, columns=["work_id", "rating", "post_time", "text"])
        work_ids = tbl["work_id"].to_pylist()
        ratings = tbl["rating"].to_pylist()
        times = tbl["post_time"].to_pylist()
        texts = tbl["text"].to_pylist()
        for wid, rt, pt, tx in zip(work_ids, ratings, times, texts, strict=False):
            if wid is None or rt is None or pt is None:
                continue
            fv = float(rt)
            if not (1.0 <= fv <= 10.0):
                continue
            yr = int(getattr(pt, "year", 0) or 0)
            if not (2004 <= yr <= 2027):
                continue
            mid = str(int(wid))
            sig = str(tx or "")[:50].lower().strip()
            if sig:
                if sig in seen_sigs[mid]:
                    continue
                seen_sigs[mid].add(sig)
            buckets[mid][yr].append(fv)

    # 2. Merge aggregated reviews (2020-2026+)
    agg = None
    if os.path.exists(AGG_PATH):
        with open(AGG_PATH, encoding="utf-8") as f:
            agg = json.load(f)
    elif os.path.exists(AGG_PATH + ".gz"):
        import gzip

        with gzip.open(AGG_PATH + ".gz", "rt", encoding="utf-8") as gf:
            agg = json.load(gf)
    if agg is not None:
        for ent in agg:
            mid = str(ent.get("mal_id") or ent.get("id") or "")
            if not mid.isdigit():
                continue
            for r in ent.get("reviews") or []:
                sc = r.get("score") if r.get("score") is not None else r.get("rating")
                dt_s = str(r.get("date") or "")[:4]
                if sc is None or not dt_s.isdigit():
                    continue
                yr = int(dt_s)
                if not (2004 <= yr <= 2027):
                    continue
                fv = float(sc)
                if not (1.0 <= fv <= 10.0):
                    continue
                sig = str(r.get("text") or "")[:50].lower().strip()
                if sig:
                    if sig in seen_sigs[mid]:
                        continue
                    seen_sigs[mid].add(sig)
                buckets[mid][yr].append(fv)

    # 3. Merge real dated AniList supplement reviews (deduplicated by prefix)
    if os.path.exists(SUPP_PATH):
        with open(SUPP_PATH, encoding="utf-8") as sf:
            supp = json.load(sf)
        for mid, revs in (supp.get("reviews_by_mal") or {}).items():
            mid_s = str(mid)
            if not mid_s.isdigit():
                continue
            for r in revs or []:
                sc = r.get("score") if r.get("score") is not None else r.get("rating")
                dt_s = str(r.get("date") or "")[:4]
                if sc is None or not dt_s.isdigit():
                    continue
                yr = int(dt_s)
                if not (2004 <= yr <= 2027):
                    continue
                fv = float(sc)
                if not (1.0 <= fv <= 10.0):
                    continue
                sig = str(r.get("text") or "")[:50].lower().strip()
                if sig:
                    if sig in seen_sigs[mid_s]:
                        continue
                    seen_sigs[mid_s].add(sig)
                buckets[mid_s][yr].append(fv)

    # 4. Merge real dated Jikan v4 MAL supplement reviews (deduplicated by prefix)
    if os.path.exists(JIKAN_SUPP_PATH):
        with open(JIKAN_SUPP_PATH, encoding="utf-8") as jf:
            j_supp = json.load(jf)
        if isinstance(j_supp, dict):
            for mid, revs in j_supp.items():
                mid_s = str(mid)
                if not mid_s.isdigit():
                    continue
                for r in revs or []:
                    sc = r.get("score") if r.get("score") is not None else r.get("rating")
                    dt_s = str(r.get("date") or "")[:4]
                    if sc is None or not dt_s.isdigit():
                        continue
                    yr = int(dt_s)
                    if not (2004 <= yr <= 2027):
                        continue
                    fv = float(sc)
                    if not (1.0 <= fv <= 10.0):
                        continue
                    sig = str(r.get("text") or "")[:50].lower().strip()
                    if sig:
                        if sig in seen_sigs[mid_s]:
                            continue
                        seen_sigs[mid_s].add(sig)
                    buckets[mid_s][yr].append(fv)

    out: Dict[str, List[Dict[str, Any]]] = {}
    for mid, yr_map in buckets.items():
        series = [
            {
                "year": yr,
                "mean": round(sum(vals) / float(len(vals)), 2),
                "count": len(vals),
            }
            for yr, vals in sorted(yr_map.items())
            if len(vals) >= 1
        ]
        if series:
            out[mid] = series

    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)

    multi_year = sum(1 for s in out.values() if len(s) >= 2)
    print(f"Wrote rating_timeline_cache.json: {len(out)} titles ({multi_year} with >=2 years), {os.path.getsize(OUT_PATH)/1024:.1f} KB")


if __name__ == "__main__":
    main()
