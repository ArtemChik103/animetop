"""
Robust Bayesian Core & Student-t IRLS Aggregation for AnimeTop.
Provides heavy-tailed Student-t location & scale estimation (nu=4) with
exogenous reviewer credibility weights and Kish effective sample size.
"""

import math
import re
from typing import Any, Dict, List, Optional, Tuple


def estimate_student_t_location_scale(
    scores: List[float],
    nu: float = 4.0,
    max_iter: int = 40,
    tol: float = 1e-5,
) -> Tuple[float, float, List[float]]:
    """
    Fits a robust Student-t location (mu) and scale (sigma) via IRLS,
    downweighting extreme rating outliers without truncating valid consensus.
    """
    if not scores:
        return 7.50, 1.00, []
    n = len(scores)
    if n == 1:
        return round(float(scores[0]), 3), 0.50, [1.0]

    mu = sum(scores) / n
    var = sum((x - mu) ** 2 for x in scores) / max(1, n - 1)
    sigma = math.sqrt(max(0.15, var))
    weights = [1.0] * n

    for _ in range(max_iter):
        new_weights = []
        for x in scores:
            z = (x - mu) / max(0.15, sigma)
            w = (nu + 1.0) / (nu + z * z)
            new_weights.append(w)

        sum_w = sum(new_weights)
        if sum_w <= 1e-8:
            break

        new_mu = sum(w * x for w, x in zip(new_weights, scores, strict=False)) / sum_w
        weighted_var = sum(w * ((x - new_mu) ** 2) for w, x in zip(new_weights, scores, strict=False)) / n
        new_sigma = math.sqrt(max(0.15, weighted_var))

        if abs(new_mu - mu) < tol and abs(new_sigma - sigma) < tol:
            mu, sigma, weights = new_mu, new_sigma, new_weights
            break
        mu, sigma, weights = new_mu, new_sigma, new_weights

    return round(mu, 3), round(sigma, 3), [round(w, 4) for w in weights]


def estimate_weighted_student_t(
    scores: List[float],
    exogenous_weights: Optional[List[float]] = None,
    nu: float = 4.0,
    max_iter: int = 35,
) -> Tuple[float, float, float, List[float]]:
    """
    Weighted Student-t IRLS combining strictly exogenous weights w_i with heavy-tailed t weights.
    Computes Kish effective sample size n_eff = (sum eff_w)^2 / sum(eff_w^2) <= len(scores)
    so non-uniform weighting never inflates effective sample size in Empirical Bayes shrinkage.
    """
    n = len(scores)
    if n == 0:
        return 7.50, 1.00, 0.0, []
    base_w = [float(w) for w in exogenous_weights] if (exogenous_weights and len(exogenous_weights) == n) else [1.0] * n
    # Normalize exogenous weights to mean 1.0
    mean_bw = sum(base_w) / float(n)
    if mean_bw > 1e-8:
        base_w = [max(0.05, w / mean_bw) for w in base_w]
    else:
        base_w = [1.0] * n

    if n == 1:
        return round(float(scores[0]), 3), 0.75, 1.0, [1.0]

    mu = sum(s * w for s, w in zip(scores, base_w, strict=False)) / sum(base_w)
    var = sum(w * ((s - mu) ** 2) for s, w in zip(scores, base_w, strict=False)) / sum(base_w)
    sigma = math.sqrt(max(0.25, var))
    eff_w = list(base_w)

    for _ in range(max_iter):
        eff_w = [w * (nu + 1.0) / (nu + ((s - mu) / max(0.25, sigma)) ** 2) for s, w in zip(scores, base_w, strict=False)]
        sw = sum(eff_w)
        if sw <= 1e-8:
            break
        new_mu = sum(ew * s for ew, s in zip(eff_w, scores, strict=False)) / sw
        new_sigma = math.sqrt(max(0.25, sum(ew * ((s - new_mu) ** 2) for ew, s in zip(eff_w, scores, strict=False)) / sw))
        if abs(new_mu - mu) < 1e-4 and abs(new_sigma - sigma) < 1e-4:
            mu, sigma = new_mu, new_sigma
            break
        mu, sigma = new_mu, new_sigma

    sw = sum(eff_w)
    sw2 = sum(w * w for w in eff_w)
    kish_n = min(float(n), (sw * sw) / max(1e-8, sw2))
    return round(mu, 3), round(sigma, 3), round(kish_n, 2), [round(w, 4) for w in eff_w]


def calculate_hdi_95(
    mu: float,
    sigma: float,
    sample_size: int,
    effective_n: Optional[float] = None,
    nu: float = 4.0,
) -> Tuple[float, float]:
    n_eff = effective_n if effective_n is not None and effective_n > 0 else float(max(1, sample_size))
    df = max(nu, n_eff - 1.0) if n_eff > 1 else nu
    try:
        from scipy.stats import t as _student_t_dist
        t_crit = float(_student_t_dist.ppf(0.975, df))
    except Exception:
        if df <= 2.0:
            t_crit = 4.303
        elif df <= 4.0:
            t_crit = 2.776
        elif df <= 10.0:
            t_crit = 2.228
        elif df <= 20.0:
            t_crit = 2.086
        else:
            t_crit = 1.960

    # Asymptotic MLE variance inflation factor for Student-t location: sqrt((nu + 3) / (nu + 1))
    fisher_factor = math.sqrt((nu + 3.0) / (nu + 1.0)) if nu > 0 else 1.0
    se = (sigma * fisher_factor) / math.sqrt(max(1.0, n_eff))
    margin = t_crit * se
    return round(max(1.0, mu - margin), 3), round(min(10.0, mu + margin), 3)


def calculate_lexical_entropy(text: str) -> Dict[str, float]:
    """Computes Shannon lexical entropy & TTR across Latin, Cyrillic, and CJK text."""
    cjk_pattern = r"[\u4e00-\u9fff\u3040-\u30ff]"
    cjk_tokens = re.findall(cjk_pattern, text.lower())
    non_cjk_cleaned = re.sub(cjk_pattern, " ", text.lower())
    cleaned_words = re.sub(r"[^\w\s]", " ", non_cjk_cleaned).strip().split()
    words = cleaned_words + cjk_tokens
    total_words = len(words)
    if total_words <= 0:
        return {"entropy": 0.0, "ttr": 0.0, "word_count": 0, "information_multiplier": 0.60}

    freqs: Dict[str, int] = {}
    for w in words:
        freqs[w] = freqs.get(w, 0) + 1

    distinct_count = len(freqs)
    ttr = distinct_count / float(total_words)
    entropy = -sum((cnt / float(total_words)) * math.log2(cnt / float(total_words)) for cnt in freqs.values())

    if total_words < 10 or entropy < 2.0:
        mult = 0.65
    elif total_words >= 40 and entropy >= 3.8:
        mult = 1.15
    else:
        mult = 1.00

    return {
        "entropy": round(entropy, 3),
        "ttr": round(ttr, 3),
        "word_count": total_words,
        "information_multiplier": round(mult, 3),
    }


def effective_reaction_helpful_count(review: Dict[str, Any]) -> int:
    """
    Validated `analysis_2x_no_meme` exogenous vote proxy (n=1,850, +0.0228 rho vs East_z over overall helpful_count):
    nice + love_it + 2 * (informative + well_written + creative), zeroed for meme-dominated reviews.
    """
    if bool(review.get("is_funny_dominated")):
        return 0
    rx = review.get("reactions")
    if isinstance(rx, dict) and rx:
        return (
            max(0, int(rx.get("nice") or 0))
            + max(0, int(rx.get("love_it") or 0))
            + 2
            * (
                max(0, int(rx.get("informative") or 0))
                + max(0, int(rx.get("well_written") or 0))
                + max(0, int(rx.get("creative") or 0))
            )
        )
    return max(0, int(review.get("helpful_count") or review.get("upvotes") or 0))


def compute_robust_bayesian_summary(
    scores: List[float],
    reviews_data: Optional[List[Dict[str, Any]]] = None,
    nu: float = 4.0,
    reviewer_baselines: Optional[Dict[str, Any]] = None,
    extra_scores: Optional[List[float]] = None,
) -> Dict[str, Any]:
    """
    Computes robust Student-t summary with proxy credibility weights (helpfulness/length/meme),
    optional Reviewer Mean-Centering (from real repeat-author histories), and Kish effective N.
    Unauthored extra_scores (e.g. historical parquet ratings) are appended with neutral weight 1.0
    so authored reviews never silently lose mean-centering or credibility weights.
    """
    if not scores and not extra_scores:
        return {
            "student_t_mean": 7.50,
            "student_t_scale": 1.00,
            "hdi_95": [6.50, 8.50],
            "effective_n": 0.0,
            "outlier_penalty_ratio": 0.0,
            "avg_lexical_entropy": 0.0,
            "centered_reviews_count": 0,
            "avg_reviewer_strictness": 0.0,
        }

    eff_scores = [float(s) for s in scores]
    centered_count = 0
    bias_diffs: List[float] = []
    if reviewer_baselines and reviews_data and len(reviews_data) == len(scores):
        g_mean = float(reviewer_baselines.get("global_mean", 7.50))
        u_means = reviewer_baselines.get("user_means") or {}
        for idx, r in enumerate(reviews_data):
            u = r.get("username") or r.get("user") or r.get("author")
            if not u:
                continue
            uk = str(u).strip().lower()
            if uk in u_means:
                u_bias = float(u_means[uk]) - g_mean
                eff_scores[idx] = max(1.0, min(10.0, eff_scores[idx] - u_bias))
                centered_count += 1
                bias_diffs.append(u_bias)

    exog_w: Optional[List[float]] = None
    if reviews_data and len(reviews_data) == len(scores):
        exog_w = []
        for r in reviews_data:
            w = 1.0
            is_meme = bool(r.get("is_funny_dominated"))
            if is_meme:
                w *= 0.25
            txt = str(r.get("text") or r.get("body") or "")
            if len(txt) >= 300:
                w *= 1.15
            if not is_meme:
                eff_votes = effective_reaction_helpful_count(r)
                w *= 1.0 + 0.20 * math.log1p(eff_votes)
            exog_w.append(w)

    if extra_scores:
        clean_extra = [float(x) for x in extra_scores if x is not None and 1.0 <= float(x) <= 10.0]
        if clean_extra:
            base_w_list = exog_w if exog_w is not None else [1.0] * len(eff_scores)
            eff_scores = eff_scores + clean_extra
            exog_w = base_w_list + [1.0] * len(clean_extra)

    mu_t, sigma_t, kish_n, _eff_weights = estimate_weighted_student_t(eff_scores, exogenous_weights=exog_w, nu=nu)
    hdi_low, hdi_high = calculate_hdi_95(mu_t, sigma_t, sample_size=len(eff_scores), effective_n=kish_n, nu=nu)
    # Count genuine Student-t rating outliers independently of base credibility weights
    # (so low-weight funny/meme reviews matching consensus are not falsely flagged as outliers).
    outliers_count = sum(
        1
        for x in eff_scores
        if ((nu + 1.0) / (nu + ((x - mu_t) / max(0.25, sigma_t)) ** 2)) < 0.65
    )
    outlier_ratio = round(outliers_count / float(max(1, len(eff_scores))), 3)

    entropy_vals = []
    if reviews_data:
        for r in reviews_data[:60]:
            txt = r.get("text") or r.get("body") or r.get("text_ru") or ""
            if txt:
                entropy_vals.append(calculate_lexical_entropy(str(txt))["entropy"])
    avg_entropy = round(sum(entropy_vals) / len(entropy_vals), 3) if entropy_vals else 0.0
    avg_strict = round(sum(bias_diffs) / len(bias_diffs), 4) if bias_diffs else 0.0

    return {
        "student_t_mean": mu_t,
        "student_t_scale": sigma_t,
        "hdi_95": [hdi_low, hdi_high],
        "effective_n": kish_n,
        "outlier_penalty_ratio": outlier_ratio,
        "avg_lexical_entropy": avg_entropy,
        "centered_reviews_count": centered_count,
        "avg_reviewer_strictness": avg_strict,
    }
