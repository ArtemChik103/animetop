"""
Polite AniList GraphQL author/artist fetcher for Reading Edition (type: MANGA).
Caches per-title staff (Story, Art, Original Creator) in data/reading_authors_cache.json
and emits public/data/reading_creators_report.json aggregating creators with >=2 titles
(or linked anime adaptations + mean Adaptation Delta).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from collections import defaultdict
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_authors_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_creators_report.json")
UA = "AnimeTop/1.26 (+https://github.com/ArtemChik103/animetop)"

QUERY = """
query ($ids: [Int]) {
  Page(page: 1, perPage: 50) {
    media(id_in: $ids, type: MANGA) {
      id
      staff(perPage: 8, sort: RELEVANCE) {
        edges {
          role
          node { id name { full } }
        }
      }
    }
  }
}
"""

_KEEP_ROLES = ("story", "art", "original creator", "author", "writer", "illustration")


def _clean_role(raw: str) -> str:
    low = raw.lower()
    if "story" in low and "art" in low:
        return "Story & Art"
    if "story" in low or "author" in low or "writer" in low or "original" in low:
        return "Story"
    if "art" in low or "illust" in low:
        return "Art"
    return raw.strip()


def _fetch_batch(ids: List[int]) -> Dict[str, List[Dict[str, str]]]:
    payload = json.dumps({"query": QUERY, "variables": {"ids": ids}}).encode("utf-8")
    req = urllib.request.Request(
        "https://graphql.anilist.co",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        rows = (((json.loads(r.read().decode("utf-8")).get("data") or {}).get("Page") or {}).get("media")) or []
    out: Dict[str, List[Dict[str, str]]] = {}
    for m in rows:
        aid = str(m.get("id") or "")
        if not aid:
            continue
        seen: set[str] = set()
        staff_list: List[Dict[str, str]] = []
        for edge in ((m.get("staff") or {}).get("edges")) or []:
            role = str(edge.get("role") or "")
            if not any(k in role.lower() for k in _KEEP_ROLES):
                continue
            name = str(((edge.get("node") or {}).get("name") or {}).get("full") or "").strip()
            if name and name not in seen:
                seen.add(name)
                staff_list.append({"name": name, "role": _clean_role(role)})
        out[aid] = staff_list
    return out


def build_report(reading: List[Dict[str, Any]], cache: Dict[str, List[Dict[str, str]]]) -> Dict[str, Any]:
    by_creator: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    roles_seen: Dict[str, set[str]] = defaultdict(set)
    for it in reading:
        aid = str(it.get("anilist_id") or it.get("id") or "")
        entries = cache.get(aid) or []
        if not entries:
            continue
        ad = it.get("anime_adaptation")
        for st in entries:
            nm = st["name"]
            roles_seen[nm].add(st["role"])
            by_creator[nm].append({
                "id": str(it["id"]),
                "en": str(it.get("en") or ""),
                "ru": str(it.get("ru") or ""),
                "cat": str(it.get("reading_category") or ""),
                "cqi_rank": round(float(it.get("cqi_rank") or 0), 3),
                "year": it.get("year"),
                "anime_mal_id": str(ad["mal_id"]) if isinstance(ad, dict) and ad.get("mal_id") else None,
                "adaptation_delta": round(float(it["adaptation_delta"]), 3) if it.get("adaptation_delta") is not None else None,
            })

    creators: List[Dict[str, Any]] = []
    for nm, works in by_creator.items():
        works_sorted = sorted(works, key=lambda w: -w["cqi_rank"])
        avg_cqi = sum(w["cqi_rank"] for w in works_sorted) / len(works_sorted)
        deltas = [w["adaptation_delta"] for w in works_sorted if w["adaptation_delta"] is not None]
        if len(works_sorted) >= 2 or (deltas and works_sorted[0]["cqi_rank"] >= 8.4):
            creators.append({
                "name": nm,
                "roles": sorted(roles_seen[nm]),
                "works_count": len(works_sorted),
                "avg_cqi": round(avg_cqi, 3),
                "adapted_count": len(deltas),
                "mean_adaptation_delta": round(sum(deltas) / len(deltas), 3) if deltas else None,
                "works": works_sorted[:8],
            })
    creators.sort(key=lambda c: (-c["works_count"], -c["avg_cqi"]))
    return {
        "total_reading_titles": len(reading),
        "titles_with_authors": sum(1 for it in reading if cache.get(str(it.get("anilist_id") or it.get("id") or ""))),
        "creators_indexed": len(creators),
        "creators_2plus": sum(1 for c in creators if c["works_count"] >= 2),
        "creators": creators[:200],
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-fetch", action="store_true")
    ap.add_argument("--delay", type=float, default=1.0)
    args = ap.parse_args()

    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    cache: Dict[str, List[Dict[str, str]]] = json.load(open(CACHE_PATH, encoding="utf-8")) if os.path.exists(CACHE_PATH) else {}

    if not args.skip_fetch:
        todo = sorted({
            int(it["anilist_id"])
            for it in reading
            if it.get("anilist_id") and str(it["anilist_id"]) not in cache
        })
        print(f"Reading authors cache: {len(cache)} cached, {len(todo)} pending AniList IDs")
        for i in range(0, len(todo), 40):
            chunk = todo[i : i + 40]
            try:
                res = _fetch_batch(chunk)
                for aid_int in chunk:
                    cache[str(aid_int)] = res.get(str(aid_int), [])
                print(f"  Batch {i // 40 + 1}/{(len(todo) + 39) // 40}: got {len(res)}/{len(chunk)}")
            except Exception as exc:
                print(f"  [WARN] AniList batch {i} failed: {exc} — stopping politely.")
                break
            time.sleep(args.delay)
        tmp = CACHE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, CACHE_PATH)

    report = build_report(reading, cache)
    tmp_r = OUT_PATH + ".tmp"
    with open(tmp_r, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(tmp_r, OUT_PATH)
    print(f"[OK] Reading creators report: {report['titles_with_authors']}/{report['total_reading_titles']} titled, {report['creators_indexed']} creators ({report['creators_2plus']} with >=2 works) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
