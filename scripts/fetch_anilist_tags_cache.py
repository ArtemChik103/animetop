"""
Polite batch fetcher for AniList media tags & synonyms (Item #3 & #11).
Fetches tags { name rank isMediaSpoiler } and synonyms for all unique anilist_id
entries across the active catalog collections via AniList GraphQL aliases.
Writes data/anilist_tags_cache.json keyed by str(anilist_id).
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
OUT_PATH = os.path.join(BASE_DIR, "data", "anilist_tags_cache.json")
AL_URL = "https://graphql.anilist.co"


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def _save_cache(cache: Dict[str, Any]) -> None:
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, OUT_PATH)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cache: Dict[str, Any] = _load_json(OUT_PATH, {})
    aids: set[int] = set()
    for p in sorted(glob.glob(os.path.join(COLL_DIR, "*.json"))):
        for it in _load_json(p, []):
            aid = it.get("anilist_id") or it.get("id")
            if aid is not None and str(aid).isdigit():
                aids.add(int(aid))

    # Also include IDs from candidates_all_time / era pools if present
    for p in sorted(glob.glob(os.path.join(BASE_DIR, "data", "candidates", "candidates_era_*.json"))):
        for it in _load_json(p, []):
            aid = it.get("anilist_id") or it.get("id")
            if aid is not None and str(aid).isdigit():
                aids.add(int(aid))

    pending = sorted(a for a in aids if str(a) not in cache)
    print(f"AniList tags cache: {len(cache)} cached, fetching {len(pending)} unique IDs...")
    if not pending:
        print("Nothing pending!")
        return

    batch_size = 35
    fetched = 0
    for i in range(0, len(pending), batch_size):
        chunk = pending[i : i + batch_size]
        query = (
            "query ($ids: [Int]) { Page(perPage: 50) { media(id_in: $ids, type: ANIME) { "
            "id idMal synonyms title { native romaji english } "
            "tags { name rank isMediaSpoiler } } } }"
        )
        payload = json.dumps({"query": query, "variables": {"ids": chunk}}).encode("utf-8")
        req = urllib.request.Request(
            AL_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AnimeTop/1.4 (+https://github.com/animetop)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = int(he.headers.get("Retry-After") or 15)
                print(f"  Batch {i // batch_size + 1}: HTTP 429, sleeping {wait_s}s...")
                time.sleep(min(wait_s + 2, 65))
                continue
            print(f"  Batch {i // batch_size + 1}: HTTP {he.code}")
            break
        except Exception as exc:
            print(f"  Batch {i // batch_size + 1}: ERR {exc}")
            break

        media_list = (((data.get("data") or {}).get("Page") or {}).get("media") or [])
        for m in media_list:
            aid_s = str(m.get("id") or "")
            if not aid_s.isdigit():
                continue
            clean_tags = [
                {"name": str(t["name"]), "rank": int(t.get("rank") or 0)}
                for t in (m.get("tags") or [])
                if t.get("name") and not t.get("isMediaSpoiler") and int(t.get("rank") or 0) >= 55
            ]
            clean_tags.sort(key=lambda x: int(str(x["rank"])), reverse=True)
            cache[aid_s] = {
                "idMal": m.get("idMal"),
                "title": m.get("title") or {},
                "synonyms": [str(s) for s in (m.get("synonyms") or [])[:12]],
                "tags": clean_tags[:16],
            }
            fetched += 1

        _save_cache(cache)
        print(
            f"  Batch {i // batch_size + 1}/{(len(pending) + batch_size - 1) // batch_size}: "
            f"+{len(media_list)} items (total {len(cache)})"
        )
        if i + batch_size < len(pending):
            time.sleep(1.1)

    print(f"Done! Saved {len(cache)} entries (+{fetched} new) to data/anilist_tags_cache.json")


if __name__ == "__main__":
    main()
