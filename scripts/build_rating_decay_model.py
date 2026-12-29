"""
Out-of-Time (OOT) Recency Hype Decay / 2-Year Rating Aging Model (`public/data/rating_decay_report.json`).

Uses real timestamped multi-year review trajectories in `data/rating_timeline_cache.json`
joined with `public/data/catalog_index.json` metadata.
For each title with an observed launch year mean (t0, year <= release_year + 1, count >= 3)
and a stabilized 2+-year-later mean (t_late, year >= t0_year + 2, count >= 3):
  - Target: `drift_2y = mean(t_late) - mean(t0)`
  - Strictly temporal train/test split:
      * Train: `t0_year <= 2019`
      * OOT Holdout: `t0_year >= 2020` (never seen during fitting)
  - Model: Ridge linear regression (closed-form, zero external ML dependency) on:
      * launch score deviation from catalog median (mean reversion)
      * log10(members) (mainstream hype)
      * east - west z-gap (when observed, else 0)
      * movie flag, sequel flag, action/shounen hype flag
  - Evaluates head-to-head against zero-drift baseline (RMSE, MAE, Spearman rho).
  - Produces per-title expected 2-year drift forecasts for recent 2024-2026 titles.
"""

from __future__ import annotations

import datetime
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
TIMELINE_PATH = BASE_DIR / "data" / "rating_timeline_cache.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
OUT_PATH = BASE_DIR / "public" / "data" / "rating_decay_report.json"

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


def _solve_linear_system(a: List[List[float]], b: List[float]) -> List[float]:
    n = len(b)
    mat = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(mat[r][col]))
        mat[col], mat[piv] = mat[piv], mat[col]
        if abs(mat[col][col]) < 1e-12:
            continue
        div = mat[col][col]
        for j in range(col, n + 1):
            mat[col][j] /= div
        for r in range(n):
            if r != col:
                fac = mat[r][col]
                for j in range(col, n + 1):
                    mat[r][j] -= fac * mat[col][j]
    return [mat[i][n] for i in range(n)]


def _fit_ridge(X: List[List[float]], y: List[float], lam: float = 15.0) -> List[float]:
    p = len(X[0])
    xtx = [[0.0] * p for _ in range(p)]
    xty = [0.0] * p
    for row, yi in zip(X, y, strict=True):
        for i in range(p):
            xty[i] += row[i] * yi
            for j in range(p):
                xtx[i][j] += row[i] * row[j]
    for i in range(1, p):  # do not regularize intercept
        xtx[i][i] += lam
    return _solve_linear_system(xtx, xty)


def _dot(w: List[float], x: List[float]) -> float:
    return sum(a * b for a, b in zip(w, x, strict=True))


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


def main() -> None:
    timeline: Dict[str, List[Dict[str, Any]]] = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    samples: List[Dict[str, Any]] = []
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        pts = timeline.get(mid) or []
        if not pts:
            continue
        pts_sorted = sorted((p for p in pts if int(p.get("count") or 0) >= 1 and 1.0 <= float(p.get("mean") or 0) <= 10.0), key=lambda p: int(p["year"]))
        if len(pts_sorted) < 2:
            continue
        rel_yr = int(it.get("year") or pts_sorted[0]["year"])
        # Early window: release_year..release_year+1 (or earliest observed bucket if classic)
        early = [p for p in pts_sorted if int(p["year"]) <= rel_yr + 1]
        if not early:
            early = [pts_sorted[0]]
        t0_yr = int(early[-1]["year"])
        early_n = sum(int(p["count"]) for p in early)
        early_mean = sum(float(p["mean"]) * int(p["count"]) for p in early) / max(1, early_n)

        late = [p for p in pts_sorted if int(p["year"]) >= t0_yr + 2]
        late_n = sum(int(p["count"]) for p in late)
        if early_n < 3 or late_n < 3:
            continue
        late_mean = sum(float(p["mean"]) * int(p["count"]) for p in late) / max(1, late_n)
        drift = max(-3.0, min(3.0, late_mean - early_mean))
        samples.append({
            "item": it,
            "mal_id": mid,
            "en": str(it.get("en") or ""),
            "year": rel_yr,
            "t0_year": t0_yr,
            "early_n": early_n,
            "late_n": late_n,
            "early_mean": early_mean,
            "late_mean": late_mean,
            "drift": drift,
        })

    ref_mean = _mean([s["early_mean"] for s in samples]) or 7.6
    train = [s for s in samples if s["t0_year"] <= 2019]
    test = [s for s in samples if s["t0_year"] >= 2020]
    if len(test) < 25:
        # Fallback to chronological 75/25 split if post-2020 late bucket is small
        ordered = sorted(samples, key=lambda s: (s["t0_year"], int(s["mal_id"]) if s["mal_id"].isdigit() else 0))
        cut = int(0.75 * len(ordered))
        train, test = ordered[:cut], ordered[cut:]

    X_tr = [_featurize(s["item"], s["early_mean"], s["early_n"], ref_mean) for s in train]
    y_tr = [s["drift"] for s in train]
    X_te = [_featurize(s["item"], s["early_mean"], s["early_n"], ref_mean) for s in test]
    y_te = [s["drift"] for s in test]

    # Pick Ridge lambda via quick check across {5, 15, 40, 100} on train leave-last-out slice (no test leakage!)
    best_lam = 15.0
    if len(train) >= 60:
        inner_cut = int(0.8 * len(train))
        tr_ord = sorted(zip(train, X_tr, y_tr, strict=True), key=lambda z: z[0]["t0_year"])
        xi_tr, yi_tr = [z[1] for z in tr_ord[:inner_cut]], [z[2] for z in tr_ord[:inner_cut]]
        xi_va, yi_va = [z[1] for z in tr_ord[inner_cut:]], [z[2] for z in tr_ord[inner_cut:]]
        best_rmse = 999.0
        for lam in (5.0, 15.0, 40.0, 100.0):
            ww = _fit_ridge(xi_tr, yi_tr, lam=lam)
            preds_va = [_dot(ww, x) for x in xi_va]
            r = _rmse(yi_va, preds_va)
            if r < best_rmse:
                best_rmse = r
                best_lam = lam

    w = _fit_ridge(X_tr, y_tr, lam=best_lam)
    pred_te = [_dot(w, x) for x in X_te]
    zero_te = [0.0] * len(y_te)
    mean_tr = _mean(y_tr)
    const_te = [mean_tr] * len(y_te)

    # Pure metadata/hype check (drops launch_minus_mean to separate mean reversion from hype signal)
    drop_idx = 1  # launch_minus_mean
    X_tr_nomr = [[v for j, v in enumerate(row) if j != drop_idx] for row in X_tr]
    X_te_nomr = [[v for j, v in enumerate(row) if j != drop_idx] for row in X_te]
    w_nomr = _fit_ridge(X_tr_nomr, y_tr, lam=best_lam)
    pred_te_nomr = [_dot(w_nomr, x) for x in X_te_nomr]

    # Era drift diagnostics across train+test
    dec_buckets: Dict[str, List[float]] = {}
    for s in samples:
        dk = f"{(s['year'] // 10) * 10}s" if s["year"] >= 1960 else "pre-1960"
        dec_buckets.setdefault(dk, []).append(s["drift"])
    decade_drift = [
        {"decade": dk, "n": len(vs), "mean_drift": round(_mean(vs), 3), "pct_dropped": round(sum(1 for v in vs if v < 0) / len(vs), 3)}
        for dk, vs in sorted(dec_buckets.items())
    ]

    # Forecasts for recent 2024-2026 titles using observed current score as t0 proxy
    forecasts: List[Dict[str, Any]] = []
    for it in catalog:
        yr = int(it.get("year") or 0)
        if yr < 2024:
            continue
        mid = str(it.get("mal_id") or it.get("id") or "")
        pts = timeline.get(mid) or []
        cnt = sum(int(p.get("count") or 0) for p in pts) or 5
        sc = float(it.get("mal_score") or it.get("cqi_rank") or 0.0)
        if sc <= 0:
            continue
        x = _featurize(it, sc, cnt, ref_mean)
        pred_d = max(-1.2, min(1.2, _dot(w, x)))
        band = "decay_risk" if pred_d <= -0.25 else ("sleeper_rise" if pred_d >= 0.20 else "stable")
        forecasts.append({
            "mal_id": mid,
            "en": str(it.get("en") or ""),
            "ru": str(it.get("ru") or ""),
            "year": yr,
            "current_mal": round(sc, 2),
            "cqi_rank": round(float(it.get("cqi_rank") or it.get("cqi") or 0.0), 3),
            "predicted_2y_drift": round(pred_d, 3),
            "band": band,
        })
    forecasts.sort(key=lambda r: r["predicted_2y_drift"])

    out = {
        "generated_at": datetime.date.today().isoformat(),
        "total_eligible_titles": len(samples),
        "train_size": len(train),
        "oot_test_size": len(test),
        "split_rule": "train t0_year<=2019, OOT test t0_year>=2020" if any(s["t0_year"] >= 2020 for s in test) and any(s["t0_year"] <= 2019 for s in train) else "chronological 75/25",
        "ridge_lambda": best_lam,
        "ref_launch_mean": round(ref_mean, 3),
        "train_mean_drift": round(mean_tr, 3),
        "oot_metrics": {
            "ridge_rmse": round(_rmse(y_te, pred_te), 4),
            "ridge_mae": round(_mae(y_te, pred_te), 4),
            "ridge_spearman_rho": round(_spearman(y_te, pred_te), 4),
            "zero_baseline_rmse": round(_rmse(y_te, zero_te), 4),
            "const_mean_rmse": round(_rmse(y_te, const_te), 4),
            "rmse_gain_vs_zero": round(_rmse(y_te, zero_te) - _rmse(y_te, pred_te), 4),
            "no_mean_rev_rmse": round(_rmse(y_te, pred_te_nomr), 4),
            "no_mean_rev_rho": round(_spearman(y_te, pred_te_nomr), 4),
        },
        "coefficients": {name: round(val, 4) for name, val in zip(FEATURE_NAMES, w, strict=True)},
        "decade_drift": decade_drift,
        "recent_forecasts_count": len(forecasts),
        "top_decay_risk": forecasts[:12],
        "top_sleeper_rise": sorted(forecasts, key=lambda r: -r["predicted_2y_drift"])[:12],
        "by_mal_id": {r["mal_id"]: {"drift": r["predicted_2y_drift"], "band": r["band"]} for r in forecasts},
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    m = out["oot_metrics"]
    print(
        f"[OK] Rating Decay Model: N={len(samples)} (train={len(train)}, OOT={len(test)}, lam={best_lam}) | "
        f"RMSE={m['ridge_rmse']} vs zero={m['zero_baseline_rmse']} (gain={m['rmse_gain_vs_zero']:+.4f}), "
        f"rho={m['ridge_spearman_rho']} | recent={len(forecasts)}"
    )


if __name__ == "__main__":
    main()
