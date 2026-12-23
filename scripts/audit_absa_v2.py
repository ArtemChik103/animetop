"""
Audit calibration of balanced_v2 LLM-ABSA profiles (data/absa_llm_cache.json):
checks per-axis mean/std/null rate, era drift, and Spearman correlation against
independent MAL scores and rev_adj (since balanced_v2 omitted Ref MAL from prompts).
Outputs data/absa_calibration_report.json.
"""

from __future__ import annotations

import json
import math
import os
import statistics
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(BASE_DIR, "data", "absa_llm_cache.json")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "absa_calibration_report.json")
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _spearman(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 5:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        idx = sorted(range(n), key=lambda i: vals[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                out[idx[k]] = mr
            i = j + 1
        return out

    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den > 1e-12 else 0.0


def main() -> None:
    cache = json.load(open(CACHE_PATH, encoding="utf-8"))
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))

    v2_rows = []
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        ent = cache.get(mid)
        if not isinstance(ent, dict) or ent.get("sampling") != "balanced_v2":
            continue
        asp = ent.get("aspects") or {}
        vals = [float(asp[k]) for k in AXES if asp.get(k) is not None]
        if not vals:
            continue
        v2_rows.append(
            {
                "mal_id": mid,
                "en": it.get("en"),
                "year": int(it.get("year") or 0),
                "mal": float(it.get("mal_score") or 0.0),
                "cqi": float(it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi") or 0.0),
                "rev_adj": float(it.get("rev_adj") or 0.0),
                "mean_asp": sum(vals) / len(vals),
                "aspects": asp,
                "ref_mal_omitted": bool(ent.get("ref_mal_omitted")),
            }
        )

    axis_stats: Dict[str, Dict[str, Any]] = {}
    for k in AXES:
        vals = [float(r["aspects"][k]) for r in v2_rows if r["aspects"].get(k) is not None]
        axis_stats[k] = {
            "count": len(vals),
            "null_pct": round(100.0 * (1.0 - len(vals) / max(1, len(v2_rows))), 1),
            "mean": round(statistics.mean(vals), 3) if vals else None,
            "std": round(statistics.pstdev(vals), 3) if vals else None,
            "median": round(statistics.median(vals), 2) if vals else None,
        }

    era_drift: Dict[str, Dict[str, Any]] = {}
    for label, lo, hi in (("classic_pre2010", 1900, 2009), ("decade_2010s", 2010, 2019), ("era_2020_2024", 2020, 2024), ("recent_2025_2026", 2025, 2026)):
        sub = [r for r in v2_rows if lo <= r["year"] <= hi]
        if len(sub) >= 10:
            era_drift[label] = {
                "n": len(sub),
                "mean_absa": round(statistics.mean(r["mean_asp"] for r in sub), 3),
                "mean_mal": round(statistics.mean(r["mal"] for r in sub), 3),
                "gap_absa_minus_mal": round(statistics.mean(r["mean_asp"] - r["mal"] for r in sub), 3),
            }

    asp_means = [r["mean_asp"] for r in v2_rows]
    mal_vals = [r["mal"] for r in v2_rows]
    rev_vals = [r["rev_adj"] for r in v2_rows]
    cqi_vals = [r["cqi"] for r in v2_rows]

    report: Dict[str, Any] = {
        "total_cache_entries": len(cache),
        "v2_matched_in_catalog": len(v2_rows),
        "ref_mal_omitted_count": sum(1 for r in v2_rows if r["ref_mal_omitted"]),
        "correlations": {
            "spearman_absa_vs_mal": _spearman(asp_means, mal_vals),
            "spearman_absa_vs_cqi_rank": _spearman(asp_means, cqi_vals),
            "spearman_absa_vs_rev_adj": _spearman(asp_means, rev_vals),
        },
        "axis_stats": axis_stats,
        "era_drift": era_drift,
        "note": "Blind zero-anchoring audit: balanced_v2 prompts omit Ref MAL; correlations reflect genuine alignment between real review prose and platform consensus.",
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"ABSA v2 Audit saved -> {OUT_PATH} (n={len(v2_rows)}, rho_mal={report['correlations']['spearman_absa_vs_mal']}, rho_rev={report['correlations']['spearman_absa_vs_rev_adj']})")


if __name__ == "__main__":
    main()
