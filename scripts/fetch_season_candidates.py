"""
Zero-touch seasonal candidate generator via AniList GraphQL.
Fetches top anime for any airing/upcoming season (e.g. WINTER 2027) and writes
data/candidates/candidates_{year}_{season}.json in the exact schema expected by build_all_collections.py.
Strictly read-only with polite backoff on HTTP 429.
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
CAND_DIR = os.path.join(BASE_DIR, "data", "candidates")
RU_CACHE_PATH = os.path.join(BASE_DIR, "data", "ru_titles_cache.json")
GRAPHQL_URL = "https://graphql.anilist.co"

QUERY = """
query ($season: MediaSeason, $seasonYear: Int, $page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage }
    media(
      season: $season
      seasonYear: $seasonYear
      type: ANIME
      sort: POPULARITY_DESC
      isAdult: false
    ) {
      id
      idMal
      format
      status
      episodes
      season
      seasonYear
      startDate { year month day }
      averageScore
      meanScore
      popularity
      favourites
      genres
      countryOfOrigin
      title { romaji english native }
      coverImage { extraLarge large medium }
      studios(isMain: true) { nodes { name } }
      nextAiringEpisode { episode airingAt }
    }
  }
}
"""

_FORMAT_MAP = {
    "TV": "TV",
    "TV_SHORT": "TV",
    "MOVIE": "Movie",
    "OVA": "OVA",
    "ONA": "ONA",
    "SPECIAL": "Special",
    "MUSIC": "Music",
}


def _fetch_page(season: str, year: int, page: int, per_page: int = 50) -> Dict[str, Any]:
    payload = json.dumps(
        {
            "query": QUERY,
            "variables": {"season": season.upper(), "seasonYear": year, "page": page, "perPage": per_page},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "AnimeTop/1.10 (+https://github.com/ArtemChik103/animetop)",
        },
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429 and attempt < 3:
                wait_s = min(65, int(he.headers.get("Retry-After") or 15) + 2)
                print(f"  HTTP 429 — sleeping {wait_s}s...", flush=True)
                time.sleep(wait_s)
                continue
            raise
    return {}


def _format_members(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{round(n / 1_000)}K"
    return str(n)


def build_candidate_row(
    m: Dict[str, Any],
    season_lower: str,
    year: int,
    ru_cache: Dict[str, str],
) -> Dict[str, Any] | None:
    mal_id = m.get("idMal")
    al_id = m.get("id")
    if not al_id:
        return None
    title_obj = m.get("title") or {}
    en = str(title_obj.get("english") or title_obj.get("romaji") or title_obj.get("native") or al_id).strip()
    jp = str(title_obj.get("native") or title_obj.get("romaji") or "").strip()
    key = str(mal_id or al_id)
    ru = ru_cache.get(key, en)
    fmt = _FORMAT_MAP.get(str(m.get("format") or "TV").upper(), "TV")
    score_100 = m.get("averageScore") or m.get("meanScore") or 0
    mal_score = round(float(score_100) / 10.0, 2) if score_100 else 0.0
    pop = int(m.get("popularity") or 0)
    favs = int(m.get("favourites") or 0)
    country = str(m.get("countryOfOrigin") or "JP").upper()
    studios = [n["name"] for n in ((m.get("studios") or {}).get("nodes") or []) if n.get("name")]
    studio = studios[0] if studios else "Unknown"
    cover = (m.get("coverImage") or {}).get("extraLarge") or (m.get("coverImage") or {}).get("large") or ""
    ep_total = m.get("episodes")
    next_ep = m.get("nextAiringEpisode") or {}
    ep_aired = max(0, int(next_ep.get("episode", 1)) - 1) if next_ep.get("episode") else (ep_total or 0)
    ep_label = f"{ep_aired}/{ep_total}" if ep_total else (f"{ep_aired} ep" if ep_aired else "TBA")
    rel_year = int((m.get("startDate") or {}).get("year") or m.get("seasonYear") or year)

    return {
        "id": int(mal_id or al_id),
        "mal_id": int(mal_id) if mal_id else None,
        "anilist_id": int(al_id),
        "en": en,
        "title": en,
        "ru": ru,
        "jp": jp,
        "year": year,
        "release_year": rel_year,
        "season": season_lower,
        "release_season": season_lower,
        "collection_id": f"{year}-{season_lower}",
        "studio": studio,
        "category": fmt,
        "format": str(m.get("format") or "TV").upper(),
        "type": fmt,
        "status": str(m.get("status") or "NOT_YET_RELEASED"),
        "genres": [str(g) for g in (m.get("genres") or [])],
        "country": country,
        "is_donghua": country == "CN",
        "score": mal_score,
        "mal_score": mal_score,
        "members": pop,
        "members_str": _format_members(pop),
        "popularity": pop,
        "favorites": favs,
        "episodes_total": ep_total,
        "episodes_aired": ep_aired,
        "episodes_label": ep_label,
        "poster": cover,
        "source": "anilist_graphql",
        "info": f"{fmt} • {studio} • {rel_year}",
        "is_carryover": False,
        "cross_platform_scores": {"anilist": mal_score} if mal_score > 0 else {},
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Fetch seasonal anime candidate pool from AniList GraphQL")
    parser.add_argument("--season", required=True, choices=["WINTER", "SPRING", "SUMMER", "FALL", "winter", "spring", "summer", "fall"])
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--limit", type=int, default=120)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    season_up = args.season.upper()
    season_lo = args.season.lower()
    ru_cache: Dict[str, str] = {}
    if os.path.exists(RU_CACHE_PATH):
        ru_cache = json.load(open(RU_CACHE_PATH, encoding="utf-8"))

    rows: List[Dict[str, Any]] = []
    seen_al: set[int] = set()
    page = 1
    while len(rows) < args.limit and page <= 5:
        data = _fetch_page(season_up, args.year, page, per_page=50)
        page_obj = (data.get("data") or {}).get("Page") or {}
        media = page_obj.get("media") or []
        if not media:
            break
        for m in media:
            aid = int(m.get("id") or 0)
            if not aid or aid in seen_al:
                continue
            seen_al.add(aid)
            row = build_candidate_row(m, season_lo, args.year, ru_cache)
            if row:
                rows.append(row)
                if len(rows) >= args.limit:
                    break
        if not ((page_obj.get("pageInfo") or {}).get("hasNextPage")):
            break
        page += 1
        time.sleep(0.5)

    out_path = args.out or os.path.join(CAND_DIR, f"candidates_{args.year}_{season_lo}.json")
    print(f"Fetched {len(rows)} candidates for {season_up} {args.year} -> {out_path}")
    if args.dry_run:
        for r in rows[:5]:
            print(f"  - [{r['mal_id']}] {r['en']} ({r['studio']}, pop={r['popularity']}, score={r['score']})")
        return

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    os.replace(tmp, out_path)
    print(f"[OK] Saved {len(rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
