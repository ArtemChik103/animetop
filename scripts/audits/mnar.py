"""IPW propensity weighting and MNAR delta-adjustment sensitivity bounds."""

from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np
from scipy import stats

from .common import logistic_fit, zscore


def build_mnar_sensitivity_bounds(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(catalog)
    cqi = np.array([float(it.get("cqi_rank") or 0.0) for it in catalog])
    mal = np.array([float(it.get("mal_score") or 0.0) for it in catalog])
    delta = cqi - mal
    obs_cnt = np.array([len((it.get("cultural") or {}).get("observed_platforms") or []) for it in catalog])
    yr = np.array([float(it.get("year") or 2005.0) for it in catalog])
    log_m = np.array([math.log10(max(100.0, float(it.get("members") or 1000.0))) for it in catalog])
    is_mv = np.array([1.0 if "movie" in str(it.get("format_type") or "").lower() else 0.0 for it in catalog])
    is_ova = np.array([1.0 if "ova" in str(it.get("format_type") or "").lower() else 0.0 for it in catalog])
    is_cn = np.array([1.0 if (it.get("is_donghua") or it.get("country") == "CN") else 0.0 for it in catalog])
    sd_cqi = float(np.std(cqi))

    X_prop = np.column_stack([
        np.ones(n),
        zscore(yr),
        zscore(log_m),
        zscore(mal),
        is_mv,
        is_ova,
        is_cn,
    ])

    def _ipw_analysis(plat: str) -> Dict[str, Any]:
        observed = np.array([0.0 if plat in ((it.get("cultural") or {}).get("missing_platforms") or []) else 1.0 for it in catalog])
        miss_mask = observed == 0.0
        w_log = logistic_fit(X_prop, observed, l2=0.1)
        ps = 1.0 / (1.0 + np.exp(-np.clip(X_prop @ w_log, -20.0, 20.0)))
        ps_clip = np.clip(ps, 0.10, 0.99)
        p_obs = float(observed.mean())
        ipw_w = np.where(observed == 1.0, p_obs / ps_clip, 0.0)
        obs_idx = observed == 1.0
        unw_cqi = float(cqi[obs_idx].mean())
        ipw_cqi = float(np.sum(ipw_w * cqi) / np.sum(ipw_w))
        unw_delta = float(delta[obs_idx].mean())
        ipw_delta = float(np.sum(ipw_w * delta) / np.sum(ipw_w))
        ess = float((np.sum(ipw_w) ** 2) / np.sum(ipw_w ** 2))
        return {
            "platform": plat,
            "observed_n": int(obs_idx.sum()),
            "missing_n": int(miss_mask.sum()),
            "effective_sample_size": round(ess, 1),
            "naive_obs_mean_cqi": round(unw_cqi, 4),
            "ipw_mean_cqi": round(ipw_cqi, 4),
            "ipw_shift_cqi": round(ipw_cqi - unw_cqi, 4),
            "naive_obs_mean_delta": round(unw_delta, 4),
            "ipw_mean_delta": round(ipw_delta, 4),
            "ipw_shift_delta": round(ipw_delta - unw_delta, 4),
            "mean_propensity_missing": round(float(ps[miss_mask].mean()), 4) if miss_mask.any() else None,
            "mean_propensity_observed": round(float(ps[obs_idx].mean()), 4),
        }

    east_miss_share = np.array([
        sum(1 for p in ("bangumi", "anidb", "filmarks") if p in ((it.get("cultural") or {}).get("missing_platforms") or [])) / 3.0
        for it in catalog
    ])
    top100_base = set(np.argsort(-cqi)[:100].tolist())
    obs5_mask = obs_cnt == 5
    obs2_mask = obs_cnt == 2

    miss_w = np.array([
        (0.45 if "bangumi" in ((it.get("cultural") or {}).get("missing_platforms") or []) else 0.0)
        + (0.30 if "anidb" in ((it.get("cultural") or {}).get("missing_platforms") or []) else 0.0)
        + (0.25 if "filmarks" in ((it.get("cultural") or {}).get("missing_platforms") or []) else 0.0)
        for it in catalog
    ])
    bounds = []
    for k_sd in (-0.50, -0.25, 0.0, 0.25, 0.50):
        cqi_adj = np.clip(cqi + 0.65 * miss_w * (k_sd * sd_cqi), 1.0, 10.0)
        rho = float(stats.spearmanr(cqi, cqi_adj).statistic)
        top100_new = set(np.argsort(-cqi_adj)[:100].tolist())
        churn = len(top100_base - top100_new)
        obs2_gap = float(cqi_adj[obs2_mask].mean() - cqi_adj[obs5_mask].mean())
        bounds.append({
            "mnar_shift_sd": k_sd,
            "mean_cqi_all": round(float(cqi_adj.mean()), 4),
            "mean_delta_all": round(float((cqi_adj - mal).mean()), 4),
            "obs2_minus_obs5_cqi": round(obs2_gap, 4),
            "spearman_rho_vs_base": round(rho, 4),
            "top100_churn": churn,
            "top100_overlap_pct": round(100.0 - churn, 1),
        })

    top100_missing = {
        p: sum(1 for i in top100_base if p in ((catalog[i].get("cultural") or {}).get("missing_platforms") or []))
        for p in ("bangumi", "filmarks", "anidb")
    }

    return {
        "schema": "mnar_sensitivity_bounds_v1",
        "generated_at": "2027-01-02",
        "total_titles": n,
        "cqi_sd": round(sd_cqi, 4),
        "east_cluster_weight_ref": 0.65,
        "propensity_covariates": ["year_z", "log10_members_z", "mal_score_z", "is_movie", "is_ova", "is_donghua"],
        "ipw_by_platform": [_ipw_analysis(p) for p in ("bangumi", "filmarks", "anidb")],
        "top100_missing_counts": top100_missing,
        "mean_east_missing_share": round(float(east_miss_share.mean()), 4),
        "mnar_bounds": bounds,
    }
