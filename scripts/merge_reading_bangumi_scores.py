"""Merge newly cached Bangumi scores from data/reading_raw_cache.json into reading_catalog.json without dropping ABSA/creator fields."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
PUB_RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
DATA_RC_PATH = ROOT / "data" / "reading_catalog.json"
MANIFEST_PATH = ROOT / "public" / "data" / "reading_manifest.json"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    bgm = raw.get("bangumi") or {}
    rc = json.loads(PUB_RC_PATH.read_text(encoding="utf-8"))

    added = 0
    by_cat: Dict[str, int] = {}
    for it in rc:
        plats = dict(it.get("platforms") or {})
        if "bangumi" in plats and float((plats["bangumi"] or {}).get("score") or 0) > 0:
            continue
        aid = str(it.get("anilist_id") or it["id"])
        rid = str(it["id"])
        ent = bgm.get(aid) if isinstance(bgm.get(aid), dict) else bgm.get(rid)
        if not isinstance(ent, dict):
            continue
        sc = float(ent.get("score") or 0)
        votes = int(ent.get("votes") or 0)
        if 1.0 <= sc <= 10.0 and votes > 0:
            plats["bangumi"] = {"score": round(sc, 2), "votes": votes}
            it["platforms"] = plats
            added += 1
            cat = str(it.get("reading_category") or "unknown")
            by_cat[cat] = by_cat.get(cat, 0) + 1

    scored = score_reading_catalog(rc)
    # Keep keys stable & compact JSON
    payload = json.dumps(scored, ensure_ascii=False, separators=(",", ":"))
    for p in (PUB_RC_PATH, DATA_RC_PATH):
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(payload, encoding="utf-8")
        os.replace(tmp, p)

    cat_counts: Dict[str, int] = {c: 0 for c in READING_CATEGORIES}
    for x in scored:
        cat_counts[x["reading_category"]] = cat_counts.get(x["reading_category"], 0) + 1
    manifest: Dict[str, Any] = {
        "total_titles": len(scored),
        "categories": cat_counts,
        "linked_anime_adaptations": sum(1 for x in scored if x.get("anime_adaptation")),
        "multi_platform_titles": sum(1 for x in scored if len(x.get("observed_platforms") or []) >= 2),
        "with_bangumi": sum(1 for x in scored if "bangumi" in (x.get("observed_platforms") or [])),
        "with_mangadex": sum(1 for x in scored if "mangadex" in (x.get("observed_platforms") or [])),
        "with_shikimori": sum(1 for x in scored if "shikimori" in (x.get("observed_platforms") or [])),
        "with_ru": sum(1 for x in scored if x.get("ru")),
    }
    tmp_m = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_m.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_m, MANIFEST_PATH)
    print(f"[OK] Merged +{added} Bangumi scores ({by_cat}) -> with_bangumi={manifest['with_bangumi']}/{manifest['total_titles']}, multi={manifest['multi_platform_titles']}")


if __name__ == "__main__":
    main()
