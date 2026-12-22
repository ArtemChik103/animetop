"""
Fetch missing AniList metadata entries (relations, score/status histograms, startDate)
for active collection titles missing from data/anilist_metadata_cache.json
(including Gintama - The Movie MAL 7472 and other All-Time 251-500 entries).
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from fetch_anilist_metadata_cache import CACHE_PATH, compact_media, fetch_batch  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cache: Dict[str, Any] = json.load(open(CACHE_PATH, encoding="utf-8")) if os.path.exists(CACHE_PATH) else {}
    by_mal = {str(v.get("idMal")): k for k, v in cache.items() if isinstance(v, dict) and v.get("idMal")}

    cat = json.load(open(os.path.join(BASE_DIR, "public", "data", "catalog_index.json"), encoding="utf-8"))
    # Prefer candidates_all_time / year pools to resolve real anilist_id when catalog id == mal_id
    al_id_by_mal: Dict[str, int] = {}
    import glob
    for p in sorted(glob.glob(os.path.join(BASE_DIR, "data", "candidates", "candidates_*.json"))):
        for row in json.load(open(p, encoding="utf-8")):
            mid = str(row.get("mal_id") or "")
            aid = row.get("anilist_id")
            if mid and aid and str(aid).isdigit():
                al_id_by_mal[mid] = int(aid)

    needed_aids: List[int] = []
    seen: set[int] = set()
    for it in cat:
        mid = str(it.get("mal_id") or "")
        if not mid.isdigit() or mid in by_mal:
            continue
        aid = al_id_by_mal.get(mid)
        if aid and str(aid) not in cache and aid not in seen:
            needed_aids.append(aid)
            seen.add(aid)

    print(f"AniList metadata cache: {len(cache)} entries, fetching {len(needed_aids)} missing catalog IDs...")
    added = 0
    for i in range(0, len(needed_aids), 35):
        chunk = needed_aids[i : i + 35]
        media_list = fetch_batch(chunk)
        for m in media_list:
            aid_s = str(m.get("id") or "")
            if aid_s.isdigit():
                comp = compact_media(m)
                cache[aid_s] = comp
                mid_m = m.get("idMal")
                if mid_m and str(mid_m) not in cache:
                    cache[str(mid_m)] = comp
                added += 1
        print(f"  Batch {i // 35 + 1}/{(len(needed_aids) + 34) // 35}: +{len(media_list)} media", flush=True)
        if i + 35 < len(needed_aids):
            time.sleep(0.7)

    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CACHE_PATH)
    print(f"[OK] Added {added} media entries -> {CACHE_PATH} (total keys={len(cache)})")
    # Confirm Gintama Movie 7472 relations
    g = cache.get("7472")
    if isinstance(g, dict):
        rels = [(r.get("relationType"), r.get("idMal"), r.get("title")) for r in (g.get("relations") or [])]
        print("  MAL 7472 (Gintama - The Movie) relations:", rels[:6])


if __name__ == "__main__":
    main()
