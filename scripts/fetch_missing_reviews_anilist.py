"""
Polite AniList GraphQL review fetcher targeting ONLY active catalog titles currently
missing `why_loved` / LLM-ABSA reviews (~50 titles).
Merges newly found real authored reviews into data/anilist_reviews_supplement.json
and updates data/rating_timeline_cache.json with any new dated reviews.
Zero synthetic text, strict rate-limit backoff.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
from typing import Any, Dict, List

import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
SUPP_PATH = os.path.join(BASE_DIR, "data", "anilist_reviews_supplement.json")
TIMELINE_PATH = os.path.join(BASE_DIR, "data", "rating_timeline_cache.json")
AL_URL = "https://graphql.anilist.co"
_SESSION = requests.Session()
_SESSION.headers.update({
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "AnimeTop/1.26 (+https://github.com/ArtemChik103/animetop)",
})
_LAST_REQ_TS = 0.0


def _gql(query: str, min_interval: float = 0.75) -> Dict[str, Any]:
    global _LAST_REQ_TS
    for attempt in range(4):
        if _LAST_REQ_TS > 0.0:
            rem = min_interval - (time.monotonic() - _LAST_REQ_TS)
            if rem > 0.0:
                time.sleep(rem)
        _LAST_REQ_TS = time.monotonic()
        try:
            r = _SESSION.post(AL_URL, json={"query": query}, timeout=25)
            if r.status_code == 429:
                wait_s = min(int(r.headers.get("Retry-After") or 20) + 2, 65)
                time.sleep(wait_s)
                continue
            if r.status_code >= 400:
                return {}
            return r.json()
        except Exception:
            if attempt >= 3:
                return {}
            time.sleep(2.0 + attempt * 2.0)
    return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--year-min", type=int, default=0)
    ap.add_argument("--year-max", type=int, default=9999)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch-size", type=int, default=10)
    args = ap.parse_args()

    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
    missing = [
        it for it in catalog
        if not it.get("why_loved")
        and (args.year_min <= int(it.get("year") or 0) <= args.year_max if str(it.get("year") or "").isdigit() else args.year_min == 0)
    ]
    missing.sort(key=lambda x: -float(x.get("members") or 0))
    if args.limit > 0:
        missing = missing[: args.limit]
    print(f"Found {len(missing)} active titles missing why_loved (years {args.year_min}-{args.year_max}). Querying AniList GraphQL reviews...")

    if os.path.exists(SUPP_PATH):
        supp = json.load(open(SUPP_PATH, encoding="utf-8"))
    elif os.path.exists(SUPP_PATH + ".gz"):
        import gzip

        with gzip.open(SUPP_PATH + ".gz", "rt", encoding="utf-8") as gf:
            supp = json.load(gf)
    else:
        supp = {}
    revs_by_mal: Dict[str, List[Dict[str, Any]]] = supp.setdefault("reviews_by_mal", {})
    author_means: Dict[str, float] = supp.setdefault("author_means", {})
    timeline: Dict[str, List[Dict[str, Any]]] = json.load(open(TIMELINE_PATH, encoding="utf-8")) if os.path.exists(TIMELINE_PATH) else {}

    added_titles = 0
    added_reviews = 0
    bs = max(1, min(15, int(args.batch_size)))
    for i in range(0, len(missing), bs):
        chunk = missing[i : i + bs]
        parts = []
        meta = []
        for idx, it in enumerate(chunk):
            mid = str(it.get("mal_id") or it.get("id"))
            aid_raw = int(it.get("id") or 0)
            if mid.isdigit() and int(mid) < 10_000_000:
                sel = f"idMal: {mid}"
            elif aid_raw >= 10_000_000:
                sel = f"id: {aid_raw - 10_000_000}"
            elif aid_raw > 0:
                sel = f"id: {aid_raw}"
            else:
                continue
            parts.append(
                f"m{idx}: Media({sel}, type: ANIME) {{ "
                f"id idMal reviews(perPage: 15, sort: RATING_DESC) {{ "
                f"nodes {{ score rating createdAt summary body user {{ id name statistics {{ anime {{ count meanScore }} }} }} }} }} }}"
            )
            meta.append((idx, mid, it.get("en")))
        if not parts:
            continue
        res = _gql("query { " + " ".join(parts) + " }")
        data = res.get("data") or {}
        for idx, mid, title in meta:
            media = data.get(f"m{idx}")
            if not isinstance(media, dict):
                continue
            nodes = ((media.get("reviews") or {}).get("nodes")) or []
            if not nodes:
                continue
            out_revs: List[Dict[str, Any]] = []
            yr_buckets: Dict[int, List[float]] = {}
            for nd in nodes:
                sc100 = nd.get("score")
                if sc100 is None:
                    continue
                sc10 = round(max(1.0, min(10.0, float(sc100) / 10.0)), 1)
                ts = nd.get("createdAt")
                dt_iso = ""
                if ts:
                    dt_obj = datetime.datetime.fromtimestamp(int(ts), tz=datetime.timezone.utc)
                    dt_iso = dt_obj.strftime("%Y-%m-%d")
                    yr_buckets.setdefault(dt_obj.year, []).append(sc10)
                text = str(nd.get("summary") or "").strip()
                body = str(nd.get("body") or "").strip()
                if len(body) > len(text):
                    text = body[:1200]
                if not text:
                    continue
                user = nd.get("user") or {}
                uname = str(user.get("name") or "").strip()
                if uname:
                    al_stats = ((user.get("statistics") or {}).get("anime")) or {}
                    cnt = int(al_stats.get("count") or 0)
                    ms = al_stats.get("meanScore")
                    if cnt >= 10 and ms:
                        author_means[f"al:{uname.lower()}"] = round(float(ms) / 10.0, 3)
                out_revs.append({
                    "username": f"al:{uname.lower()}" if uname else "",
                    "score": sc10,
                    "date": dt_iso,
                    "helpful_count": int(nd.get("rating") or 0),
                    "text": text,
                    "source": "anilist",
                })
            if out_revs:
                existing = revs_by_mal.get(mid) or []
                seen_sigs = {str(r.get("text") or "")[:50].lower() for r in existing}
                merged = list(existing)
                for r in out_revs:
                    sig = r["text"][:50].lower()
                    if sig not in seen_sigs:
                        seen_sigs.add(sig)
                        merged.append(r)
                        added_reviews += 1
                revs_by_mal[mid] = merged
                added_titles += 1
                if mid not in timeline and yr_buckets:
                    timeline[mid] = [
                        {"year": yr, "mean": round(sum(vs) / len(vs), 2), "count": len(vs)}
                        for yr, vs in sorted(yr_buckets.items())
                    ]
                print(f"  + {title[:40]:40s} (mid={mid}): {len(out_revs)} AniList reviews")

    supp["reviews_by_mal"] = revs_by_mal
    supp["author_means"] = author_means
    with open(SUPP_PATH, "w", encoding="utf-8") as f:
        json.dump(supp, f, ensure_ascii=False)
    with open(TIMELINE_PATH, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False)
    print(f"Done! New reviews: {added_reviews} across {added_titles} previously missing titles.")


if __name__ == "__main__":
    main()
