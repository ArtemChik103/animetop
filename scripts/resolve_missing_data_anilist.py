"""
Fetches authentic 2026 seasonal anime catalogs and resolves all missing posters
via AniList GraphQL (https://graphql.anilist.co).
Saves:
- data/anilist_2026_seasons.json
- data/posters_cache.json (updated with all missing titles)
- data/posters_by_id.json (str(mal_id) -> coverImage.large)
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CAND_DIR = os.path.join(DATA_DIR, "candidates")
COLL_DIR = os.path.join(DATA_DIR, "collections")
POSTERS_CACHE_PATH = os.path.join(DATA_DIR, "posters_cache.json")
POSTERS_BY_ID_PATH = os.path.join(DATA_DIR, "posters_by_id.json")
ANILIST_2026_PATH = os.path.join(DATA_DIR, "anilist_2026_seasons.json")

URL = "https://graphql.anilist.co"


def post_graphql(query: str, variables: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    payload: Dict[str, Any] = {"query": query}
    if variables:
        payload["variables"] = variables
    data = json.dumps(payload).encode("utf-8")
    for attempt in range(4):
        req = urllib.request.Request(
            URL,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AnimeTopVerifier/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", 15))
                print(f"  Rate limited (429), sleeping {wait}s...")
                time.sleep(wait)
            else:
                print(f"  HTTP error {e.code} on attempt {attempt+1}")
                time.sleep(2)
        except Exception as e:
            print(f"  Network error on attempt {attempt+1}: {e}")
            time.sleep(2)
    return None


def fetch_2026_seasons() -> Dict[str, List[Dict[str, Any]]]:
    query = """
    query ($season: MediaSeason, $year: Int, $page: Int) {
      Page(page: $page, perPage: 50) {
        pageInfo { hasNextPage }
        media(season: $season, seasonYear: $year, type: ANIME, sort: POPULARITY_DESC, isAdult: false) {
          id
          idMal
          title { english romaji native }
          averageScore
          meanScore
          popularity
          episodes
          status
          format
          genres
          countryOfOrigin
          coverImage { large extraLarge }
          studios(isMain: true) { nodes { name } }
          startDate { year month day }
          season
          seasonYear
        }
      }
    }
    """
    result: Dict[str, List[Dict[str, Any]]] = {}
    for s in ["WINTER", "SPRING", "SUMMER", "FALL"]:
        s_lower = s.lower()
        items = []
        for page in [1, 2, 3]:
            res = post_graphql(query, {"season": s, "year": 2026, "page": page})
            if not res or "data" not in res or not res["data"].get("Page"):
                break
            page_data = res["data"]["Page"]
            media = page_data.get("media", [])
            items.extend(media)
            print(f"  Fetched 2026 {s} page {page}: {len(media)} items")
            time.sleep(0.8)
            if not page_data.get("pageInfo", {}).get("hasNextPage"):
                break
        result[s_lower] = items

    # Also fetch 2026 CN Donghua across the year so every season has rich Donghua pool
    cn_query = """
    query ($page: Int) {
      Page(page: $page, perPage: 50) {
        pageInfo { hasNextPage }
        media(seasonYear: 2026, countryOfOrigin: CN, type: ANIME, sort: POPULARITY_DESC, isAdult: false) {
          id
          idMal
          title { english romaji native }
          averageScore
          meanScore
          popularity
          episodes
          status
          format
          genres
          countryOfOrigin
          coverImage { large extraLarge }
          studios(isMain: true) { nodes { name } }
          startDate { year month day }
          season
          seasonYear
        }
      }
    }
    """
    cn_items = []
    for page in [1, 2]:
        res = post_graphql(cn_query, {"page": page})
        if res and res.get("data", {}).get("Page"):
            m = res["data"]["Page"].get("media", [])
            cn_items.extend(m)
            print(f"  Fetched 2026 CN Donghua page {page}: {len(m)} items")
            time.sleep(0.8)
            if not res["data"]["Page"].get("pageInfo", {}).get("hasNextPage"):
                break
    result["cn_2026"] = cn_items

    with open(ANILIST_2026_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"Saved {ANILIST_2026_PATH}")
    return result


def resolve_missing_posters(anilist_seasons: Dict[str, List[Dict[str, Any]]]):
    posters_cache: Dict[str, str] = {}
    if os.path.exists(POSTERS_CACHE_PATH):
        with open(POSTERS_CACHE_PATH, encoding="utf-8") as f:
            posters_cache = json.load(f)

    posters_by_id: Dict[str, str] = {}
    if os.path.exists(POSTERS_BY_ID_PATH):
        with open(POSTERS_BY_ID_PATH, encoding="utf-8") as f:
            posters_by_id = json.load(f)

    # Seed from fetched AniList 2026 seasons
    for s_items in anilist_seasons.values():
        for m in s_items:
            cover = (m.get("coverImage") or {}).get("large") or (m.get("coverImage") or {}).get("extraLarge")
            if not cover:
                continue
            mid = m.get("idMal")
            if mid:
                posters_by_id[str(mid)] = cover
            for k in [m["title"].get("english"), m["title"].get("romaji"), m["title"].get("native")]:
                if k:
                    posters_cache[k] = cover

    # Scan all collections and candidates for items with missing or frieren-fallback posters
    local_posters_dir = os.path.join(BASE_DIR, "public", "posters")
    local_posters = set(os.listdir(local_posters_dir)) if os.path.exists(local_posters_dir) else set()

    needed_by_id: Dict[int, str] = {}
    needed_by_title: List[str] = []

    def check_items(items: List[Dict[str, Any]]):
        for it in items:
            en = (it.get("en") or "").strip()
            mid = it.get("mal_id") or it.get("id")
            poster = it.get("poster") or ""
            is_frieren_item = "frieren" in en.lower()
            has_local = mid and f"{mid}.jpg" in local_posters
            has_by_id = mid and str(mid) in posters_by_id
            has_cache = en in posters_cache and posters_cache[en] and ("1015/138075" not in posters_cache[en] or is_frieren_item)
            has_valid_poster = (
                poster
                and ("1015/138075" not in poster or is_frieren_item)
                and "/cover/" not in poster
                and (not poster.startswith("/posters/") or poster.replace("/posters/", "") in local_posters)
            )
            if has_local or has_by_id or has_cache or has_valid_poster:
                continue
            if mid and isinstance(mid, int) and mid < 1000000:
                needed_by_id[mid] = en
            elif en:
                needed_by_title.append(en)

    for folder in [COLL_DIR, CAND_DIR]:
        if not os.path.exists(folder):
            continue
        for fn in os.listdir(folder):
            if fn.endswith(".json"):
                with open(os.path.join(folder, fn), encoding="utf-8") as f:
                    check_items(json.load(f))

    # Also clean any accidental 1015/138075 from non-Frieren keys in posters_cache
    for k in list(posters_cache.keys()):
        if "1015/138075" in (posters_cache[k] or "") and "frieren" not in k.lower():
            del posters_cache[k]

    print(f"Need poster resolution: {len(needed_by_id)} by idMal, {len(set(needed_by_title))} by title.")

    # 1. Batch query by idMal_in (50 per request)
    id_list = list(needed_by_id.keys())
    batch_query = """
    query ($ids: [Int]) {
      Page(page: 1, perPage: 50) {
        media(idMal_in: $ids, type: ANIME) {
          idMal
          title { english romaji }
          coverImage { large extraLarge }
        }
      }
    }
    """
    unmatched_titles = set(needed_by_title)
    for i in range(0, len(id_list), 50):
        chunk = id_list[i:i + 50]
        res = post_graphql(batch_query, {"ids": chunk})
        matched_chunk_ids = set()
        if res and res.get("data", {}).get("Page"):
            for m in res["data"]["Page"].get("media", []):
                mid = m.get("idMal")
                cover = (m.get("coverImage") or {}).get("large") or (m.get("coverImage") or {}).get("extraLarge")
                if mid and cover:
                    posters_by_id[str(mid)] = cover
                    matched_chunk_ids.add(mid)
                    if mid in needed_by_id:
                        posters_cache[needed_by_id[mid]] = cover
                    for k in [m["title"].get("english"), m["title"].get("romaji")]:
                        if k:
                            posters_cache[k] = cover
        for mid in chunk:
            if mid not in matched_chunk_ids and needed_by_id[mid]:
                unmatched_titles.add(needed_by_id[mid])
        print(f"  Batch idMal {i+1}-{i+len(chunk)}: matched {len(matched_chunk_ids)}/{len(chunk)}")
        time.sleep(0.8)

    # 2. Search fallback for unmatched titles
    search_query = """
    query ($search: String) {
      Media(search: $search, type: ANIME) {
        idMal
        title { english romaji }
        coverImage { large extraLarge }
      }
    }
    """
    unmatched_list = [t for t in sorted(unmatched_titles) if t and t not in posters_cache]
    print(f"Searching AniList for {len(unmatched_list)} remaining titles...")
    for idx, orig_t in enumerate(unmatched_list):
        clean_q = re.sub(r'\s*\([^)]*\)', '', orig_t).strip()
        clean_q = re.sub(r'\s+(Cour|Part|Stage|Special|Prelude|Encore)\s*\d*.*$', '', clean_q, flags=re.IGNORECASE).strip()
        if not clean_q:
            clean_q = orig_t
        res = post_graphql(search_query, {"search": clean_q})
        m = (res or {}).get("data", {}).get("Media")
        if m:
            cover = (m.get("coverImage") or {}).get("large") or (m.get("coverImage") or {}).get("extraLarge")
            if cover:
                posters_cache[orig_t] = cover
                if m.get("idMal"):
                    posters_by_id[str(m["idMal"])] = cover
                print(f"  [{idx+1}/{len(unmatched_list)}] Resolved '{orig_t}' -> {cover}")
        time.sleep(0.75)

    with open(POSTERS_CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(posters_cache, f, ensure_ascii=False, indent=2)
    with open(POSTERS_BY_ID_PATH, "w", encoding="utf-8") as f:
        json.dump(posters_by_id, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(posters_cache)} posters_cache entries and {len(posters_by_id)} posters_by_id entries.")


if __name__ == "__main__":
    print("Step 1: Fetching 2026 seasonal anime from AniList...")
    seasons = fetch_2026_seasons()
    print("Step 2: Resolving missing posters from AniList...")
    resolve_missing_posters(seasons)
