"""Cohort-level calibration & histogram helpers extracted from cqi.py."""

from __future__ import annotations

import math
import statistics as _stats
from typing import Any, Dict, List, Optional, Tuple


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
