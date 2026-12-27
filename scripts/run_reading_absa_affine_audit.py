"""
5-fold cross-validated affine vs mean-shift calibration audit for Reading Edition
blind 2-model ABSA profiles (Qwen vs Gemini, n=487 paired works).
Writes public/data/reading_absa_calibration_report.json.
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
from typing import Any, Dict, List, Tuple

from scipy.stats import spearmanr

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
ABSA_PATH = os.path.join(BASE_DIR, "data", "reading_absa_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_absa_calibration_report.json")
AXES = ("plot", "art", "worldbuilding", "characters", "pacing")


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
    return slope, md - slope * ms


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading = json.load(open(READING_PATH, encoding="utf-8"))
    by_id = {str(x["id"]): x for x in reading}
    absa = json.load(open(ABSA_PATH, encoding="utf-8"))

    paired_rows: List[Dict[str, Any]] = []
    for rid, ent in absa.items():
        if rid not in by_id or not isinstance(ent, dict):
            continue
        qm = ent.get("qwen")
        gm = ent.get("gemini")
        if not (isinstance(qm, dict) and isinstance(gm, dict)):
            continue
        if not any(qm.get(ax) is not None and gm.get(ax) is not None for ax in AXES):
            continue
        paired_rows.append({"id": rid, "cat": str(by_id[rid].get("reading_category") or "manga"), "q": qm, "g": gm})

    rng = random.Random(42)
    rng.shuffle(paired_rows)
    k_folds = 5
    fold_ids = [i % k_folds for i in range(len(paired_rows))]

    axis_reports: Dict[str, Dict[str, Any]] = {}
    all_q: List[float] = []
    all_g: List[float] = []
    all_g_shift: List[float] = []
    all_g_aff: List[float] = []
    cat_errors: Dict[str, Dict[str, List[float]]] = {}

    for ax in AXES:
        raw_err: List[float] = []
        shift_err: List[float] = []
        aff_err: List[float] = []
        ax_q: List[float] = []
        ax_g: List[float] = []
        slopes: List[float] = []
        biases: List[float] = []

        for f in range(k_folds):
            tr_q = [float(r["q"][ax]) for r, fi in zip(paired_rows, fold_ids, strict=True) if fi != f and r["q"].get(ax) is not None and r["g"].get(ax) is not None]
            tr_g = [float(r["g"][ax]) for r, fi in zip(paired_rows, fold_ids, strict=True) if fi != f and r["q"].get(ax) is not None and r["g"].get(ax) is not None]
            if len(tr_q) < 10:
                continue
            shift = (sum(tr_q) - sum(tr_g)) / len(tr_g)
            slope, intercept = _fit_affine(tr_g, tr_q)
            slopes.append(slope)
            biases.append(-shift)
            for r, fi in zip(paired_rows, fold_ids, strict=True):
                if fi != f or r["q"].get(ax) is None or r["g"].get(ax) is None:
                    continue
                qv = float(r["q"][ax])
                gv = float(r["g"][ax])
                g_sh = max(1.0, min(10.0, gv + shift))
                g_af = max(1.0, min(10.0, slope * gv + intercept))
                re_ = abs(gv - qv)
                se_ = abs(g_sh - qv)
                ae_ = abs(g_af - qv)
                raw_err.append(re_)
                shift_err.append(se_)
                aff_err.append(ae_)
                ax_q.append(qv)
                ax_g.append(gv)
                all_q.append(qv)
                all_g.append(gv)
                all_g_shift.append(g_sh)
                all_g_aff.append(g_af)
                ce = cat_errors.setdefault(r["cat"], {"raw": [], "shift": [], "affine": []})
                ce["raw"].append(re_)
                ce["shift"].append(se_)
                ce["affine"].append(ae_)

        if len(ax_q) >= 15:
            rho = float(spearmanr(ax_q, ax_g).statistic)
            axis_reports[ax] = {
                "n": len(ax_q),
                "spearman_rho": round(rho, 4),
                "raw_mae": round(sum(raw_err) / len(raw_err), 4),
                "mean_shift_mae": round(sum(shift_err) / len(shift_err), 4),
                "affine_mae": round(sum(aff_err) / len(aff_err), 4),
                "mean_slope": round(sum(slopes) / len(slopes), 3),
                "bias_gemini_minus_qwen": round(sum(biases) / len(biases), 3),
            }

    overall_rho = float(spearmanr(all_q, all_g).statistic) if len(all_q) >= 20 else 0.0
    raw_mae = sum(abs(g - q) for q, g in zip(all_q, all_g, strict=True)) / max(1, len(all_q))
    shift_mae = sum(abs(g - q) for q, g in zip(all_q, all_g_shift, strict=True)) / max(1, len(all_q))
    aff_mae = sum(abs(g - q) for q, g in zip(all_q, all_g_aff, strict=True)) / max(1, len(all_q))
    rmse_raw = math.sqrt(sum((g - q) ** 2 for q, g in zip(all_q, all_g, strict=True)) / max(1, len(all_q)))
    rmse_aff = math.sqrt(sum((g - q) ** 2 for q, g in zip(all_q, all_g_aff, strict=True)) / max(1, len(all_q)))

    by_cat = {
        cat: {
            "n_axis_pairs": len(v["raw"]),
            "raw_mae": round(sum(v["raw"]) / len(v["raw"]), 4),
            "mean_shift_mae": round(sum(v["shift"]) / len(v["shift"]), 4),
            "affine_mae": round(sum(v["affine"]) / len(v["affine"]), 4),
        }
        for cat, v in sorted(cat_errors.items())
        if v["raw"]
    }

    report = {
        "n_paired_titles": len(paired_rows),
        "n_axis_pairs": len(all_q),
        "overall_spearman": round(overall_rho, 4),
        "overall_bias_gemini_minus_qwen": round(sum(g - q for q, g in zip(all_q, all_g, strict=True)) / max(1, len(all_q)), 4),
        "oof_mae": {
            "raw": round(raw_mae, 4),
            "mean_shift": round(shift_mae, 4),
            "affine": round(aff_mae, 4),
            "gain_affine_vs_raw": round(raw_mae - aff_mae, 4),
        },
        "oof_rmse": {
            "raw": round(rmse_raw, 4),
            "affine": round(rmse_aff, 4),
        },
        "per_axis": axis_reports,
        "by_category": by_cat,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] Reading ABSA 5-fold affine CV (n={len(paired_rows)}, axes={len(all_q)}): "
        f"rho={report['overall_spearman']}, MAE raw={raw_mae:.4f} -> shift={shift_mae:.4f} -> affine={aff_mae:.4f}",
        flush=True,
    )


if __name__ == "__main__":
    main()
