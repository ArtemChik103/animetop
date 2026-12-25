"""
Build cross-media Reading vs Anime Era Evolution report from existing catalogs (0 API calls!).
Compares mean Honest CQI and volume by 5-year / decade buckets across:
  anime, manga, light_novel, manhwa, manhua, web_novel
Writes public/data/reading_era_evolution_report.json.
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
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_era_evolution_report.json")
CATEGORIES = ("anime", "manga", "light_novel", "manhwa", "manhua", "web_novel")


def _decade_label(y: int) -> str:
    if y < 1990:
        return "1960–89"
    if y < 2000:
        return "1990s"
    if y < 2010:
        return "2000s"
    if y < 2015:
        return "2010–14"
    if y < 2020:
        return "2015–19"
    return "2020–26"


DECADE_ORDER = ["1960–89", "1990s", "2000s", "2010–14", "2015–19", "2020–26"]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    anime: List[Dict[str, Any]] = json.load(open(ANIME_PATH, encoding="utf-8"))

    buckets: Dict[str, Dict[str, List[float]]] = {d: defaultdict(list) for d in DECADE_ORDER}
    counts_by_cat: Dict[str, int] = defaultdict(int)

    for it in anime:
        yr = it.get("year")
        sc = it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi")
        if not yr or sc is None:
            continue
        yi = int(yr)
        if 1960 <= yi <= 2026:
            buckets[_decade_label(yi)]["anime"].append(float(sc))
            counts_by_cat["anime"] += 1

    for it in reading:
        yr = it.get("year") or it.get("start_year")
        sc = it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi")
        cat = str(it.get("reading_category") or "")
        if not yr or sc is None or cat not in CATEGORIES:
            continue
        yi = int(yr)
        if 1960 <= yi <= 2026:
            buckets[_decade_label(yi)][cat].append(float(sc))
            counts_by_cat[cat] += 1

    rows: List[Dict[str, Any]] = []
    for d in DECADE_ORDER:
        row: Dict[str, Any] = {"era": d, "series": {}}
        for cat in CATEGORIES:
            vals = buckets[d].get(cat) or []
            if vals:
                row["series"][cat] = {
                    "n": len(vals),
                    "mean_cqi": round(sum(vals) / len(vals), 3),
                }
            else:
                row["series"][cat] = {"n": 0, "mean_cqi": None}
        rows.append(row)

    peaks: Dict[str, Any] = {}
    for cat in CATEGORIES:
        elig = [
            (r["era"], r["series"][cat]["mean_cqi"], r["series"][cat]["n"])
            for r in rows
            if r["series"][cat]["n"] >= 3 and r["series"][cat]["mean_cqi"] is not None
        ]
        if elig:
            best = max(elig, key=lambda t: t[1])
            peaks[cat] = {"era": best[0], "mean_cqi": best[1], "n": best[2]}

    payload = {
        "categories": list(CATEGORIES),
        "counts": {k: counts_by_cat.get(k, 0) for k in CATEGORIES},
        "peaks": peaks,
        "eras": rows,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Reading vs Anime era evolution ({len(rows)} eras, peaks={len(peaks)}) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
