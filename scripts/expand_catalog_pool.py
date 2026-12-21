"""
Audit & optional polite metadata backfill script for expanding AnimeTop beyond 579 titles
towards 1,000+ verified anime (years 2020-2026 #51..100 + extra All-Time / classic candidates).

Default mode is dry-run (prints exact coverage gaps before adding any titles).
Pass --fetch-ru --fetch-tags to politely hydrate Shikimori RU titles and AniList tags in batches.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
RU_PATH = os.path.join(BASE_DIR, "data", "ru_titles_cache.json")
TAGS_PATH = os.path.join(BASE_DIR, "data", "anilist_tags_cache.json")
BGM_PATH = os.path.join(BASE_DIR, "data", "bangumi_cache.json")
ADB_PATH = os.path.join(BASE_DIR, "data", "anidb_cache.json")
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _load(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    return default


def _save_atomic(path: str, obj: Any) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, path)


def collect_expansion_candidates(limit: int = 450) -> List[Dict[str, Any]]:
    cur_cat = _load(CATALOG_PATH, [])
    seen = {str(x.get("mal_id") or x.get("id") or "") for x in cur_cat}
    pub_posters = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(BASE_DIR, "public", "posters", "*.jpg"))}
    arch_posters = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(BASE_DIR, "data", "posters_archive", "*.jpg"))}
    posters = pub_posters | arch_posters

    out: List[Dict[str, Any]] = []
    sources = [os.path.join(BASE_DIR, "data", "candidates", "candidates_all_time.json")]
    for yr in range(2026, 2019, -1):
        p = os.path.join(BASE_DIR, "data", "candidates", f"candidates_{yr}_year.json")
        if os.path.exists(p):
            sources.append(p)

    for src in sources:
        for it in _load(src, []):
            mid = str(it.get("mal_id") or it.get("id") or "")
            aid = str(it.get("anilist_id") or it.get("id") or "")
            if not mid.isdigit() or mid in seen:
                continue
            if mid not in posters and aid not in posters:
                continue
            seen.add(mid)
            out.append({"mal_id": int(mid), "anilist_id": int(aid) if aid.isdigit() else None, "en": it.get("en") or it.get("title") or mid})
            if len(out) >= limit:
                return out
    return out


def fetch_ru_batch(mal_ids: List[int]) -> int:
    cache: Dict[str, str] = _load(RU_PATH, {})
    needed = [str(m) for m in mal_ids if str(m) not in cache]
    added = 0
    for i in range(0, len(needed), 45):
        chunk = needed[i : i + 45]
        url = f"https://shikimori.one/api/animes?ids={','.join(chunk)}&limit=50"
        req = urllib.request.Request(url, headers={"User-Agent": "AnimeTop/1.5 (+https://github.com/ArtemChik103/animetop)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                rows = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"Shikimori HTTP {he.code} — stopping politely.")
                break
            continue
        except Exception:
            continue
        for row in rows:
            mid = str(row.get("id") or "")
            rn = str(row.get("russian") or "").strip()
            if mid.isdigit() and rn and _CYR_RE.search(rn):
                cache[mid] = rn
                added += 1
        time.sleep(0.9)
    _save_atomic(RU_PATH, cache)
    return added


def fetch_tags_batch(anilist_ids: List[int]) -> int:
    cache: Dict[str, Any] = _load(TAGS_PATH, {})
    needed = [a for a in sorted(set(anilist_ids)) if str(a) not in cache]
    added = 0
    query = (
        "query ($ids: [Int]) { Page(perPage: 50) { media(id_in: $ids, type: ANIME) { "
        "id idMal synonyms title { native romaji english } "
        "tags { name rank isMediaSpoiler } } } }"
    )
    for i in range(0, len(needed), 35):
        chunk = needed[i : i + 35]
        payload = json.dumps({"query": query, "variables": {"ids": chunk}}).encode("utf-8")
        req = urllib.request.Request(
            "https://graphql.anilist.co",
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "AnimeTop/1.5"},
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429:
                print("AniList HTTP 429 — stopping politely.")
                break
            continue
        except Exception:
            continue
        media = (((data.get("data") or {}).get("Page") or {}).get("media")) or []
        for m in media:
            aid = str(m.get("id") or "")
            if aid.isdigit():
                cache[aid] = m
                added += 1
        time.sleep(1.0)
    _save_atomic(TAGS_PATH, cache)
    return added


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=450)
    ap.add_argument("--fetch-ru", action="store_true")
    ap.add_argument("--fetch-tags", action="store_true")
    args = ap.parse_args()

    cands = collect_expansion_candidates(limit=args.limit)
    ru = _load(RU_PATH, {})
    tags = _load(TAGS_PATH, {})
    bgm = _load(BGM_PATH, {})
    adb = _load(ADB_PATH, {})
    print(f"Expansion candidates with existing posters: {len(cands)}")
    print(
        f"Current cache coverage on expansion pool: "
        f"RU={sum(1 for c in cands if str(c['mal_id']) in ru)} | "
        f"Tags={sum(1 for c in cands if c['anilist_id'] and str(c['anilist_id']) in tags)} | "
        f"BGM={sum(1 for c in cands if str(c['mal_id']) in bgm)} | "
        f"AniDB={sum(1 for c in cands if str(c['mal_id']) in adb)}"
    )
    if args.fetch_ru:
        print(f"Fetched +{fetch_ru_batch([c['mal_id'] for c in cands])} RU titles.")
    if args.fetch_tags:
        al_ids = [c["anilist_id"] for c in cands if c["anilist_id"]]
        print(f"Fetched +{fetch_tags_batch(al_ids)} AniList tag entries.")


if __name__ == "__main__":
    main()
