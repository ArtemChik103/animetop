"""
Honest, Data-Grounded Composite Quality Index (CQI) Core for AnimeTop.

Six empirically verified pillars (zero math-washing):
1. Zero-Drift Cross-Platform Calibration (ECDF/Probit & Median/MAD over observed platforms)
2. Franchise Funnel Attrition Sequel Discount (r_funnel = min(1, members_i / members_root))
3. Temporal Empirical Bayes Recency Shrinkage (cooling drift + age uncertainty sigma_age)
4. Length-Adjusted Status Retention (real COMPLETED/DROPPED/PAUSED vs length-bucket norm)
5. Robust Student-t IRLS Review Aggregation (exogenous weights, Kish effective sample size)
6. Quantile & Histogram-Grounded Badges (GEM, WAR, EDT)
"""

import math
from typing import Any, Dict, List, Optional, Tuple

from .cultural import aggregate_cross_platform_zero_drift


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


def calculate_bimodality_coefficient(scores: List[float]) -> float:
    """
    Sarle's Bimodality Coefficient: BC = (skewness^2 + 1) / kurtosis.
    """
    n = len(scores)
    if n < 4:
        return 0.0
    mean = sum(scores) / n
    variance = sum((x - mean) ** 2 for x in scores) / n
    if variance < 1e-6:
        return 0.0
    std = math.sqrt(variance)
    m3 = sum((x - mean) ** 3 for x in scores) / n
    m4 = sum((x - mean) ** 4 for x in scores) / n
    skewness = m3 / (std ** 3)
    kurtosis = m4 / (std ** 4)
    bc = (skewness ** 2 + 1.0) / max(1.0, kurtosis)
    return round(min(1.0, max(0.0, bc)), 3)


def _histogram_stats_from_counts(hist_counts: Dict[int, int]) -> Optional[Dict[str, Any]]:
    total = sum(hist_counts.values())
    if total < 4:
        return None
    mean_v = sum(sc * cnt for sc, cnt in hist_counts.items()) / float(total)
    var_v = sum(((sc - mean_v) ** 2) * cnt for sc, cnt in hist_counts.items()) / float(total)
    std_v = math.sqrt(max(0.0, var_v))

    if var_v > 1e-6:
        m3 = sum(((sc - mean_v) ** 3) * cnt for sc, cnt in hist_counts.items()) / float(total)
        m4 = sum(((sc - mean_v) ** 4) * cnt for sc, cnt in hist_counts.items()) / float(total)
        skew = m3 / (std_v ** 3)
        kurt = m4 / (std_v ** 4)
        bc = min(1.0, max(0.0, (skew ** 2 + 1.0) / max(1.0, kurt)))
    else:
        bc = 0.0

    cum = 0
    median_v = mean_v
    for sc in sorted(hist_counts.keys()):
        cum += hist_counts[sc]
        if cum >= total / 2.0:
            median_v = float(sc)
            break

    p_1 = hist_counts.get(1, 0) / float(total)
    p_2 = hist_counts.get(2, 0) / float(total)
    p_low = (hist_counts.get(1, 0) + hist_counts.get(2, 0) + hist_counts.get(3, 0)) / float(total)
    return {
        "total": total,
        "mean": mean_v,
        "std": std_v,
        "median": median_v,
        "bc": bc,
        "p_1": p_1,
        "p_2": p_2,
        "p_low": p_low,
    }


def _parse_histogram_buckets(raw_dist: Optional[Dict[Any, int]], scale_100: Optional[bool] = None) -> Dict[int, int]:
    hist_counts: Dict[int, int] = {}
    if isinstance(raw_dist, dict) and raw_dist:
        parsed_pairs: List[Tuple[int, int]] = []
        for k, v in raw_dist.items():
            if v is None:
                continue
            try:
                ki = int(k)
                vi = int(v)
            except (TypeError, ValueError):
                continue
            if vi > 0:
                parsed_pairs.append((ki, vi))
        if not parsed_pairs:
            return hist_counts
        keys_int = [k for k, _ in parsed_pairs]
        # AniList histograms span 10..100 (multiples of 10), whereas MAL uses 1..10 directly!
        is_100 = (max(keys_int) > 10) if scale_100 is None else scale_100
        for bucket, vi in parsed_pairs:
            score_10 = bucket // 10 if (is_100 and bucket >= 10 and bucket % 10 == 0) else bucket
            score_10 = max(1, min(10, score_10))
            hist_counts[score_10] = hist_counts.get(score_10, 0) + vi
    return hist_counts


def calculate_histogram_war_metrics(
    score_distribution: Optional[Dict[Any, int]] = None,
    review_scores: Optional[List[float]] = None,
    mal_score_distribution: Optional[Dict[Any, int]] = None,
) -> Dict[str, Any]:
    """
    Computes polarization & review-bombing metrics strictly from real 1-10 score histograms
    across BOTH AniList (scoreDistribution, 10..100) and MAL (/stats cache, 1..10), taking the
    strongest polarization signal across platforms without false positives on peaceful classics.
    """
    al_counts = _parse_histogram_buckets(score_distribution, scale_100=True)
    mal_counts = _parse_histogram_buckets(mal_score_distribution, scale_100=False)

    al_stats = _histogram_stats_from_counts(al_counts) if sum(al_counts.values()) >= 50 else None
    mal_stats = _histogram_stats_from_counts(mal_counts) if sum(mal_counts.values()) >= 50 else None

    source_kind = "histogram"
    primary = al_stats or mal_stats
    hist_platform = "AniList" if al_stats else ("MAL" if mal_stats else "Reviews")

    if primary is None:
        source_kind = "reviews"
        rev_counts: Dict[int, int] = {}
        for s in (review_scores or []):
            if s is not None:
                sc = max(1, min(10, int(round(float(s)))))
                rev_counts[sc] = rev_counts.get(sc, 0) + 1
        primary = _histogram_stats_from_counts(rev_counts)

    if primary is None:
        return {
            "is_bimodal": False,
            "bimodality_coefficient": 0.0,
            "p_1": 0.0,
            "p_low": 0.0,
            "median": 8.0,
            "std": 0.85,
            "total_votes": 0,
            "source": source_kind,
            "histogram_platform": "Н/Д",
            "review_bombing": False,
            "fandom_war": False,
            "status": "Недостаточно данных",
        }

    al_war = False
    if al_stats is not None:
        al_war = bool(
            (al_stats["p_1"] >= 0.025 and al_stats["median"] >= 8.0)
            or (al_stats["p_low"] >= 0.038 and al_stats["median"] >= 8.0 and (al_stats["bc"] > 0.555 or al_stats["p_1"] >= 0.015))
            or (al_stats["p_1"] >= 0.014 and al_stats["median"] >= 8.0 and al_stats["bc"] >= 0.68 and al_stats["std"] >= 1.50)
        )

    mal_war = False
    if mal_stats is not None:
        # J-tail bombing signature on MAL: 1/10 share >= 2.1% AND >= 3x p_2 on high-rated titles
        mal_war = bool(
            (mal_stats["p_1"] >= 0.021 and mal_stats["median"] >= 8.0 and mal_stats["p_1"] >= 3.0 * max(0.001, mal_stats["p_2"]))
            or (mal_stats["p_low"] >= 0.055 and mal_stats["median"] >= 8.0 and mal_stats["bc"] > 0.60)
        )

    if source_kind == "reviews":
        rev_war = bool(primary["total"] >= 12 and primary["p_1"] >= 0.15 and primary["median"] >= 8.0 and primary["std"] >= 2.0)
        is_war = rev_war
    else:
        is_war = bool(al_war or mal_war)

    # Prefer the largest observed histogram for display stats when WAR isn't exclusive to one platform
    if mal_stats is not None and al_stats is not None:
        larger_stats = mal_stats if mal_stats["total"] >= al_stats["total"] else al_stats
        larger_label = "MAL" if mal_stats["total"] >= al_stats["total"] else "AniList"
    else:
        larger_stats = mal_stats or al_stats or primary
        larger_label = "MAL" if mal_stats else ("AniList" if al_stats else hist_platform)

    if mal_war and not al_war and mal_stats is not None:
        display_stats = mal_stats
        hist_platform = "MAL"
    elif al_war and not mal_war and al_stats is not None:
        display_stats = al_stats
        hist_platform = "AniList"
    elif mal_war and al_war:
        display_stats = larger_stats
        hist_platform = "MAL + AniList"
    else:
        display_stats = larger_stats
        hist_platform = larger_label

    max_p1 = max(al_stats["p_1"] if al_stats else 0.0, mal_stats["p_1"] if mal_stats else 0.0, primary["p_1"])
    max_plow = max(al_stats["p_low"] if al_stats else 0.0, mal_stats["p_low"] if mal_stats else 0.0, primary["p_low"])
    is_bimodal = bool(is_war or (display_stats["bc"] > 0.62 and display_stats["std"] >= 1.75 and max_plow >= 0.035))
    status = (
        f"Поляризация / атака 1/10 ({hist_platform})"
        if is_war
        else ("Умеренный разброс" if display_stats["std"] >= 1.35 else "Устойчивый консенсус")
    )

    # WAR-independent scoring statistics: use the largest observed histogram (avoid double-counting
    # overlapping MAL+AniList users) so WAR never alters CQI/CQI_rank and SE_sample isn't artificially shrunk.
    if al_stats is not None and mal_stats is not None:
        scoring_std_src = mal_stats if mal_stats["total"] >= al_stats["total"] else al_stats
        scoring_total_votes = max(al_stats["total"], mal_stats["total"])
    else:
        scoring_std_src = mal_stats or al_stats or primary
        scoring_total_votes = scoring_std_src["total"]

    return {
        "is_bimodal": is_bimodal,
        "bimodality_coefficient": round(display_stats["bc"], 3),
        "p_1": round(max_p1, 4),
        "p_low": round(max_plow, 4),
        "mal_p_1": round(mal_stats["p_1"], 4) if mal_stats else None,
        "anilist_p_1": round(al_stats["p_1"], 4) if al_stats else None,
        "median": round(display_stats["median"], 2),
        "mean": round(display_stats["mean"], 3),
        "std": round(display_stats["std"], 3),
        "total_votes": display_stats["total"],
        "scoring_total_votes": int(scoring_total_votes),
        "scoring_std": round(scoring_std_src["std"], 3),
        "source": source_kind,
        "histogram_platform": hist_platform,
        "review_bombing": is_war,
        "fandom_war": is_war,
        "status": status,
    }


def detect_bimodality(scores: List[float]) -> Dict[str, Any]:
    """Convenience wrapper preserving legacy dict contract over score lists."""
    res = calculate_histogram_war_metrics(review_scores=scores)
    res["robust_score"] = calculate_trimmed_mean(scores) if scores else 0.0
    return res


def _length_bucket(episodes_total: Optional[int], format_type: str = "tv_series") -> str:
    fmt = (format_type or "").lower()
    eps = int(episodes_total or 12)
    if "movie" in fmt or "special" in fmt or eps <= 1:
        return "movie_special"
    if eps <= 14:
        return "short_2_14"
    if eps <= 30:
        return "medium_15_30"
    if eps <= 80:
        return "long_31_80"
    return "mega_80plus"


def calculate_length_adjusted_retention(
    completed: int = 0,
    dropped: int = 0,
    paused: int = 0,
    current: int = 0,
    episodes_total: Optional[int] = 12,
    format_type: str = "tv_series",
    is_ongoing: bool = False,
) -> Dict[str, Any]:
    """
    Computes authentic viewer completion ratio from MAL/AniList statuses:
        Finished: CompletionRatio = completed / (completed + dropped + 0.5 * on_hold)
        Ongoing:  CompletionRatio = (completed + current) / (completed + current + dropped + 0.5 * on_hold)
    Compares against the smooth log-length curve CR_expected(episodes) without discrete bucket steps.
    """
    bucket = _length_bucket(episodes_total, format_type)
    expected_cr = expected_completion_baseline(episodes_total, format_type)

    c = max(0, int(completed))
    d = max(0, int(dropped))
    p = max(0, int(paused))
    cur = max(0, int(current))

    if is_ongoing:
        num = c + cur
        denom = num + d + 0.5 * p
    else:
        num = c
        denom = c + d + 0.5 * p

    if denom < 50:
        return {
            "completed": c,
            "dropped": d,
            "watching": cur,
            "paused": p,
            "completion_ratio": round(expected_cr, 4),
            "expected_baseline": expected_cr,
            "delta_vs_baseline": 0.0,
            "length_bucket": bucket,
            "retention_rate": round(expected_cr * 100.0, 1),
            "drop_rate": round((1.0 - expected_cr) * 100.0, 1),
            "retention_adjustment": 0.0,
            "retention_multiplier": 1.0,
            "is_estimated": True,
            "note": "Недостаточно статусов — используется норма по длительности",
        }

    cr = min(1.0, max(0.0, num / float(denom)))
    delta_cr = cr - expected_cr
    drop_rate_pct = round((d / float(max(1.0, c + d + cur + p))) * 100.0, 1)
    retention_pct = round(cr * 100.0, 1)

    # Centered adjustment: penalize excess drops beyond -0.04 of length norm; slight reward above +0.02.
    # For ongoing titles, require enough COMPLETED entries (>= 500) before rewarding completion rate.
    if is_ongoing and c < 500 and delta_cr > 0.0:
        adj = 0.0
    elif is_ongoing and (c + d) < 500:
        adj = 0.0
    elif delta_cr < -0.04:
        adj = max(-0.15, 0.80 * (delta_cr + 0.04))
    elif delta_cr > 0.02:
        adj = min(0.04, 0.40 * (delta_cr - 0.02))
    else:
        adj = 0.0

    mult = round(max(0.85, min(1.02, 1.0 + adj / 10.0)), 4)
    return {
        "completed": c,
        "dropped": d,
        "watching": cur,
        "paused": p,
        "completion_ratio": round(cr, 4),
        "expected_baseline": expected_cr,
        "delta_vs_baseline": round(delta_cr, 4),
        "length_bucket": bucket,
        "retention_rate": retention_pct,
        "drop_rate": drop_rate_pct,
        "retention_adjustment": round(adj, 4),
        "retention_multiplier": mult,
        "is_estimated": False,
        "note": f"{retention_pct}% дожития ({bucket}, норма {round(expected_cr * 100, 1)}%)",
    }


def calculate_temporal_recency_shrinkage(
    point_score: float,
    age_months: float,
    is_ongoing: bool = False,
    total_votes: int = 5000,
    score_std: float = 1.25,
    k_rank: float = 0.40,
    cool_factor: float = 0.08,
    episodes_aired: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Temporal Empirical Bayes Recency Shrinkage:
    - Long-running proven ongoings (age >= 12 months OR episodes_aired >= 24, e.g. One Piece 1999,
      Detective Conan 1996) incur zero fresh-release uncertainty (sigma_age = 0, cooling = 0).
    - Recent (< 24 months) releases receive empirical cooling drift and age uncertainty sigma_age.
    - Total uncertainty SE_total = sqrt(SE_sample^2 + sigma_age^2).
    """
    raw_age = max(0.5, float(age_months))
    is_proven_long_running = bool(is_ongoing and (raw_age >= 12.0 or int(episodes_aired or 0) >= 24))
    if is_proven_long_running:
        eff_age = raw_age
        cooling_drift = 0.0
        sigma_age = 0.0
    else:
        eff_age = 0.5 if (is_ongoing and raw_age < 12.0) else raw_age
        # Empirical cooling expectation (validated on 196 timestamped titles: high early scores cool over 0..24m)
        if eff_age < 24.0 and point_score > 8.10:
            cooling_drift = float(cool_factor) * math.exp(-eff_age / 8.0) * min(1.5, point_score - 8.10)
        else:
            cooling_drift = 0.0

        # Age epistemic uncertainty decays exponentially with months since finale
        if eff_age < 36.0:
            base_age_sd = 0.24 if is_ongoing else 0.20
            sigma_age = base_age_sd * math.exp(-eff_age / 10.0)
        else:
            sigma_age = 0.0

    se_sample = float(score_std) / math.sqrt(max(100.0, float(total_votes)))
    se_total = math.sqrt(se_sample ** 2 + sigma_age ** 2)

    mu_cooled = round(smooth_bound(point_score - cooling_drift, 1.0, 10.0, margin=0.35), 3)
    cqi_rank = round(max(1.0, mu_cooled - k_rank * se_total), 3)
    ci_low = round(max(1.0, mu_cooled - 1.96 * se_total), 3)
    ci_high = round(min(10.0, mu_cooled + 1.96 * se_total), 3)

    return {
        "age_months": round(eff_age, 1),
        "cooling_drift": round(cooling_drift, 4),
        "sigma_age": round(sigma_age, 4),
        "se_sample": round(se_sample, 4),
        "se_total": round(se_total, 4),
        "mu_cooled": mu_cooled,
        "cqi_rank": cqi_rank,
        "ci_95": [ci_low, ci_high],
    }


def compute_risk_adjusted_cqi(
    cqi: float,
    sigma: float,
    n_reviews: int,
    lam: float = 0.35,
    kappa: float = 0.08,
) -> float:
    """Computes Lower Credible Bound (LCB) given dispersion and sample size."""
    if n_reviews <= 0:
        return round(cqi - 0.15, 3)
    standard_error = sigma / math.sqrt(max(1, n_reviews))
    polarization_penalty = max(0.0, sigma - 1.35) * kappa
    return round(max(1.0, cqi - lam * standard_error - polarization_penalty), 3)


def calculate_gem_bonus(
    members: int,
    approval: float,
    threshold_members: int = 150000,
    base_approval: float = 85.0,
    gamma: float = 0.10,
) -> float:
    """Modest niche quality signal (only when members < threshold and not a mega-franchise)."""
    if members >= threshold_members or approval <= base_approval:
        return 0.0
    niche_factor = max(0.0, 1.0 - (float(members) / float(threshold_members)))
    quality_factor = min(1.0, max(0.0, (float(approval) - base_approval) / 15.0))
    return round(gamma * niche_factor * quality_factor, 3)


def compute_passion_ratio(
    favourites: int,
    completed: int,
    current: int = 0,
    is_ongoing: bool = False,
) -> float:
    """Computes cult devotion ratio: favourites / (completed + 500)."""
    fav = max(0, int(favourites or 0))
    comp = max(0, int(completed or 0))
    cur = max(0, int(current or 0))
    denom = (comp + cur) if (is_ongoing and comp < cur) else comp
    return round(fav / (float(denom) + 500.0), 5)


def _fit_ols3(x1: List[float], x2: List[float], y: List[float]) -> Tuple[float, float, float]:
    """Exact 3-parameter OLS solver y = a + b1*x1 + b2*x2 via Gaussian elimination with pivoting."""
    n = len(y)
    if n < 10:
        return 0.0, 0.0, 0.0
    s1 = sum(x1)
    s2 = sum(x2)
    sy = sum(y)
    s11 = sum(a * a for a in x1) + 1e-4
    s22 = sum(b * b for b in x2) + 1e-4
    s12 = sum(a * b for a, b in zip(x1, x2, strict=True))
    s1y = sum(a * c for a, c in zip(x1, y, strict=True))
    s2y = sum(b * c for b, c in zip(x2, y, strict=True))
    mat = [
        [float(n), s1, s2, sy],
        [s1, s11, s12, s1y],
        [s2, s12, s22, s2y],
    ]
    for i in range(3):
        piv = max(range(i, 3), key=lambda r: abs(mat[r][i]))
        mat[i], mat[piv] = mat[piv], mat[i]
        diag = mat[i][i]
        if abs(diag) < 1e-10:
            return 0.0, 0.0, 0.0
        mat[i] = [v / diag for v in mat[i]]
        for r in range(3):
            if r != i:
                fac = mat[r][i]
                mat[r] = [mat[r][c] - fac * mat[i][c] for c in range(4)]
    return mat[0][3], mat[1][3], mat[2][3]


def fit_passion_gateway_model(al_cache: Optional[Dict[str, Any]]) -> Optional[Tuple[float, float, float]]:
    """
    Fits the global gateway-blockbuster curve across the AniList cache (~2,378 entries):
        ln(Passion_i) = a + b1 * ln(popularity_i) + b2 * score_i
    Removes the 'first-anime' bias where mega-hits accumulate inflated favourites ratios.
    """
    if not isinstance(al_cache, dict) or len(al_cache) < 50:
        return None
    x1: List[float] = []
    x2: List[float] = []
    ys: List[float] = []
    for ae in al_cache.values():
        if not isinstance(ae, dict):
            continue
        fav = int(ae.get("favourites") or 0)
        sd = ae.get("statusDistribution") or {}
        comp = int(sd.get("COMPLETED") or 0)
        cur = int(sd.get("CURRENT") or 0)
        pop = int(ae.get("popularity") or 0)
        sc = float(ae.get("meanScore") or ae.get("averageScore") or 0.0) / 10.0
        if fav >= 5 and (comp + cur) >= 100 and pop >= 500 and sc >= 4.0:
            denom = (comp + cur) if (ae.get("status") == "RELEASING" and comp < cur) else max(comp, 1)
            pr = fav / (float(denom) + 500.0)
            x1.append(math.log(float(pop)))
            x2.append(sc)
            ys.append(math.log(max(1e-5, pr)))
    if len(ys) < 50:
        return None
    return _fit_ols3(x1, x2, ys)


def compute_cohort_passion_scores(
    items: List[Dict[str, Any]],
    max_bonus: float = 0.18,
    gateway_model: Optional[Tuple[float, float, float]] = None,
    ref_norm: Optional[Tuple[float, float]] = None,
) -> None:
    """
    Computes Gateway-Adjusted Cult Residual across items:
        CultResidual_i = ln(Passion_i) - (a + b1 * ln(N_members_root) + b2 * Base_ref)
        passion_z = MAD_Z(CultResidual_i)
        passion_adj = max_bonus * tanh(passion_z / 2.2)
    When ref_norm=(median, scale) is provided, normalization is strictly Zero-Drift
    (identical scores across seasonal, annual, and all-time collections).
    """
    import statistics as _stats

    if not items:
        return

    ln_pops: List[float] = []
    scores: List[float] = []
    ln_prs: List[float] = []
    valid_idxs: List[int] = []

    for idx, it in enumerate(items):
        fav = int(it.get("favourites") or 0)
        pr = float(it.get("passion_ratio") or 0.0)
        seq_info = it.get("sequel_info") or {}
        mem_root = max(500.0, float(seq_info.get("members_root") or it.get("members") or 50000.0))
        base_sc = float(it.get("_base_ref") or it.get("mal_score") or 7.5)
        if fav > 0 and pr > 0:
            ln_pops.append(math.log(mem_root))
            scores.append(base_sc)
            ln_prs.append(math.log(max(1e-5, pr)))
            valid_idxs.append(idx)

    if len(valid_idxs) < (1 if ref_norm is not None else 5):
        for it in items:
            it["passion_z"] = 0.0
            it["cult_residual"] = 0.0
            it["passion_adj"] = 0.0
        return

    if gateway_model is not None:
        a, b1, b2 = gateway_model
    else:
        a, b1, b2 = _fit_ols3(ln_pops, scores, ln_prs)

    residuals: Dict[int, float] = {}
    for idx, lp, sc, lpr in zip(valid_idxs, ln_pops, scores, ln_prs, strict=True):
        expected = a + b1 * lp + b2 * sc
        residuals[idx] = lpr - expected

    if ref_norm is not None:
        med, scale = float(ref_norm[0]), max(0.15, float(ref_norm[1]))
    else:
        res_vals = list(residuals.values())
        med = _stats.median(res_vals)
        mad = max(0.15, _stats.median([abs(x - med) for x in res_vals]))
        scale = 1.4826 * mad

    for idx, it in enumerate(items):
        if idx not in residuals:
            it["passion_z"] = 0.0
            it["cult_residual"] = 0.0
            it["passion_adj"] = 0.0
            continue
        r = residuals[idx]
        pz = (r - med) / scale
        it["cult_residual"] = round(r, 4)
        it["passion_z"] = round(pz, 3)
        it["passion_adj"] = round(float(max_bonus) * math.tanh(pz / 2.2), 4)


def fit_peak_10_curve(mal_stats_cache: Optional[Dict[str, Dict[str, int]]]) -> Optional[Tuple[float, float, float]]:
    """
    Fits expected 10/10 share p_10(mean_clean) = a + b*m + c*m^2 across cached MAL histograms
    (excluding J-tail WAR 1/10 votes when computing mean_clean).
    """
    if not isinstance(mal_stats_cache, dict) or len(mal_stats_cache) < 30:
        return None
    m1: List[float] = []
    m2: List[float] = []
    p10s: List[float] = []
    for raw_d in mal_stats_cache.values():
        counts = _parse_histogram_buckets(raw_d, scale_100=False)
        tot = sum(counts.values())
        if tot < 200:
            continue
        p1 = counts.get(1, 0) / float(tot)
        p2 = counts.get(2, 0) / float(tot)
        is_war_tail = (p1 >= 0.021 and p1 >= 3.0 * max(0.001, p2))
        clean_tot = sum(v for k, v in counts.items() if not (is_war_tail and k == 1))
        if clean_tot < 100:
            continue
        mean_clean = sum(k * v for k, v in counts.items() if not (is_war_tail and k == 1)) / float(clean_tot)
        p10 = counts.get(10, 0) / float(clean_tot)
        m1.append(mean_clean)
        m2.append(mean_clean * mean_clean)
        p10s.append(p10)
    if len(p10s) < 30:
        return None
    return _fit_ols3(m1, m2, p10s)


def compute_cohort_peak_intensity(
    items: List[Dict[str, Any]],
    max_bonus: float = 0.18,
    peak_curve: Optional[Tuple[float, float, float]] = None,
    ref_norm: Optional[Tuple[float, float]] = None,
) -> None:
    """
    Computes 'Excess 10s' PeakIntensity from real 1-10 histograms (excluding WAR 1/10 votes):
        PeakIntensity_i = p_10,i - p_10_hat(mean_clean_i)
        peak_adj = max_bonus * tanh(Z_MAD(PeakIntensity_i) / 2.0)
    When ref_norm=(median, scale) is provided, normalization is strictly Zero-Drift across collections.
    """
    import statistics as _stats

    if not items:
        return

    raw_rows: List[Tuple[int, float, float]] = []
    for idx, it in enumerate(items):
        hist = it.get("_peak_histogram")
        if not isinstance(hist, dict) or not hist:
            continue
        tot = sum(hist.values())
        if tot < 200:
            continue
        p1 = hist.get(1, 0) / float(tot)
        p2 = hist.get(2, 0) / float(tot)
        is_war_tail = bool(it.get("is_review_bombed") or (p1 >= 0.021 and p1 >= 3.0 * max(0.001, p2)))
        clean_tot = sum(v for k, v in hist.items() if not (is_war_tail and k == 1))
        if clean_tot < 100:
            continue
        mean_clean = sum(k * v for k, v in hist.items() if not (is_war_tail and k == 1)) / float(clean_tot)
        p10 = hist.get(10, 0) / float(clean_tot)
        raw_rows.append((idx, mean_clean, p10))

    if len(raw_rows) < (1 if ref_norm is not None else 5):
        for it in items:
            it["peak_excess"] = 0.0
            it["peak_z"] = 0.0
            it["peak_adj"] = 0.0
        return

    if peak_curve is not None:
        a, b, c = peak_curve
    else:
        a, b, c = _fit_ols3(
            [r[1] for r in raw_rows],
            [r[1] * r[1] for r in raw_rows],
            [r[2] for r in raw_rows],
        )

    excess_map: Dict[int, float] = {}
    for idx, mc, p10 in raw_rows:
        expected = max(0.0, min(0.95, a + b * mc + c * mc * mc))
        excess_map[idx] = p10 - expected

    if ref_norm is not None:
        med, scale = float(ref_norm[0]), max(0.022, float(ref_norm[1]))
    else:
        ex_vals = list(excess_map.values())
        med = _stats.median(ex_vals)
        mad = max(0.015, _stats.median([abs(x - med) for x in ex_vals]))
        scale = 1.4826 * mad

    for idx, it in enumerate(items):
        if idx not in excess_map:
            it["peak_excess"] = 0.0
            it["peak_z"] = 0.0
            it["peak_adj"] = 0.0
            continue
        ex = excess_map[idx]
        pz = (ex - med) / scale
        it["peak_excess"] = round(ex, 4)
        it["peak_z"] = round(pz, 3)
        it["peak_adj"] = round(float(max_bonus) * math.tanh(pz / 2.0), 4)


def fit_passion_residual_norm(
    al_cache: Optional[Dict[str, Any]],
    gateway_model: Optional[Tuple[float, float, float]],
) -> Optional[Tuple[float, float]]:
    """Computes global (median, 1.4826*MAD) of CultResidual over AniList cache for Zero-Drift scoring."""
    import statistics as _stats

    if not isinstance(al_cache, dict) or gateway_model is None:
        return None
    a, b1, b2 = gateway_model
    res_vals: List[float] = []
    for ae in al_cache.values():
        if not isinstance(ae, dict):
            continue
        fav = int(ae.get("favourites") or 0)
        sd = ae.get("statusDistribution") or {}
        comp = int(sd.get("COMPLETED") or 0)
        cur = int(sd.get("CURRENT") or 0)
        pop = int(ae.get("popularity") or 0)
        sc = float(ae.get("meanScore") or ae.get("averageScore") or 0.0) / 10.0
        if fav >= 5 and (comp + cur) >= 100 and pop >= 500 and sc >= 4.0:
            denom = (comp + cur) if (ae.get("status") == "RELEASING" and comp < cur) else max(comp, 1)
            pr = fav / (float(denom) + 500.0)
            res_vals.append(math.log(max(1e-5, pr)) - (a + b1 * math.log(float(pop)) + b2 * sc))
    if len(res_vals) < 50:
        return None
    med = _stats.median(res_vals)
    mad = max(0.15, _stats.median([abs(x - med) for x in res_vals]))
    return (round(float(med), 5), round(1.4826 * float(mad), 5))


def fit_peak_intensity_norm(
    mal_stats_cache: Optional[Dict[str, Dict[str, int]]],
    peak_curve: Optional[Tuple[float, float, float]],
) -> Optional[Tuple[float, float]]:
    """Computes global (median, 1.4826*MAD) of Excess-10s PeakIntensity over cached MAL histograms."""
    import statistics as _stats

    if not isinstance(mal_stats_cache, dict) or peak_curve is None:
        return None
    a, b, c = peak_curve
    ex_vals: List[float] = []
    for raw_d in mal_stats_cache.values():
        counts = _parse_histogram_buckets(raw_d, scale_100=False)
        tot = sum(counts.values())
        if tot < 200:
            continue
        p1 = counts.get(1, 0) / float(tot)
        p2 = counts.get(2, 0) / float(tot)
        is_war_tail = (p1 >= 0.021 and p1 >= 3.0 * max(0.001, p2))
        clean_tot = sum(v for k, v in counts.items() if not (is_war_tail and k == 1))
        if clean_tot < 100:
            continue
        mc = sum(k * v for k, v in counts.items() if not (is_war_tail and k == 1)) / float(clean_tot)
        p10 = counts.get(10, 0) / float(clean_tot)
        expected = max(0.0, min(0.95, a + b * mc + c * mc * mc))
        ex_vals.append(p10 - expected)
    if len(ex_vals) < 30:
        return None
    med = _stats.median(ex_vals)
    mad = max(0.015, _stats.median([abs(x - med) for x in ex_vals]))
    return (round(float(med), 5), round(1.4826 * float(mad), 5))


def calculate_niche_lift(
    members_root: int,
    connoisseur_score: float,
    total_votes: int,
    gamma: float = 0.28,
    threshold_q: float = 8.35,
    max_root_members: float = 700000.0,
    min_root_members: float = 40000.0,
    bgm_votes: int = 0,
    kappa_bgm: float = 73.0,
    is_donghua: bool = False,
) -> float:
    """
    Quality-Gated Niche Lift using global root franchise audience:
        N_eff(S_1) = max(N_West(S_1), kappa_BGM * N_Bangumi)
        G_craft = sigmoid((Q_conn - 8.35) / 0.15) * I(N_votes >= 5000)
        R_niche = clip((ln(700k) - ln(N_eff)) / (ln(700k) - ln(40k)), 0, 1)
        delta_niche = gamma * G_craft * R_niche
    Chinese donghua without observed Bangumi audience receive 0 niche lift (observed-only rule)
    so domestic blockbusters never masquerade as obscure Western arthouse.
    """
    if gamma <= 0.0 or int(total_votes) < 5000:
        return 0.0
    if is_donghua and int(bgm_votes) <= 0:
        return 0.0
    m_eff = max(1.0, float(members_root), float(kappa_bgm) * float(max(0, int(bgm_votes))))
    if m_eff >= max_root_members:
        return 0.0
    z = max(-20.0, min(20.0, (float(connoisseur_score) - threshold_q) / 0.15))
    g_craft = 1.0 / (1.0 + math.exp(-z))
    if g_craft < 0.01:
        return 0.0
    denom = math.log(max_root_members) - math.log(min_root_members)
    r_niche = max(0.0, min(1.0, (math.log(max_root_members) - math.log(m_eff)) / denom))
    return round(float(gamma) * g_craft * r_niche, 4)


def calculate_cqi_honest(
    observed_platform_scores: Dict[str, Optional[float]],
    mal_score: float,
    total_votes: int = 5000,
    review_mu: Optional[float] = None,
    review_n_eff: float = 0.0,
    b_seq: float = 0.0,
    retention_adj: float = 0.0,
    passion_adj: float = 0.0,
    peak_adj: float = 0.0,
    niche_adj: float = 0.0,
    curatorial_cap: Optional[float] = None,
    age_months: float = 36.0,
    is_ongoing: bool = False,
    episodes_aired: Optional[int] = None,
    score_std: float = 1.25,
    ref_stats: Optional[Dict[str, Any]] = None,
    review_bias_offset: float = 0.0,
    west_weight: float = 0.35,
    east_weight: float = 0.65,
    asymmetric_connoisseur: bool = True,
    review_max_w: float = 0.28,
    review_eb_k: float = 7.0,
    review_cap: float = 0.30,
    k_rank: float = 0.40,
    cool_factor: float = 0.08,
) -> Dict[str, Any]:
    """
    Computes the unified, zero-drift Honest CQI v1.2 ('Кураторский CQI') metric with:
    - West vs Connoisseur macro-cluster balancing (asymmetric lift when connoisseurs rate higher)
    - Gateway-Residual Cult/Passion signal
    - Histogram Excess-10s PeakIntensity
    - Quality-Gated Niche Lift anchored to root franchise audience
    - Reviewer-mean-centered Student-t IRLS review aggregation
    - Softened sequel funnel & veteran-aware temporal recency shrinkage
    """
    cp_res = aggregate_cross_platform_zero_drift(
        observed_platform_scores,
        total_votes=total_votes,
        ref_stats=ref_stats,
        west_weight=west_weight,
        east_weight=east_weight,
        asymmetric_connoisseur=asymmetric_connoisseur,
    )
    base_score = cp_res["calibrated_base"]

    # Centered review signal (zero arbitrary offset; Student-t MLE directly vs calibrated_base)
    if review_mu is not None and review_n_eff > 0:
        centered_rev = float(review_mu) - float(review_bias_offset)
        rev_diff = centered_rev - base_score
        eb_rev_w = float(review_max_w) * (float(review_n_eff) / (float(review_n_eff) + float(review_eb_k)))
        cap = max(0.05, float(review_cap))
        rev_adj = cap * math.tanh((eb_rev_w * rev_diff) / cap)
    else:
        rev_adj = 0.0

    raw_curatorial = float(passion_adj) + float(peak_adj) + float(niche_adj)
    if curatorial_cap is not None and float(curatorial_cap) > 0.0:
        cap_c = float(curatorial_cap)
        curatorial_eff = cap_c * math.tanh(raw_curatorial / cap_c)
    else:
        curatorial_eff = raw_curatorial
    curatorial_comp = curatorial_eff - raw_curatorial

    raw_point = base_score + rev_adj + float(retention_adj) + curatorial_eff - float(b_seq)
    temp_res = calculate_temporal_recency_shrinkage(
        point_score=raw_point,
        age_months=age_months,
        is_ongoing=is_ongoing,
        total_votes=total_votes,
        score_std=score_std,
        k_rank=k_rank,
        cool_factor=cool_factor,
        episodes_aired=episodes_aired,
    )

    cqi_point = temp_res["mu_cooled"]
    return {
        "cqi": cqi_point,
        "cqi_rank": temp_res["cqi_rank"],
        "cqi_lcb": temp_res["ci_95"][0],
        "ci_95": temp_res["ci_95"],
        "calibrated_base": base_score,
        "z_cqi": cp_res["z_cqi"],
        "z_west": cp_res.get("z_west"),
        "z_east": cp_res.get("z_east"),
        "west_share": cp_res.get("west_share", 1.0),
        "east_share": cp_res.get("east_share", 0.0),
        "observed_platforms": cp_res["observed_platforms"],
        "missing_platforms": cp_res["missing_platforms"],
        "rev_adj": round(rev_adj, 4),
        "ret_adj": round(float(retention_adj), 4),
        "passion_adj": round(float(passion_adj), 4),
        "peak_adj": round(float(peak_adj), 4),
        "niche_adj": round(float(niche_adj), 4),
        "curatorial_adj": round(curatorial_eff, 4),
        "curatorial_compression": round(curatorial_comp, 4),
        "b_seq": round(float(b_seq), 3),
        "cooling_drift": temp_res["cooling_drift"],
        "sigma_age": temp_res["sigma_age"],
        "se_sample": temp_res["se_sample"],
        "se_total": temp_res["se_total"],
        "age_months": temp_res["age_months"],
        "delta": round(cqi_point - float(mal_score), 3),
    }
