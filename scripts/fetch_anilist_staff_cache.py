"""
Polite AniList GraphQL batch fetcher for creators/staff (Director, Series Composition, Music).
Writes data/anilist_staff_cache.json keyed by str(mal_id) (or str(anilist_id) when idMal missing).
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
OUT_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
AL_URL = "https://graphql.anilist.co"

_DIRECTOR_ROLES = {"director", "chief director", "co-director"}
_MUSIC_ROLES = {"music", "original music", "music composer"}
_WRITER_ROLES = {"series composition", "script", "screenplay", "scenario"}


def _load(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    return default


def _save_atomic(path: str, data: Any) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, path)


def _extract_roles(edges: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    directors: List[str] = []
    composers: List[str] = []
    writers: List[str] = []
    for e in edges or []:
        role = str(e.get("role") or "").strip().lower()
        name = str(((e.get("node") or {}).get("name") or {}).get("full") or "").strip()
        if not name:
            continue
        if any(role == r or role.startswith(r + " (") for r in _DIRECTOR_ROLES):
            if name not in directors:
                directors.append(name)
        elif any(role == r or role.startswith(r + " (") for r in _MUSIC_ROLES):
            if name not in composers:
                composers.append(name)
        elif any(role == r or role.startswith(r + " (") for r in _WRITER_ROLES):
            if name not in writers:
                writers.append(name)
    return {
        "directors": directors[:3],
        "composers": composers[:3],
        "writers": writers[:3],
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cache: Dict[str, Any] = _load(OUT_PATH, {})
    aid_by_key: Dict[str, int] = {}
    for fname in sorted(os.listdir(COLL_DIR)):
        if not fname.endswith(".json"):
            continue
        for it in _load(os.path.join(COLL_DIR, fname), []):
            key = str(it.get("mal_id") or it.get("id") or "")
            aid = it.get("anilist_id") or it.get("id")
            if key and aid and str(aid).isdigit():
                aid_by_key[key] = int(aid)

    pending_aids = sorted({aid for key, aid in aid_by_key.items() if key not in cache})
    print(f"AniList staff cache: {len(cache)} cached, fetching {len(pending_aids)} unique IDs...")
    if not pending_aids:
        return

    query = (
        "query ($ids: [Int]) { Page(perPage: 50) { media(id_in: $ids, type: ANIME) { "
        "id idMal staff(perPage: 25) { edges { role node { id name { full } } } } } } }"
    )
    batch = 30
    added = 0
    for i in range(0, len(pending_aids), batch):
        chunk = pending_aids[i : i + batch]
        payload = json.dumps({"query": query, "variables": {"ids": chunk}}).encode("utf-8")
        req = urllib.request.Request(
            AL_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AnimeTop/1.6 (+https://github.com/ArtemChik103/animetop)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = int(he.headers.get("Retry-After") or 20)
                print(f"HTTP 429 — sleeping {min(wait_s + 2, 65)}s...")
                time.sleep(min(wait_s + 2, 65))
                continue
            print(f"HTTP error {he.code} at batch {i // batch + 1}")
            continue
        except Exception as exc:
            print(f"Error at batch {i // batch + 1}: {exc}")
            continue

        media = (((data.get("data") or {}).get("Page") or {}).get("media")) or []
        for m in media:
            key = str(m.get("idMal") or m.get("id") or "")
            if not key:
                continue
            roles = _extract_roles(((m.get("staff") or {}).get("edges")) or [])
            roles["anilist_id"] = m.get("id")
            cache[key] = roles
            added += 1
        print(f"  Batch {i // batch + 1}/{(len(pending_aids) + batch - 1) // batch}: +{len(media)} media")
        if i + batch < len(pending_aids):
            time.sleep(0.95)

    _save_atomic(OUT_PATH, cache)
    with_dir = sum(1 for v in cache.values() if v.get("directors"))
    with_mus = sum(1 for v in cache.values() if v.get("composers"))
    print(f"Done! Saved {len(cache)} staff records (+{added} new) — directors={with_dir}, composers={with_mus}")


if __name__ == "__main__":
    main()
