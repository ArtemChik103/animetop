"""
Build multi-decade historical anime evolution dataset (1970–2026) from catalog_index.json.
Computes both per-year and 5-year era bucket summaries:
  - title count, mean MAL, mean CQI, mean rev_adj, East-West z gap
  - low-confidence share, 5/5 platform share, mean episodes, top studio
Writes public/data/era_evolution_report.json (consumed by /insights/ & /en/insights/).
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "era_evolution_report.json")


def _summarize(rows: List[Dict[str, Any]], label: str, sort_key: int) -> Dict[str, Any]:
    n = len(rows)
    mals = [float(r["mal_score"]) for r in rows if r.get("mal_score") is not None]
    cqis = [float(r.get("cqi_rank") or r.get("cqi") or 0.0) for r in rows if (r.get("cqi_rank") or r.get("cqi")) is not None]
    revs = [float(r["rev_adj"]) for r in rows if r.get("rev_adj") is not None]
    eps = [int(r["episodes"]) for r in rows if r.get("episodes") and 0 < int(r["episodes"]) <= 200]
    ew = []
    for r in rows:
        c = r.get("cultural") or {}
        if c.get("z_east") is not None and c.get("z_west") is not None:
            ew.append(float(c["z_east"]) - float(c["z_west"]))
    low_n = sum(1 for r in rows if r.get("confidence_tier") == "low")
    high_n = sum(1 for r in rows if r.get("confidence_tier") == "high")
    p5_n = sum(1 for r in rows if len(((r.get("cultural") or {}).get("observed_platforms")) or []) >= 5)
    p4_n = sum(1 for r in rows if len(((r.get("cultural") or {}).get("observed_platforms")) or []) >= 4)
    st_cnt = Counter(
        str(r.get("studio")).strip()
        for r in rows
        if r.get("studio") and str(r.get("studio")).strip().lower() not in ("unknown", "none", "n/a", "")
    )
    top_studio = st_cnt.most_common(1)[0][0] if st_cnt else ""
    top_studio_n = st_cnt.most_common(1)[0][1] if st_cnt else 0
    return {
        "label": label,
        "sort_key": sort_key,
        "n": n,
        "mean_mal": round(sum(mals) / len(mals), 3) if mals else None,
        "mean_cqi": round(sum(cqis) / len(cqis), 3) if cqis else None,
        "mean_rev_adj": round(sum(revs) / len(revs), 4) if revs else None,
        "mean_east_minus_west_z": round(sum(ew) / len(ew), 3) if ew else None,
        "low_conf_pct": round(100.0 * low_n / n, 1) if n else 0.0,
        "high_conf_pct": round(100.0 * high_n / n, 1) if n else 0.0,
        "p5_pct": round(100.0 * p5_n / n, 1) if n else 0.0,
        "p4_plus_pct": round(100.0 * p4_n / n, 1) if n else 0.0,
        "mean_episodes": round(sum(eps) / len(eps), 1) if eps else None,
        "top_studio": top_studio,
        "top_studio_n": top_studio_n,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    by_year: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    by_5y: Dict[int, List[Dict[str, Any]]] = defaultdict(list)

    for r in catalog:
        yr = r.get("year")
        if not yr:
            continue
        yi = int(yr)
        if yi < 1960 or yi > 2026:
            continue
        by_year[yi].append(r)
        by_5y[(yi // 5) * 5].append(r)

    years = [_summarize(by_year[y], str(y), y) for y in sorted(by_year)]
    buckets = [_summarize(by_5y[b], f"{b}–{min(b + 4, 2026)}", b) for b in sorted(by_5y)]
    payload = {
        "total_titles": len(catalog),
        "span_min": min(by_year) if by_year else None,
        "span_max": max(by_year) if by_year else None,
        "year_count": len(years),
        "years": years,
        "buckets_5y": buckets,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Era evolution report ({payload['span_min']}–{payload['span_max']}, {len(years)} years, {len(buckets)} 5y buckets) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
