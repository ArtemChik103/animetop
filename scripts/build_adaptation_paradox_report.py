"""
Build 'Adaptation Paradox' studio AND director cross-media report from Reading Edition
linked anime adaptations joined with catalog_index.json and anilist_staff_cache.json
(zero synthetic data). Writes public/data/adaptation_paradox_report.json.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
ANIME_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
STAFF_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "adaptation_paradox_report.json")


def _build_group_stats(
    groups: Dict[str, List[Dict[str, Any]]],
    key_name: str,
    min_n: int = 2,
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for name, rows in groups.items():
        if len(rows) < min_n:
            continue
        mean_d = sum(r["delta"] for r in rows) / len(rows)
        wins = sum(1 for r in rows if r["delta"] > 0)
        out.append({
            key_name: name,
            "n": len(rows),
            "mean_delta": round(mean_d, 3),
            "anime_wins": wins,
            "source_wins": len(rows) - wins,
            "examples": sorted(rows, key=lambda x: -x["delta"])[:3],
        })
    return sorted(out, key=lambda s: -s["mean_delta"])


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    anime: List[Dict[str, Any]] = json.load(open(ANIME_PATH, encoding="utf-8"))
    staff_cache: Dict[str, Any] = json.load(open(STAFF_PATH, encoding="utf-8")) if os.path.exists(STAFF_PATH) else {}
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime}

    by_studio: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_director: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_cat: Dict[str, List[float]] = defaultdict(list)
    for it in reading:
        ad = it.get("anime_adaptation")
        if not isinstance(ad, dict) or ad.get("cqi_rank") is None or it.get("cqi_rank") is None:
            continue
        mid = str(ad.get("mal_id") or "")
        an = anime_by_mal.get(mid)
        delta = round(float(ad["cqi_rank"]) - float(it["cqi_rank"]), 3)
        by_cat[str(it.get("reading_category") or "other")].append(delta)
        row_obj = {
            "reading_id": it["id"],
            "mal_id": mid,
            "en": it.get("en"),
            "ru": it.get("ru") or "",
            "cat": it.get("reading_category"),
            "src_cqi": round(float(it["cqi_rank"]), 3),
            "anime_cqi": round(float(ad["cqi_rank"]), 3),
            "delta": delta,
        }
        studio = str((an or {}).get("studio") or ad.get("studio") or "").strip()
        if studio and studio.lower() not in ("unknown", "none", "n/a"):
            by_studio[studio].append(row_obj)
        st_ent = staff_cache.get(mid) or {}
        if isinstance(st_ent, dict):
            seen_d: set[str] = set()
            for d_name in st_ent.get("directors") or []:
                dn = str(d_name or "").strip()
                if dn and dn not in seen_d:
                    seen_d.add(dn)
                    by_director[dn].append(row_obj)

    studios_sorted = _build_group_stats(by_studio, "studio", min_n=2)
    directors_sorted = _build_group_stats(by_director, "director", min_n=2)
    cat_summary = [
        {
            "category": k,
            "n": len(vs),
            "mean_delta": round(sum(vs) / len(vs), 3),
            "anime_win_pct": round(100.0 * sum(1 for v in vs if v > 0) / len(vs), 1),
        }
        for k, vs in sorted(by_cat.items(), key=lambda kv: -len(kv[1]))
    ]
    payload = {
        "total_pairs": sum(len(vs) for vs in by_cat.values()),
        "studios_with_2plus_pairs": len(studios_sorted),
        "best_adapters": studios_sorted[:10],
        "source_stronger_studios": sorted(studios_sorted, key=lambda s: s["mean_delta"])[:10],
        "directors_with_2plus_pairs": len(directors_sorted),
        "best_directors": directors_sorted[:10],
        "source_stronger_directors": sorted(directors_sorted, key=lambda s: s["mean_delta"])[:10],
        "by_category": cat_summary,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] Adaptation paradox report: {payload['total_pairs']} pairs, "
        f"{len(studios_sorted)} studios, {len(directors_sorted)} directors (>=2 pairs) -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
