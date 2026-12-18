"""Fetch and cache real AniList metadata (stats, score histograms, relations, dates) for all candidate pools."""

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Set

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES_DIR = os.path.join(BASE_DIR, "data", "candidates")
CACHE_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
ANILIST_API = "https://graphql.anilist.co"

ACTIVE_CANDIDATE_FILES = [
    "candidates_all_time.json",
    "candidates_2026_winter.json",
    "candidates_2026_spring.json",
    "candidates_2026_summer.json",
    "candidates_2026_fall.json",
    "candidates_2026_year.json",
    "candidates_2025_year.json",
    "candidates_2024_year.json",
    "candidates_2023_year.json",
    "candidates_2022_year.json",
    "candidates_2021_year.json",
    "candidates_2020_year.json",
]

BATCH_QUERY = """
query ($ids: [Int], $page: Int) {
  Page(page: $page, perPage: 50) {
    media(id_in: $ids, type: ANIME) {
      id
      idMal
      title { romaji english native }
      format
      status
      episodes
      season
      seasonYear
      startDate { year month day }
      endDate { year month day }
      averageScore
      meanScore
      popularity
      favourites
      countryOfOrigin
      stats {
        scoreDistribution { score amount }
        statusDistribution { status amount }
      }
      relations {
        edges {
          relationType
          node {
            id
            idMal
            type
            format
            popularity
            episodes
            startDate { year month day }
            title { english romaji }
          }
        }
      }
    }
  }
}
"""


def fetch_batch(ids: List[int]) -> List[Dict[str, Any]]:
    payload = json.dumps({"query": BATCH_QUERY, "variables": {"ids": ids, "page": 1}}).encode("utf-8")
    req = urllib.request.Request(
        ANILIST_API,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "AnimeTop/2.0 (Honest Empirical Audit)",
        },
    )
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    return data.get("data", {}).get("Page", {}).get("media", []) or []
        except urllib.error.HTTPError as e:
            if e.code == 429:
                retry_after = int(e.headers.get("Retry-After", 60))
                print(f"[429] Rate limited, sleeping {retry_after + 2}s...", flush=True)
                time.sleep(retry_after + 2)
            else:
                print(f"[HTTP {e.code}] attempt {attempt + 1}", flush=True)
                time.sleep(2.0 + attempt * 2.0)
        except Exception as e:
            print(f"[ERR] {e} attempt {attempt + 1}", flush=True)
            time.sleep(2.0 + attempt * 2.0)
    return []


def compact_media(m: Dict[str, Any]) -> Dict[str, Any]:
    stats = m.get("stats") or {}
    score_dist = {
        int(row["score"]): int(row["amount"])
        for row in (stats.get("scoreDistribution") or [])
        if row.get("score") is not None and row.get("amount") is not None
    }
    status_dist = {
        str(row["status"]): int(row["amount"])
        for row in (stats.get("statusDistribution") or [])
        if row.get("status") is not None and row.get("amount") is not None
    }
    relations = []
    for edge in (m.get("relations") or {}).get("edges") or []:
        node = edge.get("node") or {}
        if node.get("type") != "ANIME":
            continue
        relations.append({
            "relationType": edge.get("relationType"),
            "id": node.get("id"),
            "idMal": node.get("idMal"),
            "format": node.get("format"),
            "popularity": node.get("popularity"),
            "episodes": node.get("episodes"),
            "startDate": node.get("startDate"),
            "title": (node.get("title") or {}).get("english") or (node.get("title") or {}).get("romaji") or "",
        })
    return {
        "id": m.get("id"),
        "idMal": m.get("idMal"),
        "title": (m.get("title") or {}).get("english") or (m.get("title") or {}).get("romaji") or "",
        "format": m.get("format"),
        "status": m.get("status"),
        "episodes": m.get("episodes"),
        "season": m.get("season"),
        "seasonYear": m.get("seasonYear"),
        "startDate": m.get("startDate"),
        "endDate": m.get("endDate"),
        "averageScore": m.get("averageScore"),
        "meanScore": m.get("meanScore"),
        "popularity": m.get("popularity"),
        "favourites": m.get("favourites"),
        "countryOfOrigin": m.get("countryOfOrigin"),
        "scoreDistribution": score_dist,
        "statusDistribution": status_dist,
        "relations": relations,
    }


def main() -> None:
    cache: Dict[str, Any] = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            cache = json.load(f)
        print(f"Loaded existing cache with {len(cache)} entries", flush=True)

    needed_ids: Set[int] = set()
    for fn in ACTIVE_CANDIDATE_FILES:
        path = os.path.join(CANDIDATES_DIR, fn)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            for item in json.load(f):
                al_id = item.get("anilist_id")
                if al_id:
                    needed_ids.add(int(al_id))

    # Close full PREQUEL/PARENT ancestor graph iteratively (unlimited hops with visited guard)
    hop = 0
    while True:
        new_rel_ids: Set[int] = set()
        for entry in cache.values():
            if not isinstance(entry, dict):
                continue
            for rel in entry.get("relations") or []:
                if rel.get("relationType") in ("PREQUEL", "PARENT") and rel.get("id"):
                    if str(rel["id"]) not in cache:
                        new_rel_ids.add(int(rel["id"]))
        needed_ids.update(new_rel_ids)

        missing = sorted(i for i in needed_ids if str(i) not in cache)
        if not missing:
            print(f"Hop {hop}: all {len(needed_ids)} IDs and PREQUEL/PARENT ancestors cached.", flush=True)
            break
        print(f"Hop {hop}: fetching {len(missing)} AniList entries...", flush=True)
        for idx in range(0, len(missing), 50):
            chunk = missing[idx : idx + 50]
            media_list = fetch_batch(chunk)
            for m in media_list:
                if m and m.get("id"):
                    cache[str(m["id"])] = compact_media(m)
            returned_ids = {int(m["id"]) for m in media_list if m and m.get("id")}
            for req_id in chunk:
                if req_id not in returned_ids and str(req_id) not in cache:
                    cache[str(req_id)] = None
            if (idx // 50) % 10 == 9:
                with open(CACHE_PATH, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False)
                print(f"  checkpointed {len(cache)} entries...", flush=True)
            time.sleep(0.75)

        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        hop += 1

    valid_count = sum(1 for v in cache.values() if isinstance(v, dict))
    print(f"Done! Cached {valid_count} valid AniList entries at {CACHE_PATH}", flush=True)


if __name__ == "__main__":
    main()
