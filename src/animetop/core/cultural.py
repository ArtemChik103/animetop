"""
Cross-Cultural & Cross-Platform Zero-Drift Calibration for AnimeTop.
Normalizes observed ratings across MyAnimeList, AniList, Bangumi, and Filmarks
using Median/MAD robust Z-scores and empirical reference ECDF mapping.
Never fabricates or imputes missing platforms from MAL scores.
"""

import bisect
import json
import math
import os
import statistics
from functools import lru_cache
from typing import Any, Dict, List, Optional

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

# Fallback global baselines (computed from 1,906-title overlapping corpus; overridden dynamically when data exists)
PLATFORM_BASELINES: Dict[str, Dict[str, float]] = {
    "mal": {"median": 7.52, "mad": 0.52, "mean": 7.52, "std": 0.77, "scale": 10.0},
    "anilist": {"median": 7.60, "mad": 0.58, "mean": 7.55, "std": 0.85, "scale": 10.0},
    "bangumi": {"median": 7.00, "mad": 0.60, "mean": 6.95, "std": 0.90, "scale": 10.0},
    "anidb": {"median": 7.20, "mad": 0.65, "mean": 7.15, "std": 0.95, "scale": 10.0},
    "filmarks": {"median": 3.85, "mad": 0.25, "mean": 3.80, "std": 0.40, "scale": 5.0},
}

QUANTILE_PERCENTILES: List[float] = [
    0.00, 0.05, 0.10, 0.20, 0.35, 0.50, 0.65, 0.80, 0.90, 0.95, 0.98, 1.00
]

PLATFORM_QUANTILES: Dict[str, List[float]] = {
    "mal":      [1.00, 5.90, 6.40, 6.95, 7.30, 7.52, 7.90, 8.25, 8.58, 8.85, 9.10, 10.00],
    "anilist":  [1.00, 5.75, 6.25, 6.80, 7.20, 7.60, 7.95, 8.30, 8.62, 8.88, 9.10, 10.00],
    "bangumi":  [1.00, 4.80, 5.35, 6.00, 6.55, 7.00, 7.40, 7.80, 8.18, 8.48, 8.80, 10.00],
    "anidb":    [1.00, 4.90, 5.45, 6.10, 6.65, 7.20, 7.60, 8.05, 8.42, 8.72, 9.02, 10.00],
    "filmarks": [1.00, 2.75, 3.10, 3.40, 3.65, 3.85, 4.05, 4.25, 4.42, 4.58, 4.75, 5.00],
}

_ACTIVE_CAND_FILES = (
    "candidates_all_time.json",
    "candidates_2026_winter.json",
    "candidates_2026_spring.json",
    "candidates_2026_summer.json",
    "candidates_2026_fall.json",
    "candidates_2026_year.json",
    "candidates_2025_year.json",
    "candidates_2024_year.json",
    "candidates_2023_year.json",
    "candidates_2022_year.json",
    "candidates_2021_year.json",
    "candidates_2020_year.json",
)


def exact_anilist_score_from_cache(al_entry: Optional[Dict[str, Any]]) -> Optional[float]:
    """Computes continuous 10-point AniList score from scoreDistribution histogram if available."""
    if not isinstance(al_entry, dict):
        return None
    sd = al_entry.get("scoreDistribution") or {}
    tot = sum(int(v) for v in sd.values() if v is not None)
    if tot >= 50:
        weighted_sum = sum((int(k) / 10.0) * int(v) for k, v in sd.items() if v is not None)
        return round(weighted_sum / float(tot), 4)
    raw = al_entry.get("meanScore") or al_entry.get("averageScore")
    if raw is not None and float(raw) > 0:
        return round(float(raw) / 10.0, 4)
    return None


@lru_cache(maxsize=1)
def get_global_reference_stats() -> Dict[str, Any]:
    """
    Loads empirical reference distributions (sorted arrays, medians, MADs) from the
    overlapping multi-collection corpus on disk, including selection-bias-aligned
    Bangumi Z-parameters computed strictly over the overlapping MAL ∩ Bangumi set.
    """
    cand_dir = os.path.join(_BASE_DIR, "data", "candidates")
    al_cache_path = os.path.join(_BASE_DIR, "data", "anilist_metadata_cache.json")
    bgm_cache_path = os.path.join(_BASE_DIR, "data", "bangumi_cache.json")
    anidb_cache_path = os.path.join(_BASE_DIR, "data", "anidb_cache.json")
    film_cache_path = os.path.join(_BASE_DIR, "data", "filmarks_cache.json")
    al_cache: Dict[str, Any] = {}
    bgm_cache: Dict[str, Any] = {}
    anidb_cache: Dict[str, Any] = {}
    film_cache: Dict[str, Any] = {}
    if os.path.exists(al_cache_path):
        try:
            with open(al_cache_path, encoding="utf-8") as f:
                al_cache = json.load(f)
        except Exception:
            al_cache = {}
    if os.path.exists(bgm_cache_path):
        try:
            with open(bgm_cache_path, encoding="utf-8") as f:
                bgm_cache = json.load(f)
        except Exception:
            bgm_cache = {}
    if os.path.exists(anidb_cache_path):
        try:
            with open(anidb_cache_path, encoding="utf-8") as f:
                anidb_cache = json.load(f)
        except Exception:
            anidb_cache = {}
    if os.path.exists(film_cache_path):
        try:
            with open(film_cache_path, encoding="utf-8") as f:
                film_cache = json.load(f)
        except Exception:
            film_cache = {}

    seen_mal: Dict[int, float] = {}
    seen_mal_pop: Dict[int, int] = {}
    seen_al: Dict[int, float] = {}
    for fn in _ACTIVE_CAND_FILES:
        p = os.path.join(cand_dir, fn)
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                for it in json.load(f):
                    aid = it.get("anilist_id")
                    mid = it.get("mal_id") or aid
                    ms = it.get("mal_score")
                    if mid and ms is not None and float(ms) > 0:
                        seen_mal[int(mid)] = float(ms)
                    mem_raw = it.get("members") or it.get("popularity")
                    if mid and mem_raw is not None:
                        try:
                            mem_i = int(mem_raw)
                            if mem_i >= 100:
                                seen_mal_pop[int(mid)] = max(seen_mal_pop.get(int(mid), 0), mem_i)
                        except (TypeError, ValueError):
                            pass
                    if aid:
                        als = exact_anilist_score_from_cache(al_cache.get(str(aid)))
                        if als is None:
                            raw_cp = it.get("cross_platform_scores") or {}
                            if raw_cp.get("anilist") is not None:
                                als = float(raw_cp["anilist"])
                        if als is not None and als > 0:
                            seen_al[int(aid)] = float(als)
        except Exception:
            pass

    stats: Dict[str, Any] = {
        "sorted": {},
        "median": {k: v["median"] for k, v in PLATFORM_BASELINES.items()},
        "mad": {k: v["mad"] for k, v in PLATFORM_BASELINES.items()},
        "east_align": {},
        "kappa_bgm": 73.0,
    }

    if len(seen_mal) >= 50:
        vals = sorted(seen_mal.values())
        med = statistics.median(vals)
        mad = max(0.10, statistics.median([abs(x - med) for x in vals]))
        stats["sorted"]["mal"] = vals
        stats["median"]["mal"] = round(med, 4)
        stats["mad"]["mal"] = round(mad, 4)

    if len(seen_al) >= 50:
        vals_a = sorted(seen_al.values())
        med_a = statistics.median(vals_a)
        mad_a = max(0.10, statistics.median([abs(x - med_a) for x in vals_a]))
        stats["sorted"]["anilist"] = vals_a
        stats["median"]["anilist"] = round(med_a, 4)
        stats["mad"]["anilist"] = round(mad_a, 4)

    # Align Bangumi Z-scores to MAL's probit-Z distribution strictly on the overlap set
    # so elite-cohort sampling never biases Bangumi scores downward or upward.
    overlap_bgm: List[float] = []
    overlap_mal_z: List[float] = []
    sorted_mal = stats["sorted"].get("mal")
    if bgm_cache and sorted_mal and len(sorted_mal) >= 50:
        n_m = len(sorted_mal)
        for mid_s, entry in bgm_cache.items():
            if not isinstance(entry, dict) or not mid_s.isdigit():
                continue
            mid_i = int(mid_s)
            b_sc = float(entry.get("score") or 0.0)
            b_votes = int(entry.get("votes") or 0)
            if mid_i in seen_mal and b_sc > 0 and b_votes >= 20:
                ms = seen_mal[mid_i]
                lo = bisect.bisect_left(sorted_mal, ms)
                hi = bisect.bisect_right(sorted_mal, ms)
                pct = min(0.9999, max(0.0001, (0.5 * (lo + hi) + 0.5) / (n_m + 1.0)))
                overlap_mal_z.append(_inv_norm(pct))
                overlap_bgm.append(b_sc)
        if len(overlap_bgm) >= 30:
            bgm_med = statistics.median(overlap_bgm)
            bgm_mad = max(0.15, statistics.median([abs(x - bgm_med) for x in overlap_bgm]))
            mz_med = statistics.median(overlap_mal_z)
            mz_mad = max(0.15, statistics.median([abs(x - mz_med) for x in overlap_mal_z]))
            stats["median"]["bangumi"] = round(bgm_med, 4)
            stats["mad"]["bangumi"] = round(bgm_mad, 4)
            stats["east_align"]["bangumi"] = {
                "bgm_med": round(bgm_med, 4),
                "bgm_scale": round(1.4826 * bgm_mad, 4),
                "target_med": round(mz_med, 4),
                "target_scale": round(1.4826 * mz_mad, 4),
            }
        # Empirical audience scale ratio kappa_BGM = median(N_MAL / N_BGM_votes) over global overlap
        vol_ratios = [
            float(seen_mal_pop[int(mid_s)]) / float(entry["votes"])
            for mid_s, entry in bgm_cache.items()
            if isinstance(entry, dict)
            and mid_s.isdigit()
            and int(mid_s) in seen_mal_pop
            and int(entry.get("votes") or 0) >= 50
        ]
        if len(vol_ratios) >= 20:
            stats["kappa_bgm"] = round(max(10.0, min(200.0, statistics.median(vol_ratios))), 2)

    # Optional AniDB alignment strictly over MAL ∩ AniDB when data/anidb_cache.json is present
    if anidb_cache and sorted_mal and len(sorted_mal) >= 50:
        n_m = len(sorted_mal)
        ov_adb: List[float] = []
        ov_mz: List[float] = []
        for mid_s, entry in anidb_cache.items():
            if not isinstance(entry, dict) or not mid_s.isdigit():
                continue
            mid_i = int(mid_s)
            a_sc = float(entry.get("score") or 0.0)
            a_votes = int(entry.get("votes") or 0)
            if mid_i in seen_mal and a_sc > 0 and a_votes >= 50:
                ms = seen_mal[mid_i]
                lo = bisect.bisect_left(sorted_mal, ms)
                hi = bisect.bisect_right(sorted_mal, ms)
                pct = min(0.9999, max(0.0001, (0.5 * (lo + hi) + 0.5) / (n_m + 1.0)))
                ov_mz.append(_inv_norm(pct))
                ov_adb.append(a_sc)
        if len(ov_adb) >= 30:
            a_med = statistics.median(ov_adb)
            a_mad = max(0.15, statistics.median([abs(x - a_med) for x in ov_adb]))
            mz_med = statistics.median(ov_mz)
            mz_mad = max(0.15, statistics.median([abs(x - mz_med) for x in ov_mz]))
            stats["median"]["anidb"] = round(a_med, 4)
            stats["mad"]["anidb"] = round(a_mad, 4)
            stats["east_align"]["anidb"] = {
                "bgm_med": round(a_med, 4),
                "bgm_scale": round(1.4826 * a_mad, 4),
                "target_med": round(mz_med, 4),
                "target_scale": round(1.4826 * mz_mad, 4),
            }

    # Optional Filmarks alignment strictly over MAL ∩ Filmarks when data/filmarks_cache.json is present
    if film_cache and sorted_mal and len(sorted_mal) >= 50:
        n_m = len(sorted_mal)
        ov_fm: List[float] = []
        ov_fm_mz: List[float] = []
        for mid_s, entry in film_cache.items():
            if not isinstance(entry, dict) or not mid_s.isdigit():
                continue
            mid_i = int(mid_s)
            f_sc = float(entry.get("score") or 0.0)
            if mid_i in seen_mal and 0.5 < f_sc <= 5.0:
                ms = seen_mal[mid_i]
                lo = bisect.bisect_left(sorted_mal, ms)
                hi = bisect.bisect_right(sorted_mal, ms)
                pct = min(0.9999, max(0.0001, (0.5 * (lo + hi) + 0.5) / (n_m + 1.0)))
                ov_fm_mz.append(_inv_norm(pct))
                ov_fm.append(f_sc)
        if len(ov_fm) >= 30:
            f_med = statistics.median(ov_fm)
            f_mad = max(0.08, statistics.median([abs(x - f_med) for x in ov_fm]))
            mz_med = statistics.median(ov_fm_mz)
            mz_mad = max(0.15, statistics.median([abs(x - mz_med) for x in ov_fm_mz]))
            stats["median"]["filmarks"] = round(f_med, 4)
            stats["mad"]["filmarks"] = round(f_mad, 4)
            stats["east_align"]["filmarks"] = {
                "bgm_med": round(f_med, 4),
                "bgm_scale": round(1.4826 * f_mad, 4),
                "target_med": round(mz_med, 4),
                "target_scale": round(1.4826 * mz_mad, 4),
            }

    return stats


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _inv_norm(p: float) -> float:
    clamped = min(0.9999, max(0.0001, float(p)))
    lo, hi = -4.5, 4.5
    for _ in range(36):
        mid = 0.5 * (lo + hi)
        if _norm_cdf(mid) < clamped:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def calculate_platform_z(
    score: float,
    platform: str,
    ref_stats: Optional[Dict[str, Any]] = None,
) -> float:
    """
    Computes robust Median/MAD Z-score for an observed platform rating:
        Z = (Score - Median_p) / (1.4826 * MAD_p)
    """
    p_lower = platform.lower()
    base = PLATFORM_BASELINES.get(p_lower, PLATFORM_BASELINES["mal"])
    val = float(score)
    if base["scale"] == 5.0 and val > 5.0:
        val = val / 2.0

    stats = ref_stats or get_global_reference_stats()
    med = float(stats.get("median", {}).get(p_lower, base["median"]))
    mad = float(stats.get("mad", {}).get(p_lower, base["mad"]))
    scale = max(1e-4, 1.4826 * mad)
    return (val - med) / scale


def score_to_ecdf_percentile(
    score: float,
    platform: str,
    ref_stats: Optional[Dict[str, Any]] = None,
) -> float:
    """
    Maps a platform score to its empirical percentile rank in (0.0001, 0.9999).
    Uses exact reference sorted array when available, with piecewise knot fallback.
    """
    p_lower = platform.lower()
    base = PLATFORM_BASELINES.get(p_lower, {"scale": 10.0})
    val = float(score)
    if base["scale"] == 5.0 and val > 5.0:
        val = val / 2.0

    stats = ref_stats or get_global_reference_stats()
    sorted_arr = stats.get("sorted", {}).get(p_lower)
    if sorted_arr and len(sorted_arr) >= 20:
        n = len(sorted_arr)
        lo = bisect.bisect_left(sorted_arr, val)
        hi = bisect.bisect_right(sorted_arr, val)
        rank = 0.5 * (lo + hi)
        return min(0.9999, max(0.0001, (rank + 0.5) / (n + 1.0)))

    knots = PLATFORM_QUANTILES.get(p_lower, PLATFORM_QUANTILES["mal"])
    pcts = QUANTILE_PERCENTILES
    if val <= knots[0]:
        return 0.0001
    if val >= knots[-1]:
        return 0.9999
    for i in range(len(knots) - 1):
        if knots[i] <= val <= knots[i + 1]:
            span = knots[i + 1] - knots[i]
            frac = (val - knots[i]) / span if span > 0 else 0.0
            return min(0.9999, max(0.0001, pcts[i] + frac * (pcts[i + 1] - pcts[i])))
    return 0.50


def percentile_to_score(
    percentile: float,
    platform: str = "mal",
    ref_stats: Optional[Dict[str, Any]] = None,
) -> float:
    """
    Inverts the reference ECDF: maps percentile rank (0, 1) to target platform scale.
    """
    p_lower = platform.lower()
    clamped = min(0.9999, max(0.0001, float(percentile)))
    stats = ref_stats or get_global_reference_stats()
    sorted_arr = stats.get("sorted", {}).get(p_lower)
    if sorted_arr and len(sorted_arr) >= 20:
        n = len(sorted_arr)
        pos = max(0.0, min(n - 1.0, clamped * (n + 1.0) - 0.5))
        i = int(math.floor(pos))
        j = min(n - 1, i + 1)
        frac = pos - i
        return round(sorted_arr[i] * (1.0 - frac) + sorted_arr[j] * frac, 4)

    knots = PLATFORM_QUANTILES.get(p_lower, PLATFORM_QUANTILES["mal"])
    pcts = QUANTILE_PERCENTILES
    for i in range(len(pcts) - 1):
        if pcts[i] <= clamped <= pcts[i + 1]:
            span = pcts[i + 1] - pcts[i]
            frac = (clamped - pcts[i]) / span if span > 0 else 0.0
            return round(knots[i] + frac * (knots[i + 1] - knots[i]), 3)
    return knots[len(knots) // 2]


def quantile_mapping(
    score: float,
    source_platform: str,
    target_platform: str = "mal",
    ref_stats: Optional[Dict[str, Any]] = None,
) -> float:
    """Maps a score from source_platform to target_platform preserving percentile rank."""
    s_plat = source_platform.lower()
    t_plat = target_platform.lower()
    if s_plat == t_plat:
        base = PLATFORM_BASELINES.get(s_plat, {"scale": 10.0})
        if base["scale"] == 5.0 and score > 5.0:
            return round(float(score) / 2.0, 3)
        return round(float(score), 3)
    pct = score_to_ecdf_percentile(score, s_plat, ref_stats=ref_stats)
    return percentile_to_score(pct, t_plat, ref_stats=ref_stats)


def calibrate_score_to_mal_scale(
    score: float,
    platform: str,
    method: str = "quantile",
    ref_stats: Optional[Dict[str, Any]] = None,
) -> float:
    """Calibrates an observed platform score onto the reference MAL scale [1.0, 10.0]."""
    p_lower = platform.lower()
    if p_lower == "mal":
        return round(float(score), 3)
    if method == "quantile":
        return quantile_mapping(score, p_lower, "mal", ref_stats=ref_stats)
    z = calculate_platform_z(score, p_lower, ref_stats=ref_stats)
    stats = ref_stats or get_global_reference_stats()
    mal_med = float(stats.get("median", {}).get("mal", 7.52))
    mal_mad = float(stats.get("mad", {}).get("mal", 0.52))
    calibrated = mal_med + 1.4826 * mal_mad * z
    return round(max(1.0, min(10.0, calibrated)), 3)


def aggregate_cross_platform_zero_drift(
    observed_scores: Dict[str, Optional[float]],
    total_votes: int = 5000,
    ref_stats: Optional[Dict[str, Any]] = None,
    west_weight: float = 0.35,
    east_weight: float = 0.65,
    asymmetric_connoisseur: bool = False,
) -> Dict[str, Any]:
    """
    Zero-drift West vs Connoisseur macro-cluster calibration over genuinely observed platforms ONLY:
    1. Converts each observed platform score to probit Z-score (selection-bias-aligned for Bangumi/AniDB).
    2. Aggregates into two cultural/critical macro-clusters (avoiding MAL+AniList double counting):
         z_West = 0.50 * z_MAL + 0.50 * z_AniList  (over observed West)
         z_Connoisseur = 0.45 * z_Bangumi + 0.30 * z_AniDB + 0.25 * z_Filmarks  (over observed)
    3. When asymmetric_connoisseur=True and z_Connoisseur > z_West, smoothly raises connoisseur
       share (up to base + 0.10, capped at 0.82) to honor high-barrier masterpieces without penalizing
       locally polarizing titles.
    4. Applies Empirical Bayes shrinkage toward Z = 0 for very small vote counts and projects
       back onto the MAL reference ECDF.
    """
    stats = ref_stats or get_global_reference_stats()
    west_sub_w = {"mal": 0.50, "anilist": 0.50}
    conn_sub_w = {"bangumi": 0.45, "anidb": 0.30, "filmarks": 0.25}
    east_align = stats.get("east_align") or {}

    z_map: Dict[str, float] = {}
    mad_z_map: Dict[str, float] = {}
    observed_platforms: List[str] = []
    missing_platforms: List[str] = []

    for plat in ("mal", "anilist", "bangumi", "anidb", "filmarks"):
        val = observed_scores.get(plat)
        if val is not None and float(val) > 0:
            observed_platforms.append(plat)
            if plat in ("bangumi", "anidb", "filmarks") and plat in east_align:
                ea = east_align[plat]
                z_raw = (float(val) - ea["bgm_med"]) / max(1e-4, ea["bgm_scale"])
                z_aligned = ea["target_med"] + ea["target_scale"] * z_raw
                z_map[plat] = round(max(-3.5, min(3.5, z_aligned)), 4)
            else:
                pct = score_to_ecdf_percentile(float(val), plat, ref_stats=stats)
                z_map[plat] = round(_inv_norm(pct), 4)
            mad_z_map[plat] = round(calculate_platform_z(float(val), plat, ref_stats=stats), 4)
        else:
            missing_platforms.append(plat)

    if not z_map:
        return {
            "calibrated_base": 7.50,
            "z_cqi": 0.0,
            "z_west": None,
            "z_east": None,
            "west_share": 0.0,
            "east_share": 0.0,
            "probit_z": {},
            "mad_z": {},
            "observed_platforms": [],
            "missing_platforms": ["mal", "anilist", "bangumi", "anidb", "filmarks"],
        }

    # Macro-cluster West (MAL + AniList)
    west_obs = [p for p in ("mal", "anilist") if p in z_map]
    z_west: Optional[float] = None
    if west_obs:
        w_sum = sum(west_sub_w[p] for p in west_obs)
        z_west = sum(west_sub_w[p] * z_map[p] for p in west_obs) / w_sum

    # Connoisseur macro-cluster (Bangumi + optional AniDB + Filmarks)
    east_obs = [p for p in ("bangumi", "anidb", "filmarks") if p in z_map]
    z_east: Optional[float] = None
    if east_obs:
        e_sum = sum(conn_sub_w[p] for p in east_obs)
        z_east = sum(conn_sub_w[p] * z_map[p] for p in east_obs) / e_sum

    if z_west is not None and z_east is not None:
        tot_we = max(1e-6, float(west_weight) + float(east_weight))
        east_share = float(east_weight) / tot_we
        if asymmetric_connoisseur:
            pos_diff = max(0.0, z_east - z_west)
            lift = 0.10 * math.tanh(pos_diff / 0.60)
            east_share = min(0.82, east_share + lift)
        west_share = 1.0 - east_share
        mu_z = west_share * z_west + east_share * z_east
    elif z_west is not None:
        west_share, east_share = 1.0, 0.0
        mu_z = z_west
    else:
        west_share, east_share = 0.0, 1.0
        mu_z = float(z_east or 0.0)

    # Empirical Bayes shrinkage toward global median (z = 0) only for low vote counts
    v_count = max(10, int(total_votes))
    eb_weight = v_count / (v_count + 250.0)
    z_shrunk = eb_weight * mu_z

    calibrated_base = percentile_to_score(_norm_cdf(z_shrunk), "mal", ref_stats=stats)
    return {
        "calibrated_base": round(calibrated_base, 3),
        "z_cqi": round(z_shrunk, 4),
        "z_west": round(z_west, 4) if z_west is not None else None,
        "z_east": round(z_east, 4) if z_east is not None else None,
        "west_share": round(west_share, 2),
        "east_share": round(east_share, 2),
        "probit_z": z_map,
        "mad_z": mad_z_map,
        "observed_platforms": observed_platforms,
        "missing_platforms": missing_platforms,
    }


def calculate_cultural_resonance(
    scores: Dict[str, Optional[float]],
    is_donghua: bool = False,
    country: str = "JP",
    ref_stats: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Computes Cultural Resonance Index (CRI) strictly across observed platforms.
    CRI = std(Z_observed) using selection-bias-aligned Z-scores for East/Connoisseur
    platforms when available, matching aggregate_cross_platform_zero_drift().
    """
    stats = ref_stats or get_global_reference_stats()
    east_align = stats.get("east_align") or {}
    z_map: Dict[str, float] = {}
    for p, val in scores.items():
        p_low = p.lower()
        if p_low in PLATFORM_BASELINES and val is not None and float(val) > 0:
            fv = float(val)
            if p_low in ("bangumi", "anidb", "filmarks") and p_low in east_align:
                ea = east_align[p_low]
                z_raw = (fv - ea["bgm_med"]) / max(1e-4, ea["bgm_scale"])
                z_map[p_low] = round(max(-3.5, min(3.5, ea["target_med"] + ea["target_scale"] * z_raw)), 3)
            else:
                z_map[p_low] = round(calculate_platform_z(fv, p_low, ref_stats=stats), 3)

    if len(z_map) < 2:
        return {
            "cri": 0.0,
            "mean_z": round(next(iter(z_map.values()), 0.0), 3),
            "status": "Недостаточно платформ",
            "badge": "Дунхуа (CN)" if (is_donghua or country == "CN") else "Только 1 платформа",
            "z_scores": z_map,
        }

    z_vals = list(z_map.values())
    mean_z = sum(z_vals) / len(z_vals)
    variance = sum((z - mean_z) ** 2 for z in z_vals) / len(z_vals)
    cri = round(math.sqrt(variance), 3)

    status = "Умеренный консенсус"
    badge = "Международный релиз"

    z_jp = z_map.get("filmarks")
    z_mal = z_map.get("mal")
    z_bgm = z_map.get("bangumi")
    z_al = z_map.get("anilist")

    if is_donghua or country == "CN":
        status = "Китайская анимация"
        badge = "Дунхуа-релиз (CN)"
    elif cri <= 0.25 and mean_z >= 1.75:
        status = "Глобальный шедевр"
        badge = "Глобальный шедевр"
    elif cri <= 0.40 and mean_z >= 1.15:
        status = "Высокий консенсус"
        badge = "Высокий консенсус"
    elif z_jp is not None and z_mal is not None and (z_jp - z_mal) >= 0.9:
        status = "Японский фаворит"
        badge = "Японский фаворит"
    elif z_bgm is not None and z_mal is not None and (z_bgm - z_mal) >= 0.9:
        status = "Азиатский фаворит"
        badge = "Азиатский фаворит"
    elif z_mal is not None and z_al is not None and (z_mal - z_al) >= 0.55:
        status = "Склонность MAL"
        badge = "Выше на MAL"
    elif z_mal is not None and z_al is not None and (z_al - z_mal) >= 0.55:
        status = "Склонность AniList"
        badge = "Выше на AniList"
    elif cri > 0.75:
        status = "Культурная дивергенция"
        badge = "Расхождение платформ"
    elif mean_z >= 0.75:
        status = "Высокий интерес"
        badge = "Одобрение аудитории"

    return {
        "cri": cri,
        "mean_z": round(mean_z, 3),
        "status": status,
        "badge": badge,
        "z_scores": z_map,
    }
