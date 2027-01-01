"""East-blind holdout evaluation of rev_adj variants across eras."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
from scipy import stats

from .common import era_bucket


def build_rev_adj_oot_validation(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in catalog:
        cult = it.get("cultural") or {}
        ze = cult.get("z_east")
        zw = cult.get("z_west")
        yr = int(it.get("year") or 0)
        if ze is None or zw is None or yr <= 0:
            continue
        ra = float(it.get("rev_adj") or 0.0)
        cqi_on = float(it.get("cqi_rank") or 0.0)
        cqi_off = float(cqi_on - ra)
        rows.append({
            "mal_id": str(it.get("mal_id") or it.get("id")),
            "year": yr,
            "era": era_bucket(yr),
            "z_east": float(ze),
            "z_west": float(zw),
            "mal": float(it.get("mal_score") or 0.0),
            "rev_adj": ra,
            "rev_adj_raw": float(it.get("rev_adj_raw") or ra),
            "active": abs(ra) >= 0.001,
            "cqi_on": cqi_on,
            "cqi_off": cqi_off,
        })

    era_means: Dict[str, float] = {}
    for er in ("pre2000", "2000s", "2010s", "2020s"):
        vals = [r["rev_adj"] for r in rows if r["era"] == er and r["active"]]
        era_means[er] = float(np.mean(vals)) if vals else 0.0
    for r in rows:
        r["rev_adj_era_centered"] = (r["rev_adj"] - era_means[r["era"]]) if r["active"] else 0.0

    def _eval_slice(sub: List[Dict[str, Any]], label: str) -> Dict[str, Any]:
        ze = np.array([r["z_east"] for r in sub])
        mal = np.array([r["mal"] for r in sub])
        ra = np.array([r["rev_adj"] for r in sub])
        ra_c = np.array([r["rev_adj_era_centered"] for r in sub])
        r_mal = float(stats.spearmanr(mal, ze).statistic)
        r_on = float(stats.spearmanr(mal + ra, ze).statistic)
        r_half = float(stats.spearmanr(mal + 0.5 * ra, ze).statistic)
        r_ctr = float(stats.spearmanr(mal + ra_c, ze).statistic)
        r_ra_only = float(stats.spearmanr(ra, ze - np.array([r["z_west"] for r in sub])).statistic) if np.std(ra) > 1e-9 else 0.0

        rng = np.random.default_rng(42)
        n = len(sub)
        diffs_on = []
        diffs_ctr = []
        for _ in range(1000):
            idx = rng.integers(0, n, size=n)
            ze_b = ze[idx]
            rm = stats.spearmanr(mal[idx], ze_b).statistic
            ro = stats.spearmanr((mal + ra)[idx], ze_b).statistic
            rc = stats.spearmanr((mal + ra_c)[idx], ze_b).statistic
            diffs_on.append(float(ro - rm))
            diffs_ctr.append(float(rc - rm))
        lo_on, hi_on = np.percentile(diffs_on, [2.5, 97.5])
        lo_c, hi_c = np.percentile(diffs_ctr, [2.5, 97.5])

        act = [r for r in sub if r["active"]]
        act_info = None
        if len(act) >= 20:
            a_ze = np.array([r["z_east"] for r in act])
            a_mal = np.array([r["mal"] for r in act])
            a_ra = np.array([r["rev_adj"] for r in act])
            a_rac = np.array([r["rev_adj_era_centered"] for r in act])
            act_info = {
                "n": len(act),
                "mean_rev_adj": round(float(a_ra.mean()), 4),
                "rho_mal": round(float(stats.spearmanr(a_mal, a_ze).statistic), 4),
                "rho_mal_plus_on": round(float(stats.spearmanr(a_mal + a_ra, a_ze).statistic), 4),
                "rho_mal_plus_centered": round(float(stats.spearmanr(a_mal + a_rac, a_ze).statistic), 4),
            }

        return {
            "era": label,
            "n": n,
            "active_n": len(act),
            "active_pct": round(100.0 * len(act) / max(1, n), 1),
            "rho_mal_vs_east": round(r_mal, 4),
            "rho_mal_plus_rev_on": round(r_on, 4),
            "rho_mal_plus_rev_half": round(r_half, 4),
            "rho_mal_plus_rev_centered": round(r_ctr, 4),
            "delta_rho_on_vs_off": round(r_on - r_mal, 4),
            "delta_rho_on_ci95": [round(float(lo_on), 4), round(float(hi_on), 4)],
            "delta_rho_centered_vs_off": round(r_ctr - r_mal, 4),
            "delta_rho_centered_ci95": [round(float(lo_c), 4), round(float(hi_c), 4)],
            "rho_rev_adj_vs_ew_gap": round(r_ra_only, 4),
            "active_only": act_info,
        }

    by_era = [
        _eval_slice([r for r in rows if r["era"] == er], er)
        for er in ("pre2000", "2000s", "2010s", "2020s")
    ]
    overall = _eval_slice(rows, "all")
    return {
        "schema": "rev_adj_oot_validation_v1",
        "generated_at": "2027-01-02",
        "benchmark": "East-blind holdout: Spearman(MAL + rev_adj_variant, z_east) vs Spearman(MAL, z_east)",
        "bootstrap_iters": 1000,
        "era_active_mean_rev_adj": {k: round(v, 4) for k, v in era_means.items()},
        "overall": overall,
        "by_era": by_era,
    }
