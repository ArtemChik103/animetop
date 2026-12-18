"""
Delta and comparative metrics for Hype vs Quality and dynamic Genre Normalization.
"""

import statistics
from typing import Any, Dict, List, Optional


def compute_cohort_genre_means(items: List[Dict[str, Any]]) -> Dict[str, float]:
    """Computes actual mean CQI per primary genre across the cohort."""
    buckets: Dict[str, List[float]] = {}
    all_cqi: List[float] = []
    for it in items:
        sc = float(it.get("cqi") or it.get("mal_score") or 7.8)
        all_cqi.append(sc)
        g = it.get("primary_genre") or (it.get("genres", ["Action"])[0] if it.get("genres") else "Action")
        buckets.setdefault(str(g), []).append(sc)

    global_mean = statistics.mean(all_cqi) if all_cqi else 7.90
    means = {"Default": round(global_mean, 3)}
    for g, vals in buckets.items():
        # Shrink small genre buckets softly toward global_mean
        n = len(vals)
        means[g] = round((sum(vals) + 3.0 * global_mean) / (n + 3.0), 3)
    return means


def calculate_genre_delta(
    cqi: float,
    genre: str,
    genre_stats: Optional[Dict[str, float]] = None,
) -> float:
    stats = genre_stats or {"Default": 7.90}
    mu_genre = stats.get(genre, stats.get("Default", 7.90))
    return round(cqi - mu_genre, 2)


def calculate_hype_vs_quality(members: int, rank: int, all_members: List[int]) -> Dict[str, Any]:
    sorted_members = sorted(all_members, reverse=True)
    try:
        hype_rank = sorted_members.index(members) + 1
    except ValueError:
        hype_rank = rank

    total = max(1, len(all_members))
    hype_pct = int(100 * (total - hype_rank + 1) / total)
    quality_pct = int(100 * (total - rank + 1) / total)
    delta = hype_rank - rank

    if delta >= 8:
        hype_vs_quality = f"+{delta} мест над хайпом"
        hype_type = "gem"
    elif delta <= -8:
        hype_vs_quality = f"{delta} мест ниже хайпа"
        hype_type = "polar"
    elif delta > 0:
        hype_vs_quality = f"+{delta} над ожиданиями"
        hype_type = "solid"
    elif delta < 0:
        hype_vs_quality = f"{delta} от хайпа"
        hype_type = "mid"
    else:
        hype_vs_quality = "Точно по хайпу"
        hype_type = "solid"

    return {
        "hype_rank": hype_rank,
        "hype_pct": hype_pct,
        "quality_rank": rank,
        "quality_pct": quality_pct,
        "hype_vs_quality": hype_vs_quality,
        "hype_type": hype_type,
    }
