"""
Strictly Exogenous Strategy-Proof Aggregation (Moulin Generalized Median Voter Rule).

Follows Moulin's Theorem (1980):
Credibility weights w_i depend EXCLUSIVELY on exogenous signals (community helpfulness,
analytical text length, reaction-bait status) and NEVER inspect reported ballot values x_i.
"""

import math
from typing import Any, Dict, List, Optional

from .student_bayes import effective_reaction_helpful_count


def compute_reviewer_truthfulness_weight(
    helpful_count: int = 0,
    text_length: int = 0,
    is_funny_dominated: bool = False,
    reactions: Optional[Dict[str, Any]] = None,
) -> float:
    """
    Strictly exogenous credibility weight w_i (independent of ballot score x_i):
    - Sublinear reward for substantive community reactions (analysis_2x_no_meme when available)
    - Bonus for substantive written analysis (>= 25 / >= 80 words)
    - Discount for reaction-bait / meme reviews (is_funny_dominated)
    """
    eff_helpful = (
        effective_reaction_helpful_count(
            {"helpful_count": helpful_count, "is_funny_dominated": is_funny_dominated, "reactions": reactions}
        )
        if reactions
        else (0 if is_funny_dominated else max(0, int(helpful_count)))
    )
    w = 1.0 + 0.15 * math.log1p(eff_helpful)
    if text_length >= 80:
        w += 0.20
    elif text_length >= 25:
        w += 0.10
    if is_funny_dominated:
        w *= 0.25
    return round(max(0.15, w), 3)


def moulin_generalized_median(
    scores: List[float],
    weights: Optional[List[float]] = None,
    phantom_anchors: Optional[List[float]] = None,
    default_anchor: float = 7.50,
) -> float:
    """
    Weighted Moulin Generalized Median with fixed exogenous phantom anchors.
    Group strategy-proof under single-peaked preferences when weights are exogenous.
    """
    clean_scores: List[float] = []
    clean_weights: List[float] = []
    for idx, s in enumerate(scores):
        if s is None:
            continue
        try:
            val = float(s)
        except (ValueError, TypeError):
            continue
        if math.isnan(val) or math.isinf(val):
            continue
        clean_scores.append(max(1.0, min(10.0, val)))
        if weights is not None and len(weights) == len(scores):
            clean_weights.append(max(1e-6, float(weights[idx])))

    n = len(clean_scores)
    if n == 0:
        return round(float(default_anchor), 3)

    if phantom_anchors is None:
        eff_anchor = max(1.0, min(10.0, float(default_anchor)))
        n_anchors = 3
        spread = 0.35
        phantom_anchors = [
            round(max(1.0, min(10.0, eff_anchor + spread * (i - 1))), 3)
            for i in range(n_anchors)
        ]

    if clean_weights and len(clean_weights) == n:
        avg_w = max(0.25, sum(clean_weights) / float(n))
        all_pairs = sorted(
            list(zip(clean_scores, clean_weights, strict=False)) + [(p, avg_w) for p in phantom_anchors],
            key=lambda x: x[0],
        )
        half_mass = sum(w for _, w in all_pairs) / 2.0
        cum = 0.0
        for val, w in all_pairs:
            cum += w
            if cum >= half_mass:
                return round(float(val), 3)
        return round(float(all_pairs[-1][0]), 3)

    combined = sorted(clean_scores + phantom_anchors)
    mid = len(combined) // 2
    if len(combined) % 2 == 1:
        return round(float(combined[mid]), 3)
    return round(float((combined[mid - 1] + combined[mid]) / 2.0), 3)


def aggregate_strategy_proof_score(
    scores: List[float],
    reviews: Optional[List[Dict[str, Any]]] = None,
    prior_mean: float = 7.50,
    extra_scores: Optional[List[float]] = None,
) -> Dict[str, Any]:
    """Computes weighted generalized median summary (note: helpful_count is a proxy weight, not strictly exogenous)."""
    clean_scores = [float(s) for s in scores if s is not None and not math.isnan(float(s))]
    clean_extra = [
        float(s) for s in (extra_scores or [])
        if s is not None and not math.isnan(float(s)) and 1.0 <= float(s) <= 10.0
    ]
    if not clean_scores and not clean_extra:
        return {
            "moulin_median": prior_mean,
            "strategy_proof_score": prior_mean,
            "truthful_weighted_score": prior_mean,
            "damping_delta": 0.0,
            "strategy_proof_status": "Недостаточно рецензий",
        }

    weights: List[float] = []
    if reviews and len(reviews) == len(clean_scores):
        for r in reviews:
            txt = str(r.get("text") or "")
            is_funny = bool(r.get("is_funny_dominated", False))
            h_cnt = effective_reaction_helpful_count(r)
            weights.append(
                compute_reviewer_truthfulness_weight(
                    helpful_count=h_cnt,
                    text_length=len(txt.split()),
                    is_funny_dominated=is_funny,
                    reactions=r.get("reactions") if isinstance(r.get("reactions"), dict) else None,
                )
            )
    else:
        weights = [1.0] * len(clean_scores)

    if clean_extra:
        clean_scores = clean_scores + clean_extra
        weights = weights + [1.0] * len(clean_extra)

    raw_mean = sum(clean_scores) / len(clean_scores)

    sum_w = sum(weights)
    w_mean = sum(s * w for s, w in zip(clean_scores, weights, strict=False)) / max(1e-6, sum_w)
    moulin_val = moulin_generalized_median(clean_scores, weights=weights, default_anchor=prior_mean)

    return {
        "raw_mean": round(raw_mean, 3),
        "moulin_median": moulin_val,
        "truthful_weighted_score": round(w_mean, 3),
        "strategy_proof_score": moulin_val,
        "damping_delta": round(moulin_val - raw_mean, 3),
        "strategy_proof_status": "Взвешенная медиана Мулена (proxy-веса)",
    }
