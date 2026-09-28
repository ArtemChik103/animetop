"""
Adaptive Bayesian Composite Quality Index (CQI 2.0) Model.
Provides robust rating calculation, polarization index (sigma),
helpfulness-weighted scoring, and outlier filtering.
"""

import math
from typing import List, Tuple, Dict, Any, Optional


def calculate_cqi_weights(n_revs: int) -> Tuple[float, float, float]:
    """
    Computes adaptive Bayesian weights based on sample size N of reviews.
    
    Formula:
        W_rev(N) = 0.25 + 0.40 * (N / (N + 10))
        W_mal(N) = 0.90 - W_rev(N)
        W_appr = 0.10
    
    Guarantees:
        W_mal + W_rev + W_appr == 1.00 for any N >= 0.
    """
    if n_revs <= 0:
        return 0.90, 0.00, 0.10
    
    w_rev = round(0.25 + 0.40 * (float(n_revs) / (float(n_revs) + 10.0)), 4)
    w_mal = round(0.90 - w_rev, 4)
    w_appr = 0.10
    return w_mal, w_rev, w_appr


def calculate_cqi(mal_score: float, rev_score: float, approval: float, n_revs: int) -> float:
    """
    Calculates the final CQI 2.0 metric.
    
    CQI = W_mal * MAL + W_rev * Rev + 0.10 * (Approval / 10.0)
    """
    w_mal, w_rev, w_appr = calculate_cqi_weights(n_revs)
    cqi = w_mal * mal_score + w_rev * rev_score + w_appr * (approval / 10.0)
    return round(cqi, 3)


def calculate_sigma(scores: List[float]) -> Tuple[float, str, str]:
    """
    Calculates the standard deviation (polarization index sigma) of review scores.
    
    Returns:
        (sigma, consensus_status, consensus_type)
        consensus_type: 'high' (<= 0.90), 'mid' (0.91..1.40), 'polar' (> 1.40)
    """
    if not scores or len(scores) < 2:
        return 0.85, "Высокий консенсус", "high"
    
    mean = sum(scores) / len(scores)
    variance = sum((s - mean) ** 2 for s in scores) / len(scores)
    sigma = round(math.sqrt(variance), 2)
    
    if sigma <= 0.90:
        return sigma, "Высокий консенсус", "high"
    elif sigma <= 1.40:
        return sigma, "Умеренный разброс", "mid"
    else:
        return sigma, "Поляризующий тайтл", "polar"


def calculate_trimmed_mean(scores: List[float], trim_ratio: float = 0.20) -> float:
    """
    Calculates robust trimmed mean, trimming extreme outliers (trolls/review bombers).
    """
    if not scores:
        return 0.0
    if len(scores) <= 4:
        return round(sum(scores) / len(scores), 2)
    
    sorted_scores = sorted(scores)
    k = max(1, int(len(sorted_scores) * trim_ratio))
    trimmed = sorted_scores[k:-k]
    if not trimmed:
        trimmed = sorted_scores
    return round(sum(trimmed) / len(trimmed), 2)


def calculate_helpfulness_weighted_mean(reviews: List[Dict[str, Any]]) -> float:
    """
    Calculates weighted review score considering reviewer helpfulness upvotes.
    
    Weight w_i = 1.0 + ln(1 + helpful_votes)
    """
    valid_reviews = [r for r in reviews if r.get("score") is not None or r.get("rating") is not None]
    if not valid_reviews:
        return 0.0
    
    total_w = 0.0
    weighted_sum = 0.0
    
    for r in valid_reviews:
        score = float(r.get("score") or r.get("rating", 0))
        helpful = int(r.get("helpful_count") or r.get("helpful", 0))
        w = 1.0 + math.log(1.0 + max(0, helpful))
        weighted_sum += score * w
        total_w += w
        
    return round(weighted_sum / total_w, 2) if total_w > 0 else 0.0
