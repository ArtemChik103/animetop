"""Age-curve evaluation of rev_adj vs held-out East consensus (z_east) to pinpoint noisy horizon."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats

from .common import REF_YEAR

AGE_BUCKETS: List[Tuple[str, int, int]] = [
    ("0–2y (2025–2027)", 0, 2),
    ("3–5y (2022–2024)", 3, 5),
    ("6–10y (2017–2021)", 6, 10),
    ("11–15y (2012–2016)", 11, 15),
    ("16–25y (2002–2011)", 16, 25),
    ("26+y (≤2001)", 26, 99),
]


def build_rev_adj_age_curve(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in catalog:
        cult = it.get("cultural") or {}
        ze = cult.get("z_east")
        yr = int(it.get("year") or 0)
        if ze is None or yr <= 0:
            continue
        ra = float(it.get("rev_adj") or 0.0)
        rows.append({
            "age": max(0, REF_YEAR - yr),
            "year": yr,
            "mal": float(it.get("mal_score") or 0.0),
            "z_east": float(ze),
            "rev_adj": ra,
            "active": abs(ra) >= 0.001,
        })

    rng = np.random.default_rng(42)
    buckets_out = []
    for label, lo_age, hi_age in AGE_BUCKETS:
        sub = [r for r in rows if lo_age <= r["age"] <= hi_age]
        if len(sub) < 25:
            continue
        mal = np.array([r["mal"] for r in sub])
        ra = np.array([r["rev_adj"] for r in sub])
        ze = np.array([r["z_east"] for r in sub])
        r_off = float(stats.spearmanr(mal, ze).statistic)
        r_on = float(stats.spearmanr(mal + ra, ze).statistic)
        r_half = float(stats.spearmanr(mal + 0.5 * ra, ze).statistic)
        diffs = []
        n = len(sub)
        for _ in range(1000):
            idx = rng.integers(0, n, size=n)
            diffs.append(float(stats.spearmanr((mal + ra)[idx], ze[idx]).statistic - stats.spearmanr(mal[idx], ze[idx]).statistic))
        ci_lo, ci_hi = np.percentile(diffs, [2.5, 97.5])
        act = [r["rev_adj"] for r in sub if r["active"]]
        buckets_out.append({
            "bucket": label,
            "age_min": lo_age,
            "age_max": hi_age,
            "n": n,
            "active_n": len(act),
            "mean_rev_adj_active": round(float(np.mean(act)), 4) if act else 0.0,
            "rho_mal_off": round(r_off, 4),
            "rho_mal_on": round(r_on, 4),
            "rho_mal_half": round(r_half, 4),
            "delta_rho_on_minus_off": round(r_on - r_off, 4),
            "ci95_delta_rho": [round(float(ci_lo), 4), round(float(ci_hi), 4)],
            "helps_sig": bool(ci_lo > 0),
            "hurts_sig": bool(ci_hi < 0),
        })

    crossover = next((b["bucket"] for b in buckets_out if b["delta_rho_on_minus_off"] > 0), None)
    return {
        "schema": "rev_adj_age_curve_v1",
        "generated_at": "2027-01-02",
        "ref_year": REF_YEAR,
        "bootstrap_iters": 1000,
        "crossover_bucket_positive": crossover,
        "buckets": buckets_out,
        "note": "Evaluates pure East-blind MAL + rev_adj vs held-out z_east across release-age buckets to locate where sort=newest stops hurting.",
    }
