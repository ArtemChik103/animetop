"""
Extends data/candidates/candidates_all_time.json beyond 410 entries (toward 550+ verified
All-Time candidates) by fetching top-rated AniList anime (SCORE_DESC, non-adult,
with MAL ID and substantial popularity) and reusing existing ru_titles_cache + posters.
Strictly read-only with polite backoff on HTTP 429.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND_PATH = os.path.join(BASE_DIR, "data", "candidates", "candidates_all_time.json")
RU_PATH = os.path.join(BASE_DIR, "data", "ru_titles_cache.json")
AL_URL = "https://graphql.anilist.co"

QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage }
    media(type: ANIME, sort: SCORE_DESC, isAdult: false, popularity_greater: 10000) {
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
      coverImage { extraLarge large }
      studios(isMain: true) { nodes { name } }
    }
  }
}
"""

_FMT = {
    "TV": "TV",
    "TV_SHORT": "TV",
    "MOVIE": "Movie",
    "OVA": "OVA",
    "ONA": "ONA",
    "SPECIAL": "Special",
}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _fmt_members(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{round(n / 1_000)}K"
    return str(n)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=int, default=560)
    args = parser.parse_args()

    existing: List[Dict[str, Any]] = json.load(open(CAND_PATH, encoding="utf-8"))
    ru_cache: Dict[str, str] = json.load(open(RU_PATH, encoding="utf-8")) if os.path.exists(RU_PATH) else {}

    seen_mal = {int(x["mal_id"]) for x in existing if x.get("mal_id")}
    seen_al = {int(x["anilist_id"]) for x in existing if x.get("anilist_id")}
    seen_title = {_norm(str(x.get("en") or x.get("title") or "")) for x in existing}

    added = 0
    for page in range(1, 16):
        if len(existing) >= args.target:
            break
        payload = json.dumps({"query": QUERY, "variables": {"page": page, "perPage": 50}}).encode("utf-8")
        req = urllib.request.Request(
            AL_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AnimeTop/1.10 (+https://github.com/ArtemChik103/animetop)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                body = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = min(65, int(he.headers.get("Retry-After") or 15) + 2)
                print(f"  HTTP 429 at page {page} — sleeping {wait_s}s...", flush=True)
                time.sleep(wait_s)
                continue
            print(f"  HTTP {he.code} at page {page} — stopping.")
            break

        media = (((body.get("data") or {}).get("Page") or {}).get("media") or [])
        if not media:
            break
        page_added = 0
        for m in media:
            mid = m.get("idMal")
            aid = m.get("id")
            if not mid or not aid:
                continue
            mid_i, aid_i = int(mid), int(aid)
            if mid_i in seen_mal or aid_i in seen_al:
                continue
            t_obj = m.get("title") or {}
            en = str(t_obj.get("english") or t_obj.get("romaji") or t_obj.get("native") or mid_i).strip()
            tn = _norm(en)
            if tn and tn in seen_title:
                continue
            score_100 = m.get("averageScore") or m.get("meanScore") or 0
            sc = round(float(score_100) / 10.0, 2) if score_100 else 0.0
            if sc < 7.0:
                continue
            pop = int(m.get("popularity") or 0)
            ry = int((m.get("startDate") or {}).get("year") or m.get("seasonYear") or 0)
            if ry <= 0:
                continue
            jp = str(t_obj.get("native") or t_obj.get("romaji") or "").strip()
            ru = ru_cache.get(str(mid_i), en)
            country = str(m.get("countryOfOrigin") or "JP").upper()
            fmt = _FMT.get(str(m.get("format") or "TV").upper(), "TV")
            studios = [n["name"] for n in ((m.get("studios") or {}).get("nodes") or []) if n.get("name")]
            studio = studios[0] if studios else "Unknown"
            eps = m.get("episodes")
            cover = (m.get("coverImage") or {}).get("extraLarge") or (m.get("coverImage") or {}).get("large") or ""

            # Prefer local poster if already present
            pub_p = os.path.join(BASE_DIR, "public", "posters", f"{mid_i}.jpg")
            arc_p = os.path.join(BASE_DIR, "data", "posters_archive", f"{mid_i}.jpg")
            poster_val = f"/posters/{mid_i}.jpg" if (os.path.exists(pub_p) or os.path.exists(arc_p)) else cover

            # Prefer authoritative MAL score from existing caches if present; label AniList fallback clearly
            existing_mal = None
            for _fn in ("candidates_2020_year.json", "candidates_2021_year.json", "candidates_2022_year.json", "candidates_2023_year.json", "candidates_2024_year.json", "candidates_2025_year.json", "candidates_2026_year.json"):
                _fp = os.path.join(BASE_DIR, "data", "candidates", _fn)
                if os.path.exists(_fp):
                    for _row in json.load(open(_fp, encoding="utf-8")):
                        if _row.get("mal_id") == mid_i and float(_row.get("mal_score") or 0) > 0:
                            existing_mal = round(float(_row["mal_score"]), 2)
                            break
                if existing_mal is not None:
                    break
            final_mal = existing_mal if existing_mal is not None else sc
            existing.append(
                {
                    "id": mid_i,
                    "mal_id": mid_i,
                    "anilist_id": aid_i,
                    "en": en,
                    "title": en,
                    "ru": ru,
                    "jp": jp,
                    "year": ry,
                    "release_year": ry,
                    "season": str(m.get("season") or "annual").lower(),
                    "release_season": str(m.get("season") or "annual").lower(),
                    "collection_id": "all-time",
                    "studio": studio,
                    "category": fmt,
                    "format": str(m.get("format") or "TV").upper(),
                    "type": fmt,
                    "status": str(m.get("status") or "FINISHED"),
                    "genres": [str(g) for g in (m.get("genres") or [])],
                    "country": country,
                    "is_donghua": country == "CN",
                    "score": final_mal,
                    "mal_score": final_mal,
                    "members": pop,
                    "members_str": _fmt_members(pop),
                    "popularity": pop,
                    "favorites": int(m.get("favourites") or 0),
                    "episodes_total": eps,
                    "episodes_aired": eps or 0,
                    "episodes_label": f"{eps} ep" if eps else "TBA",
                    "poster": poster_val,
                    "source": "anilist_score_desc",
                    "info": f"{fmt} • {studio} • {ry}",
                    "is_carryover": False,
                    "airing_seasons_2026": [],
                    "cross_platform_scores": {"anilist": sc},
                }
            )
            seen_mal.add(mid_i)
            seen_al.add(aid_i)
            if tn:
                seen_title.add(tn)
            added += 1
            page_added += 1
            if len(existing) >= args.target:
                break
        print(f"  Page {page}: +{page_added} (total={len(existing)})", flush=True)
        if not ((body.get("data") or {}).get("Page", {}).get("pageInfo") or {}).get("hasNextPage"):
            break
        time.sleep(0.45)

    tmp = CAND_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CAND_PATH)
    print(f"[OK] Extended candidates_all_time.json: +{added} -> {len(existing)} total")


if __name__ == "__main__":
    main()
