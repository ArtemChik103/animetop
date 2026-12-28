"""
Reusable annual candidate pool fetcher via AniList GraphQL -> data/candidates/candidates_{year}_year.json.
Matches the exact schema of candidates_2017_year.json / candidates_2018_year.json.
Also enriches data/anilist_metadata_cache.json, data/anilist_tags_cache.json, and downloads missing local
posters into public/posters/{mal_id}.jpg. Strictly read-only with polite 429 backoff.
"""

from __future__ import annotations

import argparse
import concurrent.futures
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
AL_META_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
POSTER_DIR = os.path.join(BASE_DIR, "public", "posters")
GRAPHQL_URL = "https://graphql.anilist.co"

QUERY = """
query ($year: Int, $page: Int, $perPage: Int, $sort: [MediaSort]) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage }
    media(
      seasonYear: $year
      type: ANIME
      sort: $sort
      isAdult: false
      format_in: [TV, TV_SHORT, MOVIE, OVA, ONA, SPECIAL]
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
      tags { name rank isMediaSpoiler isGeneralSpoiler }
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
}


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def _save_json(path: str, obj: Any, pretty: bool = False) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if pretty:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        else:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


QUERY_START_DATE = """
query ($startGte: FuzzyDateInt, $startLt: FuzzyDateInt, $page: Int, $perPage: Int, $sort: [MediaSort]) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage }
    media(
      startDate_greater: $startGte
      startDate_lesser: $startLt
      type: ANIME
      sort: $sort
      isAdult: false
      format_in: [TV, TV_SHORT, MOVIE, OVA, ONA, SPECIAL]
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
      tags { name rank isMediaSpoiler isGeneralSpoiler }
    }
  }
}
"""


def _fetch_page(year: int, page: int, sort: List[str], per_page: int = 50, use_start_date: bool = False) -> Dict[str, Any]:
    if use_start_date:
        q_str = QUERY_START_DATE
        vars_obj: Dict[str, Any] = {
            "startGte": year * 10000,
            "startLt": (year + 1) * 10000,
            "page": page,
            "perPage": per_page,
            "sort": sort,
        }
    else:
        q_str = QUERY
        vars_obj = {"year": year, "page": page, "perPage": per_page, "sort": sort}
    payload = json.dumps({"query": q_str, "variables": vars_obj}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "AnimeTop/1.15 (+https://github.com/ArtemChik103/animetop)",
        },
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429 and attempt < 4:
                wait_s = min(65, int(he.headers.get("Retry-After") or 15) + 2)
                print(f"  HTTP 429 — sleeping {wait_s}s...", flush=True)
                time.sleep(wait_s)
                continue
            raise
        except Exception:
            if attempt >= 4:
                raise
            time.sleep(2.5 * (attempt + 1))
    return {}


def _format_members(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{round(n / 1_000)}K"
    return str(n)


def _download_poster(url: str, dst: str) -> bool:
    if not url or (os.path.exists(dst) and os.path.getsize(dst) > 500):
        return os.path.exists(dst)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AnimeTop/1.27"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = r.read()
        if len(data) > 1500:
            tmp = dst + ".tmp"
            if dst.lower().endswith(".webp"):
                import io

                from PIL import Image

                with Image.open(io.BytesIO(data)) as im:
                    im.convert("RGB").save(tmp, "WEBP", quality=82, method=4)
            else:
                with open(tmp, "wb") as f:
                    f.write(data)
            os.replace(tmp, dst)
            return True
    except Exception:
        return False
    return False


def fetch_year(
    year: int,
    target: int = 200,
    min_pop: int = 4000,
    use_start_date: bool = False,
    merge_existing: bool = False,
    ru_cache: Dict[str, Any] | None = None,
    al_meta: Dict[str, Any] | None = None,
    flush_meta: bool = True,
    skip_if_ge: int = 0,
    score_tail_min: float = 0.0,
    pop_pages: int = 0,
    score_pages: int = 0,
) -> int:
    if ru_cache is None:
        ru_cache = _load_json(RU_CACHE_PATH, {})
    if al_meta is None:
        al_meta = _load_json(AL_META_PATH, {})
    os.makedirs(POSTER_DIR, exist_ok=True)
    out_path = os.path.join(CAND_DIR, f"candidates_{year}_year.json")
    existing_list = _load_json(out_path, []) if os.path.exists(out_path) else []
    if skip_if_ge > 0 and len(existing_list) >= skip_if_ge:
        print(f"[SKIP] {year}: already has {len(existing_list)} >= {skip_if_ge} candidates", flush=True)
        return len(existing_list)
    existing_by_mal: Dict[int, Dict[str, Any]] = {}
    if merge_existing and existing_list:
        for ex in existing_list:
            mid_ex = ex.get("mal_id") or ex.get("id")
            if mid_ex:
                existing_by_mal[int(mid_ex)] = ex

    seen_al: set[int] = set()
    seen_mal: set[int] = set()
    media_rows: List[Dict[str, Any]] = []

    # Dual-queue pool: Popularity (mainstream + sleepers) + Score DESC tail (high-rated niche/donghua/movies)
    auto_pages = max(2, min(10, (target + 49) // 50))
    p_pop = pop_pages if pop_pages > 0 else auto_pages
    p_sc = score_pages if score_pages > 0 else max(2, min(6, auto_pages))
    for sort_key, pages in ((["POPULARITY_DESC"], p_pop), (["SCORE_DESC"], p_sc)):
        is_score_q = sort_key[0] == "SCORE_DESC"
        for page in range(1, pages + 1):
            resp = _fetch_page(year, page, sort_key, 50, use_start_date=use_start_date)
            p_obj = ((resp.get("data") or {}).get("Page")) or {}
            for m in p_obj.get("media") or []:
                aid = m.get("id")
                mid = m.get("idMal")
                if not aid or not mid:
                    continue
                if aid in seen_al or mid in seen_mal:
                    continue
                sd = (m.get("startDate") or {}).get("year")
                if sd and int(sd) != year:
                    continue
                avg = m.get("averageScore") or m.get("meanScore")
                pop = int(m.get("popularity") or 0)
                if not avg or pop < min_pop:
                    continue
                if is_score_q and score_tail_min > 0 and (float(avg) / 10.0) < score_tail_min:
                    continue
                seen_al.add(int(aid))
                seen_mal.add(int(mid))
                media_rows.append(m)
            if not (p_obj.get("pageInfo") or {}).get("hasNextPage"):
                break
            time.sleep(1.2)

    # Sort primarily by score * mild popularity stabilizer, take top `target`
    media_rows.sort(
        key=lambda m: (float(m.get("averageScore") or 0), int(m.get("popularity") or 0)),
        reverse=True,
    )
    selected = media_rows[:target]

    candidates: List[Dict[str, Any]] = []
    posters_dl = 0
    poster_jobs: List[tuple[str, str]] = []
    for m in selected:
        aid = int(m["id"])
        mid = int(m["idMal"])
        t_obj = m.get("title") or {}
        en = str(t_obj.get("english") or t_obj.get("romaji") or t_obj.get("native") or mid).strip()
        jp = str(t_obj.get("native") or t_obj.get("romaji") or "").strip()
        ru = str(ru_cache.get(str(mid)) or en).strip()
        studio_nodes = (m.get("studios") or {}).get("nodes") or []
        studio = str(studio_nodes[0]["name"]).strip() if studio_nodes else "Unknown"
        fmt = _FORMAT_MAP.get(str(m.get("format") or "TV").upper(), "TV")
        eps = m.get("episodes")
        eps_i = int(eps) if (eps and str(eps).isdigit()) else None
        eps_label = f"{eps_i}/{eps_i}" if eps_i else "—"
        al_sc = round(float(m.get("averageScore") or m.get("meanScore") or 0) / 10.0, 2)
        pop = int(m.get("popularity") or 0)
        # Approximate initial MAL members until Jikan/MAL stats fill exact count
        est_members = int(pop * 2.2)
        season_l = str(m.get("season") or "winter").lower()
        country = str(m.get("countryOfOrigin") or "JP")
        cover = ((m.get("coverImage") or {}).get("extraLarge") or (m.get("coverImage") or {}).get("large") or "")

        # Preserve existing metadata entries (relations, stats, synonyms) — never overwrite them!
        if str(aid) not in al_meta:
            al_meta[str(aid)] = {
                "id": aid,
                "idMal": mid,
                "title": t_obj,
                "format": m.get("format"),
                "status": m.get("status"),
                "episodes": eps_i,
                "season": m.get("season"),
                "seasonYear": m.get("seasonYear"),
                "startDate": m.get("startDate"),
                "averageScore": m.get("averageScore"),
                "meanScore": m.get("meanScore"),
                "popularity": pop,
                "favourites": m.get("favourites"),
                "genres": m.get("genres") or [],
                "countryOfOrigin": country,
                "studios": m.get("studios"),
                "coverImage": m.get("coverImage"),
            }
        poster_dst = os.path.join(POSTER_DIR, f"{mid}.webp")
        poster_jobs.append((cover, poster_dst))

        candidates.append({
            "id": mid,
            "mal_id": mid,
            "anilist_id": aid,
            "en": en,
            "title": en,
            "ru": ru,
            "jp": jp,
            "year": year,
            "release_year": year,
            "season": season_l,
            "release_season": season_l,
            "collection_id": f"{year}-year",
            "studio": studio,
            "category": fmt,
            "format": fmt,
            "type": fmt,
            "status": str(m.get("status") or "FINISHED"),
            "genres": list(m.get("genres") or []),
            "country": country,
            "is_donghua": country == "CN",
            "score": al_sc,
            "mal_score": al_sc,
            "members": est_members,
            "members_str": _format_members(est_members),
            "popularity": pop,
            "favorites": int(m.get("favourites") or 0),
            "episodes_total": eps_i,
            "episodes_aired": eps_i,
            "episodes_label": eps_label,
            "poster": cover,
            "_poster_dst": poster_dst,
            "source": "anilist_graphql",
            "info": f"{fmt} • {studio} • {year}",
            "is_carryover": False,
            "cross_platform_scores": {"mal": al_sc, "anilist": al_sc},
        })

    # Download missing CDN posters concurrently (CDN only, AniList GraphQL stays strictly sequential!)
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda job: _download_poster(job[0], job[1]), poster_jobs))
    posters_dl = sum(1 for ok in results if ok)
    for cand in candidates:
        pdst = cand.pop("_poster_dst", "")
        if pdst and os.path.exists(pdst):
            cand["poster"] = f"/posters/{cand['mal_id']}.webp"

    # Merge preserved existing records so exact Shikimori/MAL scores and members are never overwritten
    if merge_existing and existing_by_mal:
        merged_by_mal: Dict[int, Dict[str, Any]] = dict(existing_by_mal)
        for cand in candidates:
            mid_c = int(cand["mal_id"])
            if mid_c not in merged_by_mal:
                merged_by_mal[mid_c] = cand
        keep_n = max(target, len(existing_by_mal))
        candidates = sorted(
            merged_by_mal.values(),
            key=lambda x: (float(x.get("mal_score") or x.get("score") or 0), int(x.get("popularity") or x.get("members") or 0)),
            reverse=True,
        )[:keep_n]

    _save_json(out_path, candidates, pretty=True)
    if flush_meta:
        _save_json(AL_META_PATH, al_meta, pretty=False)
    added_n = len(candidates) - len(existing_by_mal) if merge_existing else len(candidates)
    print(f"[OK] {year}: wrote {len(candidates)} candidates (new={max(0, added_n)}) -> {out_path} (posters ready={posters_dl})", flush=True)
    return len(candidates)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, nargs="+", required=True)
    ap.add_argument("--target", type=int, default=200)
    ap.add_argument("--min-pop", type=int, default=4000)
    ap.add_argument("--use-start-date", action="store_true")
    ap.add_argument("--merge-existing", action="store_true")
    ap.add_argument("--skip-if-ge", type=int, default=0)
    ap.add_argument("--score-tail-min", type=float, default=0.0, help="Min AniList 0-10 score for SCORE_DESC queue")
    ap.add_argument("--pop-pages", type=int, default=0, help="Override pages (50/page) for POPULARITY_DESC queue")
    ap.add_argument("--score-pages", type=int, default=0, help="Override pages (50/page) for SCORE_DESC queue")
    args = ap.parse_args()
    ru_cache = _load_json(RU_CACHE_PATH, {})
    al_meta = _load_json(AL_META_PATH, {})
    for idx, y in enumerate(args.years, 1):
        fetch_year(
            y,
            target=args.target,
            min_pop=args.min_pop,
            use_start_date=args.use_start_date,
            merge_existing=args.merge_existing,
            ru_cache=ru_cache,
            al_meta=al_meta,
            flush_meta=(idx % 5 == 0 or idx == len(args.years)),
            skip_if_ge=args.skip_if_ge,
            score_tail_min=args.score_tail_min,
            pop_pages=args.pop_pages,
            score_pages=args.score_pages,
        )


if __name__ == "__main__":
    main()
