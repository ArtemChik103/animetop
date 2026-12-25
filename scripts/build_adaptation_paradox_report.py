"""
Build 'Adaptation Paradox' studio report from Reading Edition linked anime adaptations
and within-corpus z-scored ABSA deltas (zero synthetic data).
Writes public/data/adaptation_paradox_report.json.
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
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "adaptation_paradox_report.json")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    anime: List[Dict[str, Any]] = json.load(open(ANIME_PATH, encoding="utf-8"))
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime}

    by_studio: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_cat: Dict[str, List[float]] = defaultdict(list)
    for it in reading:
        ad = it.get("anime_adaptation")
        if not isinstance(ad, dict) or ad.get("cqi_rank") is None or it.get("cqi_rank") is None:
            continue
        mid = str(ad.get("mal_id") or "")
        an = anime_by_mal.get(mid)
        delta = round(float(ad["cqi_rank"]) - float(it["cqi_rank"]), 3)
        by_cat[str(it.get("reading_category") or "other")].append(delta)
        studio = str((an or {}).get("studio") or ad.get("studio") or "").strip()
        if not studio or studio.lower() in ("unknown", "none", "n/a"):
            continue
        by_studio[studio].append({
            "reading_id": it["id"],
            "mal_id": mid,
            "en": it.get("en"),
            "ru": it.get("ru") or "",
            "cat": it.get("reading_category"),
            "src_cqi": round(float(it["cqi_rank"]), 3),
            "anime_cqi": round(float(ad["cqi_rank"]), 3),
            "delta": delta,
        })

    studios: List[Dict[str, Any]] = []
    for st, rows in by_studio.items():
        if len(rows) < 2:
            continue
        mean_d = sum(r["delta"] for r in rows) / len(rows)
        wins = sum(1 for r in rows if r["delta"] > 0)
        studios.append({
            "studio": st,
            "n": len(rows),
            "mean_delta": round(mean_d, 3),
            "anime_wins": wins,
            "source_wins": len(rows) - wins,
            "examples": sorted(rows, key=lambda x: -x["delta"])[:3],
        })

    studios_sorted = sorted(studios, key=lambda s: -s["mean_delta"])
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
        "by_category": cat_summary,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Adaptation paradox report: {payload['total_pairs']} pairs, {len(studios_sorted)} studios (>=2 pairs) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
