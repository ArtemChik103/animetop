"""
Empirical Residual Quantile Uncertainty Intervals for Anime Quality Auditing.
Note: computed in-sample over observed review scores (not strict held-out split conformal),
so formal finite-sample distribution-free coverage guarantees are marked False.
"""

import math
from typing import Any, Dict, List, Optional


def compute_split_conformal_interval(
    scores: List[float],
    alpha: float = 0.05,
    predicted_center: Optional[float] = None,
) -> Dict[str, Any]:
    if not scores:
        c = predicted_center if predicted_center is not None else 7.5
        return {
            "alpha": alpha,
            "coverage_target": round(1.0 - alpha, 2),
            "center": round(c, 2),
            "interval": [round(max(1.0, c - 0.75), 2), round(min(10.0, c + 0.75), 2)],
            "empirical_coverage": 1.0,
            "margin": 0.75,
            "sample_size": 0,
        }

    n = len(scores)
    center = predicted_center if predicted_center is not None else sum(scores) / n
    residuals = sorted(abs(y - center) for y in scores)
    rank = math.ceil((n + 1) * (1.0 - alpha))
    rank_idx = min(n - 1, max(0, rank - 1))
    q_crit = residuals[rank_idx]
    if n <= 2 or q_crit < 0.15:
        q_crit = max(0.35, q_crit)

    low = round(max(1.0, center - q_crit), 2)
    high = round(min(10.0, center + q_crit), 2)
    covered = sum(1 for s in scores if low <= s <= high)

    return {
        "alpha": alpha,
        "coverage_target": round(1.0 - alpha, 2),
        "center": round(center, 2),
        "interval": [low, high],
        "empirical_coverage": round(covered / float(n), 3),
        "margin": round(q_crit, 2),
        "sample_size": n,
    }


def run_conformal_prediction_pipeline(
    title_data: Dict[str, Any],
    alpha: float = 0.05,
) -> Dict[str, Any]:
    revs = title_data.get("reviews", [])
    raw_scores = [float(r.get("score") or r.get("rating", 0)) for r in revs if (r.get("score") or r.get("rating"))]
    center = float(title_data.get("cqi") or title_data.get("mal_score") or 7.5)
    res_95 = compute_split_conformal_interval(raw_scores, alpha=alpha, predicted_center=center)
    res_90 = compute_split_conformal_interval(raw_scores, alpha=0.10, predicted_center=center)
    return {
        "conformal_interval_95": res_95["interval"],
        "conformal_interval_90": res_90["interval"],
        "margin_95": res_95["margin"],
        "coverage_guaranteed": False,
        "empirical_coverage": res_95["empirical_coverage"],
        "method": "in_sample_residual_quantile",
    }
