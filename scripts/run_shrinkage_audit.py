"""
Out-of-sample Empirical Bayes shrinkage audit for Honest CQI's review adjustment (rev_adj).
Motivation (from signal_dilution_report.json):
  - Flat rev_adj delivers strong significant lift on High confidence, 3/3 East, and 150K-400K members,
    but dilutes on sparse <150K and 1/3 East titles.
Tests smooth shrinkage weights:
  w(east_n, members, has_rev) = east_factor(east_n) * members_factor(members)
via 5-fold stratified CV on Eastern holdout (strictly zero leakage from East into candidate model —
actually `east_n` is only used as a reliability proxy, so we ALSO test an East-blind shrinkage variant
using ONLY Western signals: members + review presence / confidence proxy!).
Writes data/shrinkage_audit_report.json and public/data/shrinkage_audit_report.json.
"""

from __future__ import annotations

import concurrent.futures
import json
import math
import os
import random
import sys
from typing import Any, Callable, Dict, List

import numpy as np
from scipy.stats import rankdata as _scipy_rankdata

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "shrinkage_audit_report.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "shrinkage_audit_report.json")


def _rankdata(arr: np.ndarray) -> np.ndarray:
    return np.asarray(_scipy_rankdata(arr), dtype=float)


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 6:
        return 0.0
    rx = _rankdata(x)
    ry = _rankdata(y)
    rx -= rx.mean()
    ry -= ry.mean()
    den = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    return float((rx * ry).sum() / den) if den > 1e-12 else 0.0


def _spearman_preranked(x: np.ndarray, ry_centered: np.ndarray, ny: float) -> float:
    if len(x) < 6 or ny <= 1e-12:
        return 0.0
    rx = _rankdata(x)
    rx -= rx.mean()
    den = float(np.sqrt(float(np.dot(rx, rx)) * ny))
    return float(np.dot(rx, ry_centered) / den) if den > 1e-12 else 0.0


def _bootstrap_pair(
    base: np.ndarray,
    cand: np.ndarray,
    target: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> Dict[str, Any]:
    n = len(target)
    r_base = _spearman(base, target)
    r_cand = _spearman(cand, target)
    rng = np.random.default_rng(seed)
    deltas = np.empty(n_boot, dtype=float)
    chunk = 250
    for start in range(0, n_boot, chunk):
        end = min(n_boot, start + chunk)
        idx = rng.integers(0, n, size=(end - start, n))
        rt = _scipy_rankdata(target[idx], axis=1)
        rt -= rt.mean(axis=1, keepdims=True)
        nt = np.sum(rt * rt, axis=1)
        rc = _scipy_rankdata(cand[idx], axis=1)
        rc -= rc.mean(axis=1, keepdims=True)
        rb = _scipy_rankdata(base[idx], axis=1)
        rb -= rb.mean(axis=1, keepdims=True)
        dc = np.sqrt(np.sum(rc * rc, axis=1) * nt)
        db = np.sqrt(np.sum(rb * rb, axis=1) * nt)
        rho_c = np.where((nt > 1e-12) & (dc > 1e-12), np.sum(rc * rt, axis=1) / np.where(dc > 1e-12, dc, 1.0), 0.0)
        rho_b = np.where((nt > 1e-12) & (db > 1e-12), np.sum(rb * rt, axis=1) / np.where(db > 1e-12, db, 1.0), 0.0)
        deltas[start:end] = np.where(nt > 1e-12, rho_c - rho_b, 0.0)
    deltas.sort()
    lo = float(deltas[int(0.025 * n_boot)])
    hi = float(deltas[int(0.975 * n_boot)])
    return {
        "n": n,
        "rho_base": round(r_base, 4),
        "rho_cand": round(r_cand, 4),
        "delta_rho": round(r_cand - r_base, 4),
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
        "p_gt_zero": round(float(np.mean(deltas > 0)), 4),
        "sig95": lo > 0,
    }


def _k_fold_cv(
    rows: List[Dict[str, Any]],
    weight_fn: Callable[[Dict[str, Any], float], float],
    k_grid: List[float],
    n_folds: int = 5,
    seed: int = 42,
) -> Dict[str, Any]:
    rng = random.Random(seed)
    indices = list(range(len(rows)))
    rng.shuffle(indices)
    folds = [indices[i::n_folds] for i in range(n_folds)]
    oof_pred = np.zeros(len(rows), dtype=float)
    oof_west = np.array([r["west"] for r in rows], dtype=float)
    oof_flat = np.array([r["west"] + r["rev"] for r in rows], dtype=float)
    oof_east = np.array([r["east"] for r in rows], dtype=float)
    chosen_ks: List[float] = []

    for fi in range(n_folds):
        val_idx = set(folds[fi])
        train_rows = [rows[i] for i in range(len(rows)) if i not in val_idx]
        tr_west = np.array([r["west"] for r in train_rows], dtype=float)
        tr_rev = np.array([r["rev"] for r in train_rows], dtype=float)
        tr_east = np.array([r["east"] for r in train_rows], dtype=float)
        tr_ry = _rankdata(tr_east)
        tr_ry -= tr_ry.mean()
        tr_ny = float(np.dot(tr_ry, tr_ry))
        best_k = k_grid[0]
        best_r = -9.0
        for kv in k_grid:
            w_arr = np.fromiter((weight_fn(r, kv) for r in train_rows), dtype=float, count=len(train_rows))
            rv = _spearman_preranked(tr_west + w_arr * tr_rev, tr_ry, tr_ny)
            if rv > best_r:
                best_r = rv
                best_k = kv
        chosen_ks.append(best_k)
        for i in folds[fi]:
            oof_pred[i] = rows[i]["west"] + weight_fn(rows[i], best_k) * rows[i]["rev"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pair_pool:
        fw = pair_pool.submit(_bootstrap_pair, oof_west, oof_pred, oof_east, 2000, seed + 7)
        ff = pair_pool.submit(_bootstrap_pair, oof_flat, oof_pred, oof_east, 2000, seed + 19)
        vs_west = fw.result()
        vs_flat = ff.result()

    return {
        "chosen_ks": chosen_ks,
        "median_k": float(np.median(chosen_ks)),
        "vs_west_avg": vs_west,
        "vs_flat_rev": vs_flat,
    }


def _eval_slices(
    rows: List[Dict[str, Any]],
    pred_fn: Callable[[Dict[str, Any]], float],
) -> List[Dict[str, Any]]:
    slices = [
        ("All", lambda r: True),
        ("High conf", lambda r: r["conf"] == "high"),
        ("Medium conf", lambda r: r["conf"] == "medium"),
        ("Low conf", lambda r: r["conf"] == "low"),
        ("<150K members", lambda r: r["members"] < 150_000),
        ("150K-400K", lambda r: 150_000 <= r["members"] < 400_000),
        (">=400K", lambda r: r["members"] >= 400_000),
        ("3/3 East", lambda r: r["east_n"] == 3),
        ("1/3 East", lambda r: r["east_n"] == 1),
    ]
    out: List[Dict[str, Any]] = []
    for label, pred in slices:
        sub = [r for r in rows if pred(r)]
        if len(sub) < 12:
            continue
        w_arr = np.array([r["west"] for r in sub], dtype=float)
        f_arr = np.array([r["west"] + r["rev"] for r in sub], dtype=float)
        s_arr = np.array([pred_fn(r) for r in sub], dtype=float)
        e_arr = np.array([r["east"] for r in sub], dtype=float)
        r_w = _spearman(w_arr, e_arr)
        r_f = _spearman(f_arr, e_arr)
        r_s = _spearman(s_arr, e_arr)
        out.append({
            "label": label,
            "n": len(sub),
            "rho_west": round(r_w, 4),
            "rho_flat": round(r_f, 4),
            "rho_shrunk": round(r_s, 4),
            "delta_shrunk_vs_west": round(r_s - r_w, 4),
            "delta_shrunk_vs_flat": round(r_s - r_f, 4),
        })
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for x in catalog:
        cult = x.get("cultural") or {}
        zs = cult.get("z_scores") or {}
        e_vals = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        if not e_vals or cult.get("mal") is None or cult.get("anilist") is None:
            continue
        members = int((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0)
        rows.append({
            "west": 0.5 * float(cult["mal"]) + 0.5 * float(cult["anilist"]),
            "east": sum(e_vals) / len(e_vals),
            "rev": float(x.get("rev_adj") or 0.0),
            "members": members,
            "east_n": len(e_vals),
            "conf": str(x.get("confidence_tier") or "medium"),
            "conf_score": float(x.get("confidence_score") or 50.0),
            "year": int(x["year"]) if str(x.get("year") or "").isdigit() else 0,
            "has_absa": bool(x.get("why_loved")),
            "n_revs": int(x.get("n_revs") or sum(int(pt.get("count") or 0) for pt in (x.get("rating_timeline") or []) if isinstance(pt, dict))),
        })

    # Candidate 1: Strictly East-blind EB shrinkage by root audience members (m / (m + m0))
    def w_members(r: Dict[str, Any], m0: float) -> float:
        m = max(0.0, float(r["members"]))
        return m / (m + m0)

    # Candidate 2: Confidence-proxy shrinkage (scaled linearly with confidence_score / 100)
    def w_conf_power(r: Dict[str, Any], gamma: float) -> float:
        p = max(0.05, min(1.0, float(r["conf_score"]) / 100.0))
        return math.pow(p, gamma)

    # Candidate 3: Combined members * East-coverage gate (diagnostic upper bound)
    def w_members_east(r: Dict[str, Any], m0: float) -> float:
        m = max(0.0, float(r["members"]))
        e_fac = {1: 0.35, 2: 0.75, 3: 1.0}.get(r["east_n"], 0.5)
        return (m / (m + m0)) * e_fac

    # Candidate 4: Soft-capped global scalar alpha * rev_adj
    def w_scalar(r: Dict[str, Any], alpha: float) -> float:
        return alpha

    # Candidate 5: High-signal niche sweet-spot (log-members EB, prevents giant mainstream over-weighting too)
    def w_log_eb(r: Dict[str, Any], k: float) -> float:
        m = max(1000.0, float(r["members"]))
        base = max(0.0, min(1.0, (math.log10(m) - 4.0) / 1.6))
        return math.pow(base, k)

    # Candidate 6: 2D East-blind Empirical Bayes shrinkage (log_members x review depth proxy n_revs / (n_revs + 6))
    def w_2d_eb_neff(r: Dict[str, Any], k: float) -> float:
        m = max(1000.0, float(r["members"]))
        m_fac = max(0.0, min(1.0, (math.log10(m) - 4.0) / 1.6))
        n_eff = float(r["n_revs"]) if r["n_revs"] > 0 else (12.0 if r["has_absa"] else 1.5)
        r_fac = n_eff / (n_eff + k)
        return m_fac * r_fac

    # Candidate 7: 3D age+volume EB shrinkage (damps brand-new 2024-2026 hype reviews where dilution report is negative)
    def w_3d_age_volume(r: Dict[str, Any], k: float) -> float:
        m = max(1000.0, float(r["members"]))
        m_fac = max(0.0, min(1.0, (math.log10(m) - 4.0) / 1.6))
        n_eff = float(r["n_revs"]) if r["n_revs"] > 0 else (12.0 if r["has_absa"] else 1.5)
        r_fac = n_eff / (n_eff + k)
        yr = int(r["year"] or 2020)
        age = max(0.0, float(2026 - yr))
        age_fac = 0.55 + 0.45 * (age / (age + 3.0))
        return m_fac * r_fac * age_fac

    cv_tasks: Dict[str, tuple[Callable[[Dict[str, Any], float], float], List[float]]] = {
        "scalar": (w_scalar, [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2]),
        "members": (w_members, [25_000, 50_000, 100_000, 150_000, 250_000, 400_000, 600_000]),
        "conf": (w_conf_power, [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]),
        "mem_east": (w_members_east, [0, 50_000, 100_000, 150_000, 250_000, 400_000]),
        "log_eb": (w_log_eb, [0.0, 0.5, 1.0, 1.5, 2.0, 3.0]),
        "2d_eb": (w_2d_eb_neff, [1.0, 3.0, 6.0, 10.0, 16.0, 24.0]),
        "3d_age": (w_3d_age_volume, [1.0, 3.0, 6.0, 10.0, 16.0, 24.0]),
    }
    cv_results: Dict[str, Dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(cv_tasks), os.cpu_count() or 4)) as pool:
        futs = {k: pool.submit(_k_fold_cv, rows, fn, grid) for k, (fn, grid) in cv_tasks.items()}
        for k, fut in futs.items():
            cv_results[k] = fut.result()
    cv_scalar = cv_results["scalar"]
    cv_members = cv_results["members"]
    cv_conf = cv_results["conf"]
    cv_mem_east = cv_results["mem_east"]
    cv_log_eb = cv_results["log_eb"]
    cv_2d_eb = cv_results["2d_eb"]
    cv_3d_age = cv_results["3d_age"]

    # Baseline West vs Flat across full pool
    w_all = np.array([r["west"] for r in rows], dtype=float)
    f_all = np.array([r["west"] + r["rev"] for r in rows], dtype=float)
    e_all = np.array([r["east"] for r in rows], dtype=float)
    flat_boot = _bootstrap_pair(w_all, f_all, e_all, n_boot=2000, seed=42)

    # Pick best East-blind candidate by OOF rho_cand
    east_blind = [
        ("eb_members", "EB Members: m/(m+m₀)", cv_members, lambda r: r["west"] + w_members(r, cv_members["median_k"]) * r["rev"]),
        ("eb_log_members", "Log-Members EB", cv_log_eb, lambda r: r["west"] + w_log_eb(r, cv_log_eb["median_k"]) * r["rev"]),
        ("eb_2d_log_neff", "2D EB: log(m) × n_eff/(n_eff+k)", cv_2d_eb, lambda r: r["west"] + w_2d_eb_neff(r, cv_2d_eb["median_k"]) * r["rev"]),
        ("eb_3d_age_volume", "3D EB: log(m) × n_eff × age/(age+3)", cv_3d_age, lambda r: r["west"] + w_3d_age_volume(r, cv_3d_age["median_k"]) * r["rev"]),
        ("global_scalar", "Global Scalar α·rev_adj", cv_scalar, lambda r: r["west"] + w_scalar(r, cv_scalar["median_k"]) * r["rev"]),
    ]
    best_eb = max(east_blind, key=lambda t: t[2]["vs_west_avg"]["rho_cand"])

    # Also evaluate strict temporal split: train <=2022, test >=2023 (zero future leakage)
    tr_temp = [r for r in rows if 1960 <= r["year"] <= 2022]
    te_temp = [r for r in rows if r["year"] >= 2023]
    temporal_eval = None
    if len(tr_temp) >= 100 and len(te_temp) >= 100:
        best_m0, best_tr_r = 100_000.0, -9.0
        tr_e = np.array([r["east"] for r in tr_temp], dtype=float)
        for m0 in [25_000, 50_000, 100_000, 150_000, 250_000, 400_000, 600_000]:
            tr_p = np.array([r["west"] + w_members(r, m0) * r["rev"] for r in tr_temp], dtype=float)
            rv = _spearman(tr_p, tr_e)
            if rv > best_tr_r:
                best_tr_r = rv
                best_m0 = float(m0)
        te_w = np.array([r["west"] for r in te_temp], dtype=float)
        te_f = np.array([r["west"] + r["rev"] for r in te_temp], dtype=float)
        te_s = np.array([r["west"] + w_members(r, best_m0) * r["rev"] for r in te_temp], dtype=float)
        te_e = np.array([r["east"] for r in te_temp], dtype=float)
        temporal_eval = {
            "train_n": len(tr_temp),
            "test_n": len(te_temp),
            "train_selected_m0": int(best_m0),
            "vs_west_avg": _bootstrap_pair(te_w, te_s, te_e, n_boot=2000, seed=77),
            "vs_flat_rev": _bootstrap_pair(te_f, te_s, te_e, n_boot=2000, seed=88),
        }

    # Check gem-preservation metric: top-100 hidden-gem overlap (<400K members)
    top100_flat = {i for i in sorted(range(len(rows)), key=lambda i: rows[i]["west"] + rows[i]["rev"], reverse=True)[:100]}
    top100_shrunk = {i for i in sorted(range(len(rows)), key=lambda i: best_eb[3](rows[i]), reverse=True)[:100]}
    niche_flat = sum(1 for i in top100_flat if rows[i]["members"] < 400_000)
    niche_shrunk = sum(1 for i in top100_shrunk if rows[i]["members"] < 400_000)

    # Recommendation honesty check
    best_vs_flat_sig = bool(best_eb[2]["vs_flat_rev"]["sig95"])
    if best_vs_flat_sig:
        verdict = f"{best_eb[1]} significantly beats flat rev_adj on 5-fold CV (Δρ={best_eb[2]['vs_flat_rev']['delta_rho']:+.4f}, p<0.05)."
    elif best_eb[2]["vs_west_avg"]["delta_rho"] > flat_boot["delta_rho"]:
        verdict = (
            f"{best_eb[1]} improves point OOF Spearman ({best_eb[2]['vs_west_avg']['rho_cand']:.4f} vs flat "
            f"{flat_boot['rho_cand']:.4f}), but the improvement over flat rev_adj is NOT yet statistically significant "
            f"(CI [{best_eb[2]['vs_flat_rev']['ci95_low']:+.4f}, {best_eb[2]['vs_flat_rev']['ci95_high']:+.4f}]) — keeping "
            f"production flat rev_adj transparent and exposing EB shrinkage as an audited lab candidate."
        )
    else:
        verdict = "Flat rev_adj remains competitive; EB shrinkage does not outperform flat weighting on OOF CV."

    report = {
        "n_holdout": len(rows),
        "flat_baseline": flat_boot,
        "methods": [
            {"id": "eb_members", "label": "EB Members: m/(m+m₀) (East-blind)", "east_blind": True, **cv_members},
            {"id": "eb_log_members", "label": "Log-Members EB (East-blind)", "east_blind": True, **cv_log_eb},
            {"id": "eb_2d_log_neff", "label": "2D EB: log(m) × n_eff/(n_eff+k) (East-blind)", "east_blind": True, **cv_2d_eb},
            {"id": "eb_3d_age_volume", "label": "3D EB: log(m) × n_eff × age/(age+3) (East-blind)", "east_blind": True, **cv_3d_age},
            {"id": "global_scalar", "label": "Global Scalar α·rev_adj (East-blind)", "east_blind": True, **cv_scalar},
            {"id": "conf_power", "label": "Confidence Proxy c^γ (includes East count)", "east_blind": False, **cv_conf},
            {"id": "eb_members_east", "label": "EB Members × East Coverage (diagnostic bound)", "east_blind": False, **cv_mem_east},
        ],
        "best_east_blind_id": best_eb[0],
        "best_east_blind_label": best_eb[1],
        "slice_comparison": _eval_slices(rows, best_eb[3]),
        "temporal_split_2022_to_2023plus": temporal_eval,
        "niche_preservation_top100": {
            "flat_niche_under_400k": niche_flat,
            "shrunk_niche_under_400k": niche_shrunk,
            "overlap_pct": round(len(top100_flat & top100_shrunk), 1),
        },
        "verdict": verdict,
    }

    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(
        f"[OK] Shrinkage audit (N={len(rows)}): flat Δρ={flat_boot['delta_rho']:+.4f} "
        f"| best EB ({best_eb[0]}) vs West Δρ={best_eb[2]['vs_west_avg']['delta_rho']:+.4f} "
        f"vs Flat Δρ={best_eb[2]['vs_flat_rev']['delta_rho']:+.4f} (P={best_eb[2]['vs_flat_rev']['p_gt_zero']:.3f})"
    )


if __name__ == "__main__":
    main()
