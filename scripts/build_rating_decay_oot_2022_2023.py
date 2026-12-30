"""
Strict Out-of-Time (OOT) extension audit of the clean 2006-2019 Rating Decay Ridge model
evaluated on the newly matured 2020-2023 cohorts (as of end-2026: 2022 hits +4y, 2023 hits +3y).

Never alters or leaks into the primary 2006-2019 fit in rating_decay_report.json.
Reports raw & calendar-centered RMSE/MAE/Spearman rho, 95% bootstrap CIs, and explicitly
quantifies the sort=suggested vs sort=newest jump across the 2020-2023 window.

Writes public/data/rating_decay_oot_2022_2023.json.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import random
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
TIMELINE_PATH = ROOT / "data" / "rating_timeline_cache.json"
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
BASE_DECAY_PATH = ROOT / "public" / "data" / "rating_decay_report.json"
OUT_PATH = ROOT / "public" / "data" / "rating_decay_oot_2022_2023.json"

FEATURE_NAMES = [
    "intercept",
    "launch_minus_mean",
    "log_members",
    "east_minus_west_z",
    "is_movie",
    "is_sequel",
    "is_high_hype_genre",
    "early_count_log",
]


def _mean(xs: List[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _rmse(a: List[float], b: List[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) / max(1, len(a)))


def _mae(a: List[float], b: List[float]) -> float:
    return sum(abs(x - y) for x, y in zip(a, b, strict=True)) / max(1, len(a))


def _spearman(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        idx = sorted(range(n), key=lambda i: vals[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-12:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                out[idx[k]] = mr
            i = j + 1
        return out

    rx, ry = _ranks(x), _ranks(y)
    mx, my = _mean(rx), _mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 1e-12 else 0.0


def _boot_ci_mean(vals: List[float], n_boot: int = 2000, seed: int = 20261231) -> List[float]:
    if not vals:
        return [0.0, 0.0]
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(_mean([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    return [round(means[int(0.025 * n_boot)], 4), round(means[int(0.975 * n_boot)], 4)]


def _featurize(item: Dict[str, Any], launch_score: float, early_count: int, ref_mean: float) -> List[float]:
    cult = item.get("cultural") or {}
    ze, zw = cult.get("z_east"), cult.get("z_west")
    ew_gap = float(ze) - float(zw) if (ze is not None and zw is not None) else 0.0
    ew_gap = max(-2.5, min(2.5, ew_gap))
    genres_l = {str(g).lower() for g in (item.get("genres") or [])}
    is_hype = 1.0 if (genres_l & {"action", "fantasy", "adventure"}) else 0.0
    fmt = str(item.get("format_type") or "").upper()
    is_movie = 1.0 if fmt == "MOVIE" else 0.0
    seq = item.get("sequel_info") or {}
    is_seq = 1.0 if (isinstance(seq, dict) and seq.get("is_sequel")) else 0.0
    members = max(100.0, float(item.get("members") or 1000.0))
    return [
        1.0,
        launch_score - ref_mean,
        math.log10(members) - 5.0,
        ew_gap,
        is_movie,
        is_seq,
        is_hype,
        math.log10(max(1.0, float(early_count))) - 0.8,
    ]


def _eval_cohort(rows: List[Dict[str, Any]], label: str, train_mean: float, seed: int) -> Dict[str, Any]:
    if not rows:
        return {"cohort": label, "n": 0}
    y_raw = [r["drift_raw"] for r in rows]
    y_cent = [r["drift_centered"] for r in rows]
    preds = [r["pred"] for r in rows]
    preds_nomr = [r["pred_nomr"] for r in rows]
    zeros = [0.0] * len(rows)
    consts = [train_mean] * len(rows)
    em_vals = [r["early_mean"] for r in rows]
    em_mu = _mean(em_vals)
    em_std = math.sqrt(sum((v - em_mu) ** 2 for v in em_vals) / max(1, len(em_vals) - 1)) if len(em_vals) > 1 else 0.0
    return {
        "cohort": label,
        "n": len(rows),
        "mean_early": round(em_mu, 3),
        "early_mean_std": round(em_std, 3),
        "mean_late": round(_mean([r["late_mean"] for r in rows]), 3),
        "mean_drift_raw": round(_mean(y_raw), 4),
        "drift_raw_ci95": _boot_ci_mean(y_raw, seed=seed),
        "mean_drift_centered": round(_mean(y_cent), 4),
        "drift_centered_ci95": _boot_ci_mean(y_cent, seed=seed + 1),
        "pct_dropped_raw": round(sum(1 for v in y_raw if v < 0) / len(rows), 3),
        "pct_dropped_centered": round(sum(1 for v in y_cent if v < 0) / len(rows), 3),
        "ridge_rmse_raw": round(_rmse(y_raw, preds), 4),
        "zero_rmse_raw": round(_rmse(y_raw, zeros), 4),
        "const_rmse_raw": round(_rmse(y_raw, consts), 4),
        "ridge_mae_raw": round(_mae(y_raw, preds), 4),
        "spearman_rho_raw": round(_spearman(y_raw, preds), 4),
        "ridge_rmse_centered": round(_rmse(y_cent, preds), 4),
        "zero_rmse_centered": round(_rmse(y_cent, zeros), 4),
        "spearman_rho_centered": round(_spearman(y_cent, preds), 4),
        "no_mean_rev_rho_centered": round(_spearman(y_cent, preds_nomr), 4),
        "no_mean_rev_rmse_centered": round(_rmse(y_cent, preds_nomr), 4),
    }


def main() -> None:
    tl: Dict[str, List[Dict[str, Any]]] = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    base_decay: Dict[str, Any] = json.loads(BASE_DECAY_PATH.read_text(encoding="utf-8"))

    ref_mean = float(base_decay["ref_launch_mean"])
    train_mean = float(base_decay["train_mean_drift"])
    coefs = [float(base_decay["coefficients"][k]) for k in FEATURE_NAMES]
    # Also compute pure metadata/no-mean-reversion Ridge ablation on clean t0<=2015 cohort
    def _solve_ridge(X_m: List[List[float]], y_v: List[float], lam: float) -> List[float]:
        p = len(X_m[0])
        xtx = [[0.0] * p for _ in range(p)]
        xty = [0.0] * p
        for row, yi in zip(X_m, y_v, strict=True):
            for i in range(p):
                xty[i] += row[i] * yi
                for j in range(p):
                    xtx[i][j] += row[i] * row[j]
        for i in range(1, p):
            xtx[i][i] += lam
        mat = [r[:] + [xty[i]] for i, r in enumerate(xtx)]
        for col in range(p):
            piv = max(range(col, p), key=lambda r: abs(mat[r][col]))
            mat[col], mat[piv] = mat[piv], mat[col]
            div = mat[col][col]
            if abs(div) < 1e-12:
                continue
            for j in range(col, p + 1):
                mat[col][j] /= div
            for r in range(p):
                if r != col:
                    fac = mat[r][col]
                    for j in range(col, p + 1):
                        mat[r][j] -= fac * mat[col][j]
        return [mat[i][p] for i in range(p)]

    # Global calendar-year review mean (2006-2026) for secular/sort-shift centering
    yr_sum: Dict[int, float] = {}
    yr_cnt: Dict[int, int] = {}
    for pts in tl.values():
        for p in pts or []:
            y = int(p.get("year") or 0)
            c = int(p.get("count") or 0)
            m = float(p.get("mean") or 0.0)
            if 2006 <= y <= 2026 and c > 0 and 1.0 <= m <= 10.0:
                yr_sum[y] = yr_sum.get(y, 0.0) + m * c
                yr_cnt[y] = yr_cnt.get(y, 0) + c
    global_yr_mean = {y: yr_sum[y] / yr_cnt[y] for y in yr_sum if yr_cnt[y] > 0}
    fallback = _mean(list(global_yr_mean.values())) or 7.5

    rows_by_t0: Dict[int, List[Dict[str, Any]]] = {}
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        pts = sorted(
            (p for p in (tl.get(mid) or []) if int(p.get("count") or 0) >= 1 and 1.0 <= float(p.get("mean") or 0) <= 10.0),
            key=lambda p: int(p["year"]),
        )
        if len(pts) < 2:
            continue
        rel_yr = int(it.get("year") or pts[0]["year"])
        early = [p for p in pts if int(p["year"]) <= rel_yr + 1] or [pts[0]]
        t0 = int(early[-1]["year"])
        early_n = sum(int(p["count"]) for p in early)
        late = [p for p in pts if t0 + 2 <= int(p["year"]) <= t0 + 4]
        late_n = sum(int(p["count"]) for p in late)
        if early_n < 3 or late_n < 3:
            continue
        em = sum(float(p["mean"]) * int(p["count"]) for p in early) / early_n
        lm = sum(float(p["mean"]) * int(p["count"]) for p in late) / late_n
        er = sum(global_yr_mean.get(int(p["year"]), fallback) * int(p["count"]) for p in early) / early_n
        lr = sum(global_yr_mean.get(int(p["year"]), fallback) * int(p["count"]) for p in late) / late_n
        x = _featurize(it, em, early_n, ref_mean)
        pred = sum(w * xv for w, xv in zip(coefs, x, strict=True))
        rows_by_t0.setdefault(t0, []).append({
            "mal_id": mid,
            "en": str(it.get("en") or ""),
            "t0_year": t0,
            "early_n": early_n,
            "late_n": late_n,
            "early_mean": em,
            "late_mean": lm,
            "drift_raw": max(-3.0, min(3.0, lm - em)),
            "drift_centered": max(-3.0, min(3.0, (lm - lr) - (em - er))),
            "pred": pred,
            "x_nomr": [v for j, v in enumerate(x) if j != 1],
            "pred_nomr": 0.0,
        })

    # Build train subset (<=2015) for no-mean-reversion Ridge weights
    tr_X_nomr: List[List[float]] = []
    tr_y_cent: List[float] = []
    for y_t0, rlist in rows_by_t0.items():
        if y_t0 <= 2015:
            for r in rlist:
                tr_X_nomr.append(r["x_nomr"])
                tr_y_cent.append(r["drift_centered"])
    w_nomr = _solve_ridge(tr_X_nomr, tr_y_cent, lam=float(base_decay["ridge_lambda"]))
    for rlist in rows_by_t0.values():
        for r in rlist:
            r["pred_nomr"] = sum(w * xv for w, xv in zip(w_nomr, r["x_nomr"], strict=True))

    clean_oot = [r for y in range(2016, 2020) for r in rows_by_t0.get(y, [])]
    y2020_2021 = [r for y in (2020, 2021) for r in rows_by_t0.get(y, [])]
    y2022_2023 = [r for y in (2022, 2023) for r in rows_by_t0.get(y, [])]
    y2020_2023 = y2020_2021 + y2022_2023

    per_year = [
        _eval_cohort(rows_by_t0.get(y, []), str(y), train_mean, 202600 + y)
        for y in range(2016, 2025)
        if rows_by_t0.get(y)
    ]

    summary = {
        "schema": "rating_decay_oot_2022_2023_v1",
        "generated_at": datetime.date.today().isoformat(),
        "frozen_model_source": "rating_decay_report.json (clean 2006-2019 Ridge, t0<=2015)",
        "ridge_lambda": base_decay["ridge_lambda"],
        "global_year_means_2018_2026": {str(y): round(global_yr_mean[y], 3) for y in range(2018, 2027) if y in global_yr_mean},
        "cohorts": {
            "clean_2016_2019": _eval_cohort(clean_oot, "2016-2019 (clean OOT)", train_mean, 101),
            "post_2020_2021": _eval_cohort(y2020_2021, "2020-2021 (+2..4y, mixed sort)", train_mean, 202),
            "new_2022_2023": _eval_cohort(y2022_2023, "2022-2023 (+2..4y, matured 2026)", train_mean, 303),
            "all_2020_2023": _eval_cohort(y2020_2023, "2020-2023 (all post-2020)", train_mean, 404),
        },
        "by_t0_year": per_year,
        "confounding_note": (
            "Raw 2020-2023 drifts shift upward because MAL global review means jump in 2025-2026 "
            "(sort=newest replaces contrarian sort=suggested). Secular year-centering removes the "
            "global mean shift and tests whether frozen 2006-2019 rank-order weights still hold."
        ),
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)

    c16 = summary["cohorts"]["clean_2016_2019"]
    c22 = summary["cohorts"]["new_2022_2023"]
    c20 = summary["cohorts"]["all_2020_2023"]
    print(
        f"[OK] Decay OOT 2022-2023: "
        f"clean16-19(n={c16['n']}, em_std={c16['early_mean_std']}, cent_rho={c16['spearman_rho_centered']}, nomr_rho={c16['no_mean_rev_rho_centered']}) | "
        f"2022-23(n={c22['n']}, em_std={c22['early_mean_std']}, cent_rho={c22['spearman_rho_centered']}, nomr_rho={c22['no_mean_rev_rho_centered']}) | "
        f"2020-23(n={c20['n']}, cent_rho={c20['spearman_rho_centered']}, nomr_rho={c20['no_mean_rev_rho_centered']})"
    )


if __name__ == "__main__":
    main()
