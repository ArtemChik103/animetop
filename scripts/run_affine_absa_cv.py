"""
Honest 5-fold out-of-fold validation comparing Qwen-only vs raw mean vs mean-shift
vs OOF affine-calibrated Qwen+Gemini ABSA ensemble against rev_adj and East z-mean.
Writes public/data/absa_affine_calibration_report.json.
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import rankdata as _scipy_rankdata

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
QWEN_PATH = os.path.join(BASE_DIR, "data", "absa_llm_cache.json")
GEM_PATH = os.path.join(BASE_DIR, "data", "absa_gemini_audit_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "absa_affine_calibration_report.json")
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _spearman(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 5:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        idx = sorted(range(n), key=lambda i: vals[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                out[idx[k]] = mr
            i = j + 1
        return out

    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den > 1e-12 else 0.0


def _fit_affine(src: List[float], dst: List[float]) -> Tuple[float, float]:
    n = len(src)
    if n < 5:
        return 1.0, 0.0
    ms = sum(src) / n
    md = sum(dst) / n
    var = sum((s - ms) ** 2 for s in src)
    if var < 1e-9:
        return 1.0, md - ms
    cov = sum((s - ms) * (d - md) for s, d in zip(src, dst, strict=True))
    slope = max(0.3, min(1.5, cov / var))
    intercept = md - slope * ms
    return slope, intercept


def _pair_bootstrap_diff(base_x: List[float], cand_x: List[float], y: List[float], n_boot: int = 1000, seed: int = 42) -> Dict[str, Any]:
    rng = random.Random(seed)
    n = len(y)
    bx = np.asarray(base_x, dtype=float)
    cx = np.asarray(cand_x, dtype=float)
    ya = np.asarray(y, dtype=float)
    idx_all = np.fromiter((rng.randrange(n) for _ in range(n_boot * n)), dtype=np.intp, count=n_boot * n).reshape(n_boot, n)
    diffs_arr = np.empty(n_boot, dtype=float)
    chunk = 250
    for start in range(0, n_boot, chunk):
        end = min(n_boot, start + chunk)
        idx = idx_all[start:end]
        ry = _scipy_rankdata(ya[idx], axis=1)
        ry -= ry.mean(axis=1, keepdims=True)
        ny = np.sum(ry * ry, axis=1)
        rb = _scipy_rankdata(bx[idx], axis=1)
        rb -= rb.mean(axis=1, keepdims=True)
        rc = _scipy_rankdata(cx[idx], axis=1)
        rc -= rc.mean(axis=1, keepdims=True)
        db = np.sqrt(np.sum(rb * rb, axis=1) * ny)
        dc = np.sqrt(np.sum(rc * rc, axis=1) * ny)
        rho_c = np.where((ny > 1e-12) & (dc > 1e-12), np.sum(rc * ry, axis=1) / np.where(dc > 1e-12, dc, 1.0), 0.0)
        rho_b = np.where((ny > 1e-12) & (db > 1e-12), np.sum(rb * ry, axis=1) / np.where(db > 1e-12, db, 1.0), 0.0)
        diffs_arr[start:end] = np.where(ny > 1e-12, rho_c - rho_b, 0.0)
    diffs_arr.sort()
    p_gt = float(np.mean(diffs_arr > 0.0))
    lo = float(diffs_arr[int(0.025 * n_boot)])
    hi = float(diffs_arr[int(0.975 * n_boot)])
    return {
        "delta_rho": round(_spearman(cand_x, y) - _spearman(base_x, y), 4),
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
        "p_gt_zero": round(p_gt, 4),
        "sig95": lo > 0,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.load(open(CATALOG_PATH, encoding="utf-8"))
    q_cache = json.load(open(QWEN_PATH, encoding="utf-8"))
    g_cache = json.load(open(GEM_PATH, encoding="utf-8"))

    rows: List[Dict[str, Any]] = []
    for it in cat:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if mid not in q_cache or mid not in g_cache:
            continue
        q_ent = q_cache[mid]
        g_ent = g_cache[mid]
        if not isinstance(q_ent, dict) or not isinstance(g_ent, dict):
            continue
        q_asp = q_ent.get("aspects") or {}
        if not any(q_asp.get(k) is not None and g_ent.get(k) is not None for k in AXES):
            continue
        rev_adj = it.get("rev_adj")
        if rev_adj is None:
            continue
        rows.append({
            "mid": mid,
            "q": q_asp,
            "g": g_ent,
            "rev_adj": float(rev_adj),
            "mal_score": float(it.get("mal_score") or 0.0),
            "z_east": (it.get("cultural") or {}).get("z_east"),
        })

    rng = random.Random(42)
    rng.shuffle(rows)
    k_folds = 5
    fold_ids = [i % k_folds for i in range(len(rows))]

    oof_qwen: List[float] = []
    oof_raw: List[float] = []
    oof_shift: List[float] = []
    oof_affine: List[float] = []
    y_rev: List[float] = []
    y_mal: List[float] = []
    axis_params: Dict[str, List[Tuple[float, float]]] = {k: [] for k in AXES}

    for f in range(k_folds):
        tr = [r for r, fi in zip(rows, fold_ids, strict=True) if fi != f]
        te = [r for r, fi in zip(rows, fold_ids, strict=True) if fi == f]

        shifts: Dict[str, float] = {}
        affines: Dict[str, Tuple[float, float]] = {}
        for ax in AXES:
            xs = [float(r["g"][ax]) for r in tr if r["q"].get(ax) is not None and r["g"].get(ax) is not None]
            ys = [float(r["q"][ax]) for r in tr if r["q"].get(ax) is not None and r["g"].get(ax) is not None]
            if len(xs) >= 5:
                shifts[ax] = (sum(ys) - sum(xs)) / len(xs)
                affines[ax] = _fit_affine(xs, ys)
                axis_params[ax].append(affines[ax])
            else:
                shifts[ax] = 0.0
                affines[ax] = (1.0, 0.0)

        for r in te:
            qs, raws, shs, afs = [], [], [], []
            for ax in AXES:
                qv, gv = r["q"].get(ax), r["g"].get(ax)
                if qv is not None and gv is not None:
                    qf, gf = float(qv), float(gv)
                    sl, ic = affines[ax]
                    qs.append(qf)
                    raws.append(0.5 * (qf + gf))
                    shs.append(0.5 * (qf + gf + shifts[ax]))
                    afs.append(0.5 * (qf + (sl * gf + ic)))
            if not qs:
                continue
            oof_qwen.append(sum(qs) / len(qs))
            oof_raw.append(sum(raws) / len(raws))
            oof_shift.append(sum(shs) / len(shs))
            oof_affine.append(sum(afs) / len(afs))
            y_rev.append(r["rev_adj"])
            y_mal.append(r["mal_score"])

    report = {
        "n_paired": len(y_rev),
        "cv_folds": k_folds,
        "spearman_vs_rev_adj": {
            "qwen_only": _spearman(oof_qwen, y_rev),
            "raw_mean": _spearman(oof_raw, y_rev),
            "mean_shift_ensemble": _spearman(oof_shift, y_rev),
            "oof_affine_ensemble": _spearman(oof_affine, y_rev),
        },
        "spearman_vs_mal_score": {
            "qwen_only": _spearman(oof_qwen, y_mal),
            "mean_shift_ensemble": _spearman(oof_shift, y_mal),
            "oof_affine_ensemble": _spearman(oof_affine, y_mal),
        },
        "affine_vs_mean_shift_bootstrap": _pair_bootstrap_diff(oof_shift, oof_affine, y_rev, n_boot=1000),
        "affine_vs_qwen_bootstrap": _pair_bootstrap_diff(oof_qwen, oof_affine, y_rev, n_boot=1000),
        "median_affine_params": {
            ax: {
                "slope": round(sorted(p[0] for p in ps)[len(ps) // 2], 4),
                "intercept": round(sorted(p[1] for p in ps)[len(ps) // 2], 4),
            }
            for ax, ps in axis_params.items()
            if ps
        },
        "recommendation": (
            "ADOPT_OOF_AFFINE"
            if _spearman(oof_affine, y_rev) > _spearman(oof_shift, y_rev) + 0.002
            else "KEEP_MEAN_SHIFT_EQUIVALENT"
        ),
    }
    with open(OUT_PATH + ".tmp", "w", encoding="utf-8") as out_f:
        json.dump(report, out_f, ensure_ascii=False, indent=2)
    os.replace(OUT_PATH + ".tmp", OUT_PATH)
    print(f"[OK] Affine ABSA OOF CV (n={len(y_rev)}): {report['spearman_vs_rev_adj']} | rec={report['recommendation']}", flush=True)


if __name__ == "__main__":
    main()
