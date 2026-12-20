"""
Expectation-Disconfirmation Theory (EDT) with Cohort-Level Quantile Thresholding.
Computes expectation baseline E from audience size, sequel status, and source material,
and assigns 'Скрытый триумф' strictly to the top ~12% by Z-score of residual (P - E).
"""

import math
import statistics
from typing import Any, Dict, List, Optional


def calculate_expectation_baseline(
    members: int,
    is_sequel: bool = False,
    source_type: str = "manga",
    pre_hype_score: Optional[float] = None,
    cohort_anchor: float = 7.90,
) -> float:
    """
    Computes empirical expectation baseline E in [6.2, 9.2].
    """
    if pre_hype_score is not None and 1.0 <= pre_hype_score <= 10.0:
        return round(float(pre_hype_score), 2)

    m = max(5000.0, float(members))
    # Centered around log10(150k) ~ 5.18
    log_factor = (math.log10(m) - 5.18) * 0.42
    e = float(cohort_anchor) + log_factor

    if is_sequel:
        e += 0.18

    src = (source_type or "").lower().strip()
    if "original" in src:
        e -= 0.12
    elif "light novel" in src or "manga" in src:
        e += 0.05

    return round(max(6.2, min(9.2, e)), 2)


def calculate_edt(
    members: int,
    observed_score: float,
    is_sequel: bool = False,
    source_type: str = "manga",
    pre_hype_score: Optional[float] = None,
    cohort_anchor: float = 7.90,
) -> Dict[str, Any]:
    """Computes raw EDT expectation E, perceived score P, and residual D = P - E."""
    e = calculate_expectation_baseline(
        members, is_sequel, source_type, pre_hype_score, cohort_anchor=cohort_anchor
    )
    p = round(float(observed_score), 3)
    d = round(p - e, 3)

    return {
        "expectation_e": e,
        "perceived_p": p,
        "disconfirmation_d": d,
        "disconfirmation_z": 0.0,
        "edt_regime": "CONFIRMATION",
        "edt_delta": 0.0,
        "edt_score": p,
        "status_badge": "Соответствует ожиданиям",
        "delight_index": 0.50,
    }


def apply_cohort_edt_quantiles(items: List[Dict[str, Any]], top_fraction: float = 0.12) -> None:
    """
    Calibrates EDT regimes across the cohort using Z-scores of residuals (P - E):
    - Top ~12% (z >= z_top): 'POSITIVE_DISCONFIRMATION' ('Скрытый триумф')
    - Bottom ~12% (z <= z_bot): 'NEGATIVE_DISCONFIRMATION' ('Ниже ожиданий')
    - Middle ~76%: 'CONFIRMATION' ('Соответствует ожиданиям')
    Eliminates zero-entropy saturation where 80%+ of titles received 'Скрытый триумф'.
    """
    if not items:
        return

    # Re-anchor expectation E to actual cohort median P so residuals are centered around 0
    p_vals = [float(it.get("cqi") or it.get("mal_score") or 7.9) for it in items]
    cohort_med = statistics.median(p_vals)

    residuals: List[float] = []
    for it in items:
        seq = bool((it.get("sequel_info") or {}).get("is_sequel", False))
        src = str(it.get("source") or "manga")
        members = int(it.get("members") or 50000)
        p = float(it.get("cqi") or it.get("mal_score") or 7.9)
        edt = calculate_edt(
            members=members,
            observed_score=p,
            is_sequel=seq,
            source_type=src,
            cohort_anchor=cohort_med,
        )
        it["edt"] = edt
        residuals.append(edt["disconfirmation_d"])

    med_d = statistics.median(residuals)
    mad_d = max(0.08, statistics.median([abs(x - med_d) for x in residuals]))
    scale = 1.4826 * mad_d

    z_scores = [(d - med_d) / scale for d in residuals]
    sorted_z = sorted(z_scores)
    n = len(sorted_z)
    top_idx = max(0, min(n - 1, int(math.floor((1.0 - top_fraction) * n))))
    bot_idx = max(0, min(n - 1, int(math.floor(top_fraction * n))))
    z_top_thresh = max(1.0, sorted_z[top_idx])
    z_bot_thresh = min(-1.0, sorted_z[bot_idx])

    for it, z in zip(items, z_scores, strict=False):
        edt = it["edt"]
        d = edt["disconfirmation_d"]
        p = edt["perceived_p"]
        raw_delta = it.get("delta")
        delta_vs_mal = float(raw_delta) if raw_delta is not None else (p - float(it.get("mal_score") or p))
        mal_sc = float(it.get("mal_score") or p)
        edt["disconfirmation_z"] = round(z, 3)

        if z >= z_top_thresh and d >= 0.15:
            edt["edt_regime"] = "POSITIVE_DISCONFIRMATION"
            edt["edt_delta"] = round(min(0.20, 0.25 * max(0.0, d)), 3)
            edt["delight_index"] = round(min(1.0, 0.65 + 0.15 * (z - z_top_thresh)), 2)
            edt["status_badge"] = "Скрытый триумф (Топ-12% сверх ожиданий)"
        elif z <= z_bot_thresh and d <= -0.15 and delta_vs_mal < 0.0 and not (mal_sc >= 8.40 and delta_vs_mal >= -0.05):
            edt["edt_regime"] = "NEGATIVE_DISCONFIRMATION"
            edt["edt_delta"] = round(max(-0.25, 0.25 * min(0.0, d)), 3)
            edt["delight_index"] = round(max(0.0, 0.35 - 0.15 * (z_bot_thresh - z)), 2)
            edt["status_badge"] = "Ниже ожиданий аудитории"
        else:
            edt["edt_regime"] = "CONFIRMATION"
            edt["edt_delta"] = 0.0
            edt["delight_index"] = 0.50
            edt["status_badge"] = "Соответствует ожиданиям"
        edt["edt_score"] = round(max(1.0, min(10.0, p + edt["edt_delta"])), 3)
