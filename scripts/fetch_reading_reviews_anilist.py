"""
Polite AniList GraphQL review fetcher for Reading Edition (type: MANGA).
Prioritizes the 175 anime-adapted sources first (enabling Source-vs-Anime aspect-level
ABSA comparison), then top-ranked non-adapted titles.

Writes resumable cache: data/reading_reviews_anilist.json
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
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "reading_reviews_anilist.json")
AL_URL = "https://graphql.anilist.co"
UA = "AnimeTop/1.20 (+https://github.com/ArtemChik103/animetop)"


def _build_query(al_ids: List[int]) -> str:
    blocks = [
        f'm{i}: Media(id: {aid}, type: MANGA) {{ id reviews(perPage: 12, sort: RATING_DESC) {{ '
        f'nodes {{ score rating createdAt summary body(asHtml: false) }} }} }}'
        for i, aid in enumerate(al_ids)
    ]
    return "query { " + " ".join(blocks) + " }"


def _gql(query: str) -> Dict[str, Any]:
    req = urllib.request.Request(
        AL_URL,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = int(he.headers.get("Retry-After") or 20)
                time.sleep(min(wait_s + 2, 65))
                continue
            if he.code == 404:
                return {}
            if attempt >= 3:
                raise
            time.sleep(2.0 + attempt * 2.0)
        except Exception:
            if attempt >= 3:
                raise
            time.sleep(2.0 + attempt * 2.0)
    return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=260)
    ap.add_argument("--adapted-only", action="store_true")
    args = ap.parse_args()

    items: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    cache: Dict[str, List[Dict[str, Any]]] = {}
    if os.path.exists(OUT_PATH):
        cache = json.load(open(OUT_PATH, encoding="utf-8"))
    elif os.path.exists(OUT_PATH + ".gz"):
        import gzip

        with gzip.open(OUT_PATH + ".gz", "rt", encoding="utf-8") as gf:
            cache = json.load(gf)

    ordered = sorted(
        (x for x in items if x.get("anilist_id")),
        key=lambda x: (0 if x.get("anime_adaptation") else 1, -float(x.get("cqi_rank") or x.get("cqi") or 0.0)),
    )
    if args.adapted_only:
        ordered = [x for x in ordered if x.get("anime_adaptation")]

    pending = [x for x in ordered if str(x["id"]) not in cache][: args.limit]
    print(f"Reading AniList reviews: cached={len(cache)}, targeting={len(pending)} (adapted first)...", flush=True)

    id_by_al = {int(x["anilist_id"]): x for x in pending}
    al_ids = [int(x["anilist_id"]) for x in pending]
    with_revs = 0
    total_revs = 0

    for i in range(0, len(al_ids), 4):
        batch = al_ids[i : i + 4]
        try:
            resp = _gql(_build_query(batch))
        except Exception as exc:
            print(f"  [WARN] batch {i // 4 + 1} failed: {exc}", flush=True)
            break
        data = resp.get("data") or {}
        for j, aid in enumerate(batch):
            it = id_by_al[aid]
            rid = str(it["id"])
            node = data.get(f"m{j}") or {}
            raw_nodes = ((node.get("reviews") or {}).get("nodes")) or []
            clean: List[Dict[str, Any]] = []
            for rv in raw_nodes:
                body = str(rv.get("body") or rv.get("summary") or "").strip()
                if not body:
                    continue
                ts = rv.get("createdAt")
                dt_s = datetime.datetime.fromtimestamp(int(ts), tz=datetime.timezone.utc).strftime("%Y-%m-%d") if ts else ""
                sc_raw = rv.get("score")
                sc_10 = round(float(sc_raw) / 10.0, 2) if sc_raw is not None and float(sc_raw) > 0 else None
                clean.append({
                    "score": sc_10,
                    "helpful_count": int(rv.get("rating") or 0),
                    "date": dt_s,
                    "text": body[:900],
                    "source": "anilist_manga",
                })
            cache[rid] = clean
            if clean:
                with_revs += 1
                total_revs += len(clean)
        if (i // 4 + 1) % 10 == 0 or i + 4 >= len(al_ids):
            import gzip

            with gzip.open(OUT_PATH + ".gz.tmp", "wt", encoding="utf-8", compresslevel=6) as f:
                json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(OUT_PATH + ".gz.tmp", OUT_PATH + ".gz")
            print(f"  Progress {min(i + 4, len(al_ids))}/{len(al_ids)}: with_reviews={with_revs}, +{total_revs} reviews", flush=True)
        time.sleep(0.8)

    import gzip

    with gzip.open(OUT_PATH + ".gz.tmp", "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT_PATH + ".gz.tmp", OUT_PATH + ".gz")
    print(f"[OK] Reading reviews saved -> {OUT_PATH}.gz (keys={len(cache)}, +{total_revs} reviews across {with_revs} titles)", flush=True)


if __name__ == "__main__":
    main()
