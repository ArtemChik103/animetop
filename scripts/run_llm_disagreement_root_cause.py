"""
Root-cause audit of Qwen vs Gemini blind ABSA disagreement across BOTH corpora:
  - Anime (~3,390 dual-model titles in catalog_index.json)
  - Reading Edition (~708 active dual-model titles in reading_catalog.json)

Measures:
  1. Disagreement distribution (MAE <=0.5, 0.5-1.0, 1.0-1.5, >1.5) and top drivers.
  2. Breakdown by review-count bucket, decade, confidence tier, primary genre, and review-bombing status.
  3. Downstream validity ablation: does excluding/downweighting high-disagreement titles
     (|Qwen - Gemini| > 1.5) improve Spearman rho(ABSA, rev_adj) and inter-model agreement?

Outputs: public/data/absa_disagreement_root_cause.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent.parent
ANIME_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
OUT_PATH = BASE_DIR / "public" / "data" / "absa_disagreement_root_cause.json"


def _spearman(xs: List[float], ys: List[float]) -> float:
    if len(xs) < 10:
        return 0.0
    res = spearmanr(xs, ys)
    val = float(res.statistic) if hasattr(res, "statistic") else float(res[0])
    return round(val, 4) if np.isfinite(val) else 0.0


def _review_bucket(n_revs: int) -> str:
    if n_revs <= 0:
        return "0/unknown"
    if n_revs < 10:
        return "1-9"
    if n_revs < 30:
        return "10-29"
    if n_revs < 100:
        return "30-99"
    return "100+"


def _decade_bucket(year: Any) -> str:
    try:
        y = int(year)
    except (TypeError, ValueError):
        return "unknown"
    if y < 1990:
        return "1960-1989"
    if y < 2000:
        return "1990-1999"
    if y < 2010:
        return "2000-2009"
    if y < 2020:
        return "2010-2019"
    return "2020-2026"


def _group_stats(rows: List[Dict[str, Any]], key: str, min_n: int = 10) -> List[Dict[str, Any]]:
    buckets: Dict[str, List[float]] = {}
    for r in rows:
        buckets.setdefault(str(r[key]), []).append(float(r["mae"]))
    out: List[Dict[str, Any]] = []
    for label, vals in buckets.items():
        if len(vals) < min_n:
            continue
        arr = np.array(vals, dtype=float)
        out.append({
            "bucket": label,
            "n": len(vals),
            "mean_mae": round(float(np.mean(arr)), 4),
            "median_mae": round(float(np.median(arr)), 4),
            "pct_gt_1_0": round(float(np.mean(arr > 1.0) * 100.0), 1),
            "pct_gt_1_5": round(float(np.mean(arr > 1.5) * 100.0), 1),
        })
    out.sort(key=lambda d: (-d["mean_mae"], -d["n"]))
    return out


def _distribution(maes: List[float]) -> Dict[str, Any]:
    arr = np.array(maes, dtype=float)
    n = len(arr)
    return {
        "n": n,
        "mean": round(float(np.mean(arr)), 4),
        "median": round(float(np.median(arr)), 4),
        "p90": round(float(np.quantile(arr, 0.90)), 4),
        "lte_0_5": int(np.sum(arr <= 0.5)),
        "b_0_5_1_0": int(np.sum((arr > 0.5) & (arr <= 1.0))),
        "b_1_0_1_5": int(np.sum((arr > 1.0) & (arr <= 1.5))),
        "gt_1_5": int(np.sum(arr > 1.5)),
        "pct_gt_1_5": round(float(np.mean(arr > 1.5) * 100.0), 2),
    }


def _absa_mean(aspects: Any) -> float | None:
    if not isinstance(aspects, dict):
        return None
    vals = []
    for v in aspects.values():
        sc = v.get("score") if isinstance(v, dict) else v
        if isinstance(sc, (int, float)) and sc > 0:
            vals.append(float(sc))
    return sum(vals) / len(vals) if vals else None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    anime: List[Dict[str, Any]] = json.loads(ANIME_PATH.read_text(encoding="utf-8"))
    reading: List[Dict[str, Any]] = json.loads(READING_PATH.read_text(encoding="utf-8"))

    a_rows: List[Dict[str, Any]] = []
    for x in anime:
        mae = x.get("absa_disagreement")
        if not isinstance(mae, (int, float)):
            continue
        asp_m = _absa_mean(x.get("aspects"))
        n_revs = int(x.get("n_revs") or 0)
        tl = x.get("rating_timeline")
        if n_revs <= 0 and isinstance(tl, list):
            n_revs = sum(int(pt.get("count") or 0) for pt in tl if isinstance(pt, dict))
        a_rows.append({
            "id": str(x.get("mal_id") or x.get("id")),
            "en": str(x.get("en") or ""),
            "mae": float(mae),
            "rev_bucket": _review_bucket(n_revs),
            "n_revs": n_revs,
            "decade": _decade_bucket(x.get("year")),
            "conf": str(x.get("confidence_tier") or "medium"),
            "genre": str(x.get("primary_genre") or "Unknown"),
            "bombed": "review_bombed" if x.get("is_review_bombed") else "normal",
            "absa_mean": asp_m,
            "rev_adj": float(x["rev_adj"]) if isinstance(x.get("rev_adj"), (int, float)) else None,
            "mal_score": float(x["mal_score"]) if isinstance(x.get("mal_score"), (int, float)) else None,
        })

    # Correlation between disagreement and key numeric predictors
    revs_pair: Tuple[List[float], List[float]] = (
        [float(np.log1p(r["n_revs"])) for r in a_rows if r["n_revs"] > 0],
        [r["mae"] for r in a_rows if r["n_revs"] > 0],
    )
    abs_rev_pair = (
        [abs(float(r["rev_adj"])) for r in a_rows if r["rev_adj"] is not None],
        [r["mae"] for r in a_rows if r["rev_adj"] is not None],
    )

    # Validity ablation: full vs <=1.5 vs <=1.0
    validity: Dict[str, Any] = {}
    for label, thr in (("all", 99.0), ("mae_lte_1_5", 1.5), ("mae_lte_1_0", 1.0)):
        sub = [r for r in a_rows if r["mae"] <= thr and r["absa_mean"] is not None and r["rev_adj"] is not None]
        sub_m = [r for r in sub if r["mal_score"] is not None]
        validity[label] = {
            "n": len(sub),
            "rho_absa_vs_rev_adj": _spearman([float(r["absa_mean"]) for r in sub], [float(r["rev_adj"]) for r in sub]),
            "rho_absa_vs_mal": _spearman([float(r["absa_mean"]) for r in sub_m], [float(r["mal_score"]) for r in sub_m]),
        }

    # Reading Edition root-cause summary
    r_rows: List[Dict[str, Any]] = []
    for x in reading:
        mae = x.get("absa_disagreement")
        if not isinstance(mae, (int, float)) or int(x.get("absa_active_models") or 0) < 2:
            continue
        r_rows.append({
            "id": str(x.get("id")),
            "en": str(x.get("en") or ""),
            "mae": float(mae),
            "category": str(x.get("reading_category") or "unknown"),
            "conf": str(x.get("confidence_tier") or "medium"),
            "decade": _decade_bucket(x.get("year")),
        })

    top_outliers_anime = [
        {"id": r["id"], "en": r["en"], "mae": round(r["mae"], 3), "genre": r["genre"], "n_revs": r["n_revs"], "bombed": r["bombed"] == "review_bombed"}
        for r in sorted(a_rows, key=lambda d: -d["mae"])[:12]
    ]
    top_outliers_reading = [
        {"id": r["id"], "en": r["en"], "mae": round(r["mae"], 3), "category": r["category"]}
        for r in sorted(r_rows, key=lambda d: -d["mae"])[:8]
    ]

    report = {
        "anime": {
            "distribution": _distribution([r["mae"] for r in a_rows]),
            "rho_mae_vs_log_reviews": _spearman(revs_pair[0], revs_pair[1]),
            "rho_mae_vs_abs_rev_adj": _spearman(abs_rev_pair[0], abs_rev_pair[1]),
            "by_review_bucket": _group_stats(a_rows, "rev_bucket", min_n=5),
            "by_decade": _group_stats(a_rows, "decade", min_n=5),
            "by_confidence": _group_stats(a_rows, "conf", min_n=5),
            "by_genre_worst": _group_stats(a_rows, "genre", min_n=25)[:10],
            "by_bombing": _group_stats(a_rows, "bombed", min_n=5),
            "validity_ablation": validity,
            "top_outliers": top_outliers_anime,
        },
        "reading": {
            "distribution": _distribution([r["mae"] for r in r_rows]),
            "by_category": _group_stats(r_rows, "category", min_n=5),
            "by_confidence": _group_stats(r_rows, "conf", min_n=5),
            "top_outliers": top_outliers_reading,
        },
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    ad = report["anime"]["distribution"]
    rd = report["reading"]["distribution"]
    print(
        f"[OK] Disagreement root-cause audit: Anime n={ad['n']} mean={ad['mean']} >1.5={ad['gt_1_5']} ({ad['pct_gt_1_5']}%), "
        f"rho(MAE, log_revs)={report['anime']['rho_mae_vs_log_reviews']} | "
        f"Reading n={rd['n']} mean={rd['mean']} >1.5={rd['gt_1_5']} ({rd['pct_gt_1_5']}%)"
    )


if __name__ == "__main__":
    main()
