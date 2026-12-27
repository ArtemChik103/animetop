"""
Deterministic bias audit comparing MAL page-1 `sort=suggested` vs `sort=newest`
across all paired capped (==20 reviews) anime titles from committed .json.gz caches.
Proves why numeric rev_adj & timelines must exclude `sort=suggested` engagement bait.
Writes public/data/mal_sort_bias_report.json.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import statistics
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPP_GZ = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json.gz")
NEWEST_GZ = os.path.join(BASE_DIR, "data", "mal_reviews_newest_cache.json.gz")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "mal_sort_bias_report.json")


def _mean_score(revs: List[Dict[str, Any]]) -> float | None:
    vals = [float(r["score"]) for r in revs if isinstance(r, dict) and r.get("score") is not None and 1.0 <= float(r["score"]) <= 10.0]
    return (sum(vals) / len(vals)) if len(vals) >= 5 else None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    supp = json.load(gzip.open(SUPP_GZ, "rt", encoding="utf-8"))
    newest = json.load(gzip.open(NEWEST_GZ, "rt", encoding="utf-8"))
    cat = json.load(open(CATALOG_PATH, encoding="utf-8"))
    by_id = {str(x.get("mal_id") or x.get("id")): x for x in cat}

    rows: List[Dict[str, Any]] = []
    for mid, s_revs in supp.items():
        if mid not in newest or not isinstance(s_revs, list) or len(s_revs) != 20:
            continue
        it = by_id.get(mid)
        if not it or not it.get("mal_score"):
            continue
        m_sug = _mean_score(s_revs)
        m_new = _mean_score(newest[mid])
        if m_sug is None or m_new is None:
            continue
        mal = float(it["mal_score"])
        rows.append({
            "mal_id": mid,
            "en": str(it.get("en") or mid),
            "mal_score": round(mal, 2),
            "suggested_mean": round(m_sug, 2),
            "newest_mean": round(m_new, 2),
            "diff_suggested": round(m_sug - mal, 3),
            "diff_newest": round(m_new - mal, 3),
            "gap_newest_minus_suggested": round(m_new - m_sug, 3),
        })

    ds = [r["diff_suggested"] for r in rows]
    dn = [r["diff_newest"] for r in rows]
    std_sug = statistics.pstdev(ds) if ds else 0.0
    std_new = statistics.pstdev(dn) if dn else 0.0
    std_change_pct = ((std_new - std_sug) / max(1e-9, std_sug)) * 100.0
    gt1_sug = sum(1 for v in ds if abs(v) > 1.0)
    gt1_new = sum(1 for v in dn if abs(v) > 1.0)
    rmse_sug = math.sqrt(sum(v * v for v in ds) / max(1, len(ds)))
    rmse_new = math.sqrt(sum(v * v for v in dn) / max(1, len(dn)))

    # Highlight canonical famous titles if present + largest absolute corrections
    spotlight_ids = {"52991", "4224", "227", "1943"}  # Frieren, Toradora!, FLCL, Paprika
    spotlight = [r for r in rows if r["mal_id"] in spotlight_ids]
    spotlight.sort(key=lambda r: r["diff_suggested"])
    worst_sug = sorted(rows, key=lambda r: abs(r["diff_suggested"]) - abs(r["diff_newest"]), reverse=True)[:8]

    report = {
        "n_paired_capped_titles": len(rows),
        "suggested": {
            "mean_bias_vs_mal": round(sum(ds) / max(1, len(ds)), 4),
            "std_vs_mal": round(std_sug, 4),
            "rmse_vs_mal": round(rmse_sug, 4),
            "gt_1_count": gt1_sug,
            "gt_1_pct": round(100.0 * gt1_sug / max(1, len(rows)), 1),
        },
        "newest": {
            "mean_bias_vs_mal": round(sum(dn) / max(1, len(dn)), 4),
            "std_vs_mal": round(std_new, 4),
            "rmse_vs_mal": round(rmse_new, 4),
            "gt_1_count": gt1_new,
            "gt_1_pct": round(100.0 * gt1_new / max(1, len(rows)), 1),
        },
        "std_reduction_pct": round(std_change_pct, 1),
        "rmse_reduction_pct": round(((rmse_new - rmse_sug) / max(1e-9, rmse_sug)) * 100.0, 1),
        "spotlight_examples": spotlight,
        "largest_bias_corrections": worst_sug,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] MAL sort bias audit (n={len(rows)}): suggested std={std_sug:.3f} (|d|>1: {gt1_sug}) "
        f"-> newest std={std_new:.3f} (|d|>1: {gt1_new}), std change={std_change_pct:+.1f}%",
        flush=True,
    )


if __name__ == "__main__":
    main()
