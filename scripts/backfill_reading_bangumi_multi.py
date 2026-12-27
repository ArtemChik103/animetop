"""
Polite Bangumi type=1 backfill targeting ALL Reading Edition `manhua` and `manhwa`
titles currently missing Bangumi scores (multi-platform AND single-platform).
Uses strict normalized title matching + votes >= 15. Stops cleanly on HTTP 403/429.
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402
from backfill_reading_single_plat import (  # noqa: E402
    OUT_DATA_PATH,
    OUT_MANIFEST_PATH,
    OUT_PUB_PATH,
    RAW_CACHE_PATH,
    _core_candidates,
    _query_bgm,
)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.load(open(RAW_CACHE_PATH, encoding="utf-8"))
    bgm_cache = dict(raw.get("bangumi") or {})
    items: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8"))

    targets = [
        x for x in items
        if x.get("reading_category") in ("manhua", "manhwa")
        and "bangumi" not in (x.get("observed_platforms") or [])
    ]
    print(f"Bangumi type=1 backfill for {len(targets)} manhua/manhwa titles missing Bangumi...", flush=True)
    added = 0
    for idx, it in enumerate(targets, 1):
        rid_s = str(it["id"])
        hit: Optional[Dict[str, Any]] = None
        blocked = False
        for kw in _core_candidates(it):
            res = _query_bgm(kw)
            if isinstance(res, dict) and res.get("__blocked__"):
                print(f"  [WARN] Bangumi HTTP block at {idx}/{len(targets)} — stopping politely.", flush=True)
                blocked = True
                break
            if isinstance(res, dict) and res.get("score"):
                hit = res
                break
            time.sleep(0.22)
        if blocked:
            break
        if hit:
            bgm_cache[rid_s] = hit
            plats = dict(it.get("platforms") or {})
            plats["bangumi"] = {"score": hit["score"], "votes": hit["votes"]}
            it["platforms"] = plats
            added += 1
        if idx % 30 == 0 or idx == len(targets):
            print(f"  [{idx}/{len(targets)}] matched Bangumi={added}", flush=True)
        time.sleep(0.32)

    if added == 0:
        print("[OK] No new Bangumi matches for manhua/manhwa.", flush=True)
        return

    raw["bangumi"] = bgm_cache
    with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False)
    os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    scored = score_reading_catalog(items)
    cat_counts = {c: sum(1 for x in scored if x["reading_category"] == c) for c in READING_CATEGORIES}
    manifest = {
        "total_titles": len(scored),
        "categories": cat_counts,
        "linked_anime_adaptations": sum(1 for x in scored if x.get("anime_adaptation")),
        "multi_platform_titles": sum(1 for x in scored if len(x.get("observed_platforms") or []) >= 2),
        "with_bangumi": sum(1 for x in scored if "bangumi" in (x.get("observed_platforms") or [])),
        "with_mangadex": sum(1 for x in scored if "mangadex" in (x.get("observed_platforms") or [])),
        "with_shikimori": sum(1 for x in scored if "shikimori" in (x.get("observed_platforms") or [])),
        "with_ru": sum(1 for x in scored if x.get("ru")),
    }
    for p in (OUT_DATA_PATH, OUT_PUB_PATH):
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(scored, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(p + ".tmp", p)
    with open(OUT_MANIFEST_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    os.replace(OUT_MANIFEST_PATH + ".tmp", OUT_MANIFEST_PATH)
    print(
        f"[OK] Bangumi manhua/manhwa backfill: +{added} matches, "
        f"with_bangumi={manifest['with_bangumi']}/{len(scored)}, multi={manifest['multi_platform_titles']}/{len(scored)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
