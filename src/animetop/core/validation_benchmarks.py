"""
Full-catalog holdout, Pareto sensitivity, and 5-year rating survival benchmarks.
Extracted from validation.py for maintainability; re-exported from validation.py
so existing callers remain unchanged.
"""

from __future__ import annotations

import concurrent.futures
import json
import math
import os
from typing import Any, Callable, Dict, List, Optional

from .validation_stats import _spearman_corr

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def _load_unique_collection_items() -> List[Dict[str, Any]]:
    coll_dir = os.path.join(_BASE_DIR, "public", "data", "collections")
    if not os.path.isdir(coll_dir):
        return []
    seen: Dict[str, Dict[str, Any]] = {}
    for fname in sorted(os.listdir(coll_dir)):
        if not fname.endswith(".json") or fname == "all_time_top100.json":
            continue
        try:
            items = json.load(open(os.path.join(coll_dir, fname), encoding="utf-8"))
        except Exception:
            continue
        for it in items:
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid and mid not in seen:
                seen[mid] = it
    at_path = os.path.join(coll_dir, "all_time_top100.json")
    if os.path.exists(at_path):
        for it in json.load(open(at_path, encoding="utf-8")):
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid:
                seen[mid] = it
    return list(seen.values())


def run_full_catalog_holdout_benchmark_impl(
    bootstrap_fn: Callable[[List[float], List[float], List[float], int, int], Dict[str, Any]],
) -> Dict[str, Any]:
    items = _load_unique_collection_items()
    rows: List[Dict[str, float]] = []
    for it in items:
        cult = it.get("cultural") or {}
        zs = cult.get("z_scores") or {}
        east_vals = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        if not east_vals or cult.get("mal") is None or cult.get("anilist") is None:
            continue
        rows.append(
            {
                "east": sum(east_vals) / float(len(east_vals)),
                "mal": float(cult["mal"]),
                "al": float(cult["anilist"]),
                "west": 0.5 * float(cult["mal"]) + 0.5 * float(cult["anilist"]),
                "rev": float(it.get("rev_adj") or 0.0),
                "passion": float(it.get("passion_adj") or 0.0),
                "peak": float(it.get("peak_adj") or 0.0),
                "members": float((it.get("sequel_info") or {}).get("members_root") or it.get("members") or 0.0),
            }
        )
    if len(rows) < 50:
        return {}

    def _eval(sub: List[Dict[str, float]]) -> Dict[str, Any]:
        east = [r["east"] for r in sub]
        mal = [r["mal"] for r in sub]
        west = [r["west"] for r in sub]
        west_rev = [r["west"] + r["rev"] for r in sub]
        mal_rev = [r["mal"] + r["rev"] for r in sub]
        west_ed = [r["west"] + r["passion"] + r["peak"] for r in sub]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            f_wr_m = pool.submit(bootstrap_fn, west_rev, mal, east, 2000, 42)
            f_wr_w = pool.submit(bootstrap_fn, west_rev, west, east, 2000, 42)
            f_mr_m = pool.submit(bootstrap_fn, mal_rev, mal, east, 2000, 42)
            f_we_m = pool.submit(bootstrap_fn, west_ed, mal, east, 2000, 42)
            boot_map = {
                "west_plus_rev_vs_mal": f_wr_m.result(),
                "west_plus_rev_vs_west_avg": f_wr_w.result(),
                "mal_plus_rev_vs_mal": f_mr_m.result(),
                "west_plus_editorial_vs_mal": f_we_m.result(),
            }
        return {
            "sample_size": len(sub),
            "spearman_mal": _spearman_corr(mal, east),
            "spearman_west_avg": _spearman_corr(west, east),
            "spearman_west_plus_rev": _spearman_corr(west_rev, east),
            "spearman_mal_plus_rev": _spearman_corr(mal_rev, east),
            "spearman_west_plus_editorial": _spearman_corr(west_ed, east),
            "bootstrap_2000": boot_map,
        }

    all_res = _eval(rows)
    niche_rows = [r for r in rows if r["members"] < 400_000.0]
    niche_res = _eval(niche_rows) if len(niche_rows) >= 30 else {}
    return {
        "sample_size": len(rows),
        "heldout_target": "mean_z(Bangumi, AniDB, Filmarks) — full catalog zero eastern leakage",
        "all_titles": all_res,
        "niche_under_400k": niche_res,
    }


def run_pareto_sensitivity_analysis() -> Dict[str, Any]:
    at_path = os.path.join(_BASE_DIR, "public", "data", "collections", "all_time_top100.json")
    if not os.path.exists(at_path):
        return {}
    items = json.load(open(at_path, encoding="utf-8"))
    if not items:
        return {}

    def _east_z(it: Dict[str, Any]) -> Optional[float]:
        zs = (it.get("cultural") or {}).get("z_scores") or {}
        vals = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        return sum(vals) / float(len(vals)) if vals else None

    c_max_sweep: List[Dict[str, Any]] = []
    for c_max in (0.0, 0.12, 0.24, 0.36, 0.48):
        scored = []
        holdout_x: List[float] = []
        holdout_y: List[float] = []
        for it in items:
            base = float(it.get("calibrated_base") or it.get("mal_score") or 0.0)
            rev = float(it.get("rev_adj") or 0.0)
            ret = float(it.get("ret_adj") or 0.0)
            cur_sum = float(it.get("passion_adj") or 0.0) + float(it.get("peak_adj") or 0.0) + float(it.get("niche_adj") or 0.0)
            sat = c_max * math.tanh(cur_sum / c_max) if c_max > 0 else 0.0
            scored.append((base + rev + ret + sat, it))
            ez = _east_z(it)
            cult = it.get("cultural") or {}
            if ez is not None and cult.get("mal") is not None and cult.get("anilist") is not None:
                west = 0.5 * float(cult["mal"]) + 0.5 * float(cult["anilist"])
                west_sum = float(it.get("passion_adj") or 0.0) + float(it.get("peak_adj") or 0.0)
                w_sat = c_max * math.tanh(west_sum / c_max) if c_max > 0 else 0.0
                holdout_x.append(west + w_sat)
                holdout_y.append(ez)
        scored.sort(key=lambda pair: pair[0], reverse=True)
        top50 = [x for _, x in scored[:50]]
        niche50 = sum(1 for x in top50 if int((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0) < 400_000)
        bgm = [float(x["cultural"]["bangumi"]) for x in top50 if (x.get("cultural") or {}).get("bangumi") is not None]
        c_max_sweep.append(
            {
                "c_max": c_max,
                "niche_under_400k_in_top50": niche50,
                "avg_bangumi_top50": round(sum(bgm) / max(1, len(bgm)), 3),
                "holdout_spearman_no_east_leakage": _spearman_corr(holdout_x, holdout_y),
            }
        )

    rev_sweep: List[Dict[str, Any]] = []
    for mult in (0.0, 0.5, 1.0, 1.5, 2.0):
        hx: List[float] = []
        hy: List[float] = []
        scored_r = []
        for it in items:
            base = float(it.get("calibrated_base") or it.get("mal_score") or 0.0)
            rev = float(it.get("rev_adj") or 0.0) * mult
            scored_r.append((base + rev, it))
            ez = _east_z(it)
            cult = it.get("cultural") or {}
            if ez is not None and cult.get("mal") is not None and cult.get("anilist") is not None:
                hx.append(0.5 * float(cult["mal"]) + 0.5 * float(cult["anilist"]) + rev)
                hy.append(ez)
        scored_r.sort(key=lambda pair: pair[0], reverse=True)
        top50 = [x for _, x in scored_r[:50]]
        niche50 = sum(1 for x in top50 if int((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0) < 400_000)
        rev_sweep.append(
            {
                "rev_multiplier": mult,
                "niche_under_400k_in_top50": niche50,
                "holdout_spearman_west_plus_rev": _spearman_corr(hx, hy),
            }
        )

    return {"c_max_sweep": c_max_sweep, "review_weight_sweep": rev_sweep}


def run_five_year_survival_validation() -> Dict[str, Any]:
    tl_path = os.path.join(_BASE_DIR, "data", "rating_timeline_cache.json")
    if not os.path.exists(tl_path):
        return {}
    tl_cache = json.load(open(tl_path, encoding="utf-8"))
    items = _load_unique_collection_items()

    deltas: List[float] = []
    late_means: List[float] = []
    early_means: List[float] = []
    mal_list: List[float] = []
    passion_list: List[float] = []
    peak_list: List[float] = []
    rev_list: List[float] = []
    rev_raw_list: List[float] = []
    mal_plus_rev_list: List[float] = []
    members_list: List[int] = []
    shrink_w_list: List[float] = []
    tot_n_list: List[int] = []

    for it in items:
        mid = str(it.get("mal_id") or it.get("id") or "")
        series = tl_cache.get(mid) or []
        if len(series) < 2 or (series[-1]["year"] - series[0]["year"]) < 5:
            continue
        total_n = sum(int(p.get("count") or 0) for p in series)
        if total_n < 10:
            continue
        y0 = int(series[0]["year"])
        y1 = int(series[-1]["year"])
        early_pts = [p for p in series if int(p["year"]) <= y0 + 1]
        late_pts = [p for p in series if int(p["year"]) >= y1 - 1]
        e_cnt = sum(int(p["count"]) for p in early_pts)
        l_cnt = sum(int(p["count"]) for p in late_pts)
        if e_cnt < 2 or l_cnt < 2:
            continue
        e_mean = sum(float(p["mean"]) * int(p["count"]) for p in early_pts) / float(e_cnt)
        l_mean = sum(float(p["mean"]) * int(p["count"]) for p in late_pts) / float(l_cnt)
        mal_v = float(it.get("mal_score") or 0.0)
        rev_v = float(it.get("rev_adj") or 0.0)
        rev_raw_v = float(it["rev_adj_raw"]) if it.get("rev_adj_raw") is not None else rev_v
        w_v = float(it["rev_shrink_w"]) if it.get("rev_shrink_w") is not None else 1.0
        mem_v = int((it.get("sequel_info") or {}).get("members_root") or it.get("members") or 0)
        deltas.append(l_mean - e_mean)
        late_means.append(l_mean)
        early_means.append(e_mean)
        mal_list.append(mal_v)
        passion_list.append(float(it.get("passion_adj") or 0.0))
        peak_list.append(float(it.get("peak_adj") or 0.0))
        rev_list.append(rev_v)
        rev_raw_list.append(rev_raw_v)
        mal_plus_rev_list.append(mal_v + rev_v)
        members_list.append(mem_v)
        shrink_w_list.append(w_v)
        tot_n_list.append(total_n)

    if len(deltas) < 20:
        return {}

    zero_clamped = sum(1 for w in shrink_w_list if w < 0.01)
    idx_ge150 = [i for i, m in enumerate(members_list) if m >= 150_000]
    idx_ge100_n20 = [i for i, (m, nr) in enumerate(zip(members_list, tot_n_list, strict=True)) if m >= 100_000 and nr >= 20]
    active_ge150: Dict[str, Any] = {}
    if len(idx_ge150) >= 20:
        active_ge150 = {
            "sample_size": len(idx_ge150),
            "mal_score_vs_late": _spearman_corr([mal_list[i] for i in idx_ge150], [late_means[i] for i in idx_ge150]),
            "rev_adj_eb_vs_late": _spearman_corr([rev_list[i] for i in idx_ge150], [late_means[i] for i in idx_ge150]),
            "rev_adj_raw_vs_late": _spearman_corr([rev_raw_list[i] for i in idx_ge150], [late_means[i] for i in idx_ge150]),
        }
    active_ge100_n20: Dict[str, Any] = {}
    if len(idx_ge100_n20) >= 20:
        active_ge100_n20 = {
            "sample_size": len(idx_ge100_n20),
            "mal_score_vs_late": _spearman_corr([mal_list[i] for i in idx_ge100_n20], [late_means[i] for i in idx_ge100_n20]),
            "rev_adj_eb_vs_late": _spearman_corr([rev_list[i] for i in idx_ge100_n20], [late_means[i] for i in idx_ge100_n20]),
        }

    tl_n_map = {str(k): sum(int(p.get("count") or 0) for p in v) for k, v in tl_cache.items() if isinstance(v, list)}
    ew_base: List[float] = []
    ew_plus_raw: List[float] = []
    ew_east: List[float] = []
    for it in items:
        mid = str(it.get("mal_id") or it.get("id") or "")
        mem_v = int((it.get("sequel_info") or {}).get("members_root") or it.get("members") or 0)
        cult = it.get("cultural") or {}
        if mem_v < 100_000 and tl_n_map.get(mid, 0) >= 30 and cult.get("z_east") is not None and cult.get("mal") is not None and cult.get("anilist") is not None:
            w_val = 0.5 * float(cult["mal"]) + 0.5 * float(cult["anilist"])
            r_raw = float(it["rev_adj_raw"]) if it.get("rev_adj_raw") is not None else float(it.get("rev_adj") or 0.0)
            ew_base.append(w_val)
            ew_plus_raw.append(w_val + r_raw)
            ew_east.append(float(cult["z_east"]))
    classic_east_guard = (
        {
            "sample_size": len(ew_east),
            "rho_west": _spearman_corr(ew_base, ew_east),
            "rho_west_plus_raw": _spearman_corr(ew_plus_raw, ew_east),
            "delta_rho": round(_spearman_corr(ew_plus_raw, ew_east) - _spearman_corr(ew_base, ew_east), 4),
        }
        if len(ew_east) >= 20
        else {}
    )

    return {
        "sample_size": len(deltas),
        "mean_5yr_drift": round(sum(deltas) / float(len(deltas)), 4),
        "zero_clamped_eb_count": zero_clamped,
        "zero_clamped_eb_share": round(zero_clamped / float(len(deltas)), 4),
        "spearman_vs_5yr_drift": {
            "mal_score": _spearman_corr(mal_list, deltas),
            "passion_adj": _spearman_corr(passion_list, deltas),
            "peak_adj": _spearman_corr(peak_list, deltas),
            "rev_adj": _spearman_corr(rev_list, deltas),
            "rev_adj_raw": _spearman_corr(rev_raw_list, deltas),
            "mal_plus_rev_adj": _spearman_corr(mal_plus_rev_list, deltas),
        },
        "spearman_vs_late_mean": {
            "mal_score": _spearman_corr(mal_list, late_means),
            "passion_adj": _spearman_corr(passion_list, late_means),
            "peak_adj": _spearman_corr(peak_list, late_means),
            "rev_adj": _spearman_corr(rev_list, late_means),
            "rev_adj_raw": _spearman_corr(rev_raw_list, late_means),
            "mal_plus_rev_adj": _spearman_corr(mal_plus_rev_list, late_means),
        },
        "active_eb_slice_ge150k": active_ge150,
        "active_eb_slice_ge100k_n20": active_ge100_n20,
        "classic_lt100k_n30_east_guard": classic_east_guard,
        "interpretation": (
            "Independent non-eastern longitudinal check across titles with >=5 years of timestamped reviews. "
            "Standalone shrunk rev_adj dips across all titles because eb_log_members (k=3.0) clamps sparse <100K titles "
            "toward zero (creating ties); however, mal_score + rev_adj beats mal_score alone on both late_mean and 5yr_drift, "
            "and shrunk rev_adj beats mal_score directly on active >=150K titles. Removing EB shrinkage on classic <100K/30+ rev "
            "titles degrades independent Eastern holdout correlation, so eb_log_members (k=3.0) is intentionally retained."
        ),
    }
