"""
Polite AniList metadata refresher for the active Fall 2026 season (and 2026 carryovers).
Updates status, episodes, averageScore, popularity, and nextAiringEpisode in data/anilist_metadata_cache.json.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from typing import Any, Dict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALL_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "season_2026_fall.json")
META_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
AL_URL = "https://graphql.anilist.co"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    fall_items = json.load(open(FALL_PATH, encoding="utf-8"))
    meta_cache: Dict[str, Any] = json.load(open(META_PATH, encoding="utf-8")) if os.path.exists(META_PATH) else {}
    aids = [int(x.get("anilist_id") or x.get("id")) for x in fall_items if str(x.get("anilist_id") or x.get("id")).isdigit()]

    query = (
        "query ($ids: [Int]) { Page(perPage: 50) { media(id_in: $ids, type: ANIME) { "
        "id idMal status episodes averageScore popularity favourites "
        "nextAiringEpisode { episode airingAt } } } }"
    )
    updated = 0
    for i in range(0, len(aids), 40):
        chunk = aids[i : i + 40]
        body = json.dumps({"query": query, "variables": {"ids": chunk}}).encode("utf-8")
        req = urllib.request.Request(
            AL_URL,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "AnimeTop/1.6"},
        )
        res = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
        for m in ((res.get("data") or {}).get("Page") or {}).get("media") or []:
            aid = str(m["id"])
            entry = dict(meta_cache.get(aid) or {})
            entry["id"] = m["id"]
            if m.get("idMal"):
                entry["idMal"] = m["idMal"]
            if m.get("status"):
                entry["status"] = m["status"]
            if m.get("episodes") is not None:
                entry["episodes"] = m["episodes"]
            if m.get("averageScore") is not None:
                entry["averageScore"] = m["averageScore"]
            if m.get("popularity") is not None:
                entry["popularity"] = m["popularity"]
            if m.get("favourites") is not None:
                entry["favourites"] = m["favourites"]
            entry["nextAiringEpisode"] = m.get("nextAiringEpisode")
            meta_cache[aid] = entry
            updated += 1

    tmp = META_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta_cache, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, META_PATH)
    print(f"Refreshed {updated} Fall 2026 entries in data/anilist_metadata_cache.json")


if __name__ == "__main__":
    main()
