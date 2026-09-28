"""
Delta and comparative metrics for Hype vs Quality and Genre Normalization.
"""

from typing import List, Dict, Any, Tuple


def calculate_genre_delta(cqi: float, genre: str, genre_stats: Dict[str, float]) -> float:
    """
    Computes Delta_genre = CQI - mu_genre.
    Measures how much the title exceeds the average score of its genre in the season.
    """
    mu_genre = genre_stats.get(genre, 7.85)
    return round(cqi - mu_genre, 2)


def calculate_hype_vs_quality(members: int, rank: int, all_members: List[int]) -> Dict[str, Any]:
    """
    Computes Expectation vs Reality Delta:
        Delta_rank = R_hype - R_quality
    
    Positive delta (> 0): Hidden gem performing above community popularity.
    Negative delta (< 0): High-hype project falling short of critical expectations.
    """
    # Sort all members descending to determine hype rank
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
        hype_vs_quality = f"💎 +{delta} мест над хайпом"
        hype_type = "gem"
    elif delta <= -8:
        hype_vs_quality = f"⚠️ {delta} мест ниже хайпа"
        hype_type = "polar"
    elif delta > 0:
        hype_vs_quality = f"📈 +{delta} над ожиданиями"
        hype_type = "solid"
    elif delta < 0:
        hype_vs_quality = f"📉 {delta} от хайпа"
        hype_type = "mid"
    else:
        hype_vs_quality = "⚖️ Точно по хайпу"
        hype_type = "solid"
        
    return {
        "hype_rank": hype_rank,
        "hype_pct": hype_pct,
        "quality_rank": rank,
        "quality_pct": quality_pct,
        "hype_vs_quality": hype_vs_quality,
        "hype_type": hype_type
    }
