"""Pure mathematical primitives for Honest CQI (bounds, baselines, robust spreads)."""

from __future__ import annotations

import math
from typing import List, Optional, Tuple


def expected_completion_baseline(episodes_total: Optional[int], format_type: str = "tv_series") -> float:
    """
    Smooth empirical completion curve fitted across 2,068 AniList entries:
    - movie_special: 0.982 (median across 419 movies/specials)
    - series/OVA/ONA: clip(0.9808 - 0.0327 * ln(1 + episodes), 0.72, 0.95)
    Eliminates discrete bucket step artifacts (e.g. 80 vs 81 episodes).
    """
    fmt = (format_type or "").lower()
    eps = max(1, int(episodes_total or 12))
    if "movie" in fmt or "special" in fmt or eps <= 1:
        return 0.982
    expected = 0.9808 - 0.0327 * math.log(1.0 + float(eps))
    return round(max(0.72, min(0.95, expected)), 4)


def smooth_bound(x: float, low: float = 1.0, high: float = 10.0, margin: float = 0.35) -> float:
    """
    Smooth C^1 soft-bounding near boundaries [low, high].
    For x in [low + margin, high - margin] (i.e. [1.35, 9.65]), returns x untouched.
    """
    if high <= low:
        return low
    safe_margin = max(1e-6, min(float(margin), (high - low) / 2.0 - 1e-6))
    if x > high - safe_margin:
        delta = x - (high - safe_margin)
        return high - safe_margin * math.exp(-delta / safe_margin)
    if x < low + safe_margin:
        delta = (low + safe_margin) - x
        return low + safe_margin * math.exp(-delta / safe_margin)
    return x


def calculate_cqi_weights(n_revs: int) -> Tuple[float, float, float]:
    """Legacy helper: computes sample-size adaptive weights summing to 1.00."""
    if n_revs <= 0:
        return 0.90, 0.00, 0.10
    w_rev = round(0.10 + 0.25 * (float(n_revs) / (float(n_revs) + 15.0)), 4)
    w_mal = round(0.90 - w_rev, 4)
    return w_mal, w_rev, 0.10


def calculate_sigma(scores: List[float]) -> Tuple[float, str, str]:
    """Computes standard deviation of scores with consensus label."""
    if not scores or len(scores) < 2:
        return 0.85, "Высокий консенсус", "high"
    mean = sum(scores) / len(scores)
    variance = sum((s - mean) ** 2 for s in scores) / len(scores)
    sigma = round(math.sqrt(variance), 2)
    if sigma <= 0.90:
        return sigma, "Высокий консенсус", "high"
    if sigma <= 1.40:
        return sigma, "Умеренный разброс", "mid"
    return sigma, "Поляризующий тайтл", "polar"


def calculate_trimmed_mean(scores: List[float], trim_ratio: float = 0.20) -> float:
    """Computes trimmed mean, trimming extreme upper/lower tails."""
    if not scores:
        return 0.0
    if len(scores) <= 4:
        return round(sum(scores) / len(scores), 2)
    sorted_scores = sorted(scores)
    k = max(1, int(len(sorted_scores) * trim_ratio))
    trimmed = sorted_scores[k:-k] or sorted_scores
    return round(sum(trimmed) / len(trimmed), 2)
