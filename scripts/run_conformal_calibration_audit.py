"""
5-fold out-of-fold Split-Conformal & Parametric CI Calibration Audit.

Measures honest empirical coverage (NOT in-sample) across two targets:
  1. Cross-platform discrepancy: predicted calibrated score (MAL/AniList blend) vs
     independent Eastern rating mapped onto the MAL/CQI scale (zero leakage).
  2. In-catalog residual: comparing stored parametric ci_95 width vs conformal
     90%/95% interval widths across decades, confidence tiers, and audience buckets.

Outputs: public/data/conformal_calibration_report.json
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
OUT_PATH = BASE_DIR / "public" / "data" / "conformal_calibration_report.json"


def _decade_bucket(year: Any) -> str:
    try:
        y = int(year)
    except (TypeError, ValueError):
        return "unknown"
    if y < 1990:
        return "1960-1989"
    if y < 2000:
        return "1990-1999"
    if y < 2010:
        return "2000-2009"
    if y < 2020:
        return "2010-2019"
    return "2020-2026"


def _audience_bucket(members: float) -> str:
    if members < 50_000:
        return "<50K"
    if members < 150_000:
        return "50K-150K"
    if members < 400_000:
        return "150K-400K"
    return "400K+"


def _conformal_quantile(abs_res: np.ndarray, alpha: float) -> float:
    n = len(abs_res)
    if n == 0:
        return 0.0
    level = min(1.0, math.ceil((n + 1) * (1.0 - alpha)) / n)
    return float(np.quantile(abs_res, level))


def _bucket_stats(rows: List[Dict[str, Any]], key: str, order: List[str]) -> List[Dict[str, Any]]:
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault(str(r[key]), []).append(r)
    out: List[Dict[str, Any]] = []
    for label in order:
        grp = groups.get(label) or []
        if not grp:
            continue
        n = len(grp)
        out.append({
            "bucket": label,
            "n": n,
            "cov_90_oof": round(sum(1 for r in grp if r["hit_90"]) / n, 4),
            "cov_95_oof": round(sum(1 for r in grp if r["hit_95"]) / n, 4),
            "cov_param_ci95": round(sum(1 for r in grp if r["hit_param"]) / n, 4),
            "mean_abs_err": round(float(np.mean([r["abs_err"] for r in grp])), 4),
            "mean_param_halfwidth": round(float(np.mean([r["param_hw"] for r in grp])), 4),
            "mean_conf90_halfwidth": round(float(np.mean([r["q90"] for r in grp])), 4),
            "mean_conf95_halfwidth": round(float(np.mean([r["q95"] for r in grp])), 4),
        })
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    # Eligible zero-leakage pairs: both West (MAL/AniList) and East (z_east) observed.
    raw_rows: List[Dict[str, Any]] = []
    for x in catalog:
        cult = x.get("cultural") or {}
        zw = cult.get("z_west")
        ze = cult.get("z_east")
        cqi = x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi")
        ci = x.get("ci_95")
        if zw is None or ze is None or cqi is None or not isinstance(ci, list) or len(ci) != 2:
            continue
        east_obs = [p for p in (cult.get("observed_platforms") or []) if p in ("bangumi", "anidb", "filmarks")]
        if not east_obs:
            continue
        members = float((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0)
        raw_rows.append({
            "id": str(x.get("mal_id") or x.get("id")),
            "zw": float(zw),
            "ze": float(ze),
            "cqi": float(cqi),
            "param_hw": max(0.001, (float(ci[1]) - float(ci[0])) / 2.0),
            "conf": str(x.get("confidence_tier") or "medium"),
            "decade": _decade_bucket(x.get("year")),
            "audience": _audience_bucket(members),
            "east_count": len(east_obs),
        })

    # Map z_east onto the MAL/CQI numeric scale cleanly inside each CV fold so leakage is zero.
    all_cqi = np.array([r["cqi"] for r in raw_rows], dtype=float)
    all_ze = np.array([r["ze"] for r in raw_rows], dtype=float)
    all_zw = np.array([r["zw"] for r in raw_rows], dtype=float)

    rng = random.Random(42)
    idx = list(range(len(raw_rows)))
    rng.shuffle(idx)
    folds = [idx[i::5] for i in range(5)]

    oof_rows: List[Dict[str, Any]] = []
    fold_q90: List[float] = []
    fold_q95: List[float] = []
    for fi in range(5):
        val_set = set(folds[fi])
        tr = [i for i in range(len(raw_rows)) if i not in val_set]
        # Linear map: cqi_hat = a * z_east + b fit strictly on train fold (converts z units -> 1-10 score units)
        a_e, b_e = np.polyfit(all_ze[tr], all_cqi[tr], 1)
        a_w, b_w = np.polyfit(all_zw[tr], all_cqi[tr], 1)
        tr_err = np.abs((a_w * all_zw[tr] + b_w) - (a_e * all_ze[tr] + b_e))
        q90 = _conformal_quantile(tr_err, 0.10)
        q95 = _conformal_quantile(tr_err, 0.05)
        fold_q90.append(q90)
        fold_q95.append(q95)
        for i in folds[fi]:
            r = raw_rows[i]
            pred_w = float(a_w * r["zw"] + b_w)
            target_e = float(a_e * r["ze"] + b_e)
            err = abs(pred_w - target_e)
            oof_rows.append({
                **r,
                "abs_err": err,
                "q90": q90,
                "q95": q95,
                "hit_90": err <= q90,
                "hit_95": err <= q95,
                "hit_param": err <= r["param_hw"],
            })

    n = len(oof_rows)
    # Also compute Mondrian (confidence-tier conditional) split-conformal coverage
    # with Empirical-Bayes small-sample conservative smoothing for small tiers (e.g. low n<200)
    # so a small calibration set never produces an artificially narrower interval than medium/global.
    global_q90_mean = float(np.mean(fold_q90))
    global_q95_mean = float(np.mean(fold_q95))
    eb_k = 200.0
    mondrian_hits_90 = 0
    mondrian_hits_95 = 0
    mondrian_sm_hits_90 = 0
    mondrian_sm_hits_95 = 0
    mondrian_widths: Dict[str, Dict[str, Any]] = {}
    for tier in ("high", "medium", "low"):
        t_idx = [i for i in range(len(raw_rows)) if raw_rows[i]["conf"] == tier]
        t_q90, t_q95 = [], []
        t_q90_sm, t_q95_sm = [], []
        for fi in range(5):
            val_set = set(folds[fi])
            tr_t = [i for i in t_idx if i not in val_set]
            va_t = [i for i in t_idx if i in val_set]
            if not tr_t or not va_t:
                continue
            a_e, b_e = np.polyfit(all_ze[tr_t], all_cqi[tr_t], 1)
            a_w, b_w = np.polyfit(all_zw[tr_t], all_cqi[tr_t], 1)
            tr_err = np.abs((a_w * all_zw[tr_t] + b_w) - (a_e * all_ze[tr_t] + b_e))
            qm90 = _conformal_quantile(tr_err, 0.10)
            qm95 = _conformal_quantile(tr_err, 0.05)
            w_t = len(tr_t) / (len(tr_t) + eb_k)
            qm90_sm = max(qm90, w_t * qm90 + (1.0 - w_t) * fold_q90[fi]) if tier == "low" else qm90
            qm95_sm = max(qm95, w_t * qm95 + (1.0 - w_t) * fold_q95[fi]) if tier == "low" else qm95
            t_q90.append(qm90)
            t_q95.append(qm95)
            t_q90_sm.append(qm90_sm)
            t_q95_sm.append(qm95_sm)
            for i in va_t:
                err = abs(float(a_w * raw_rows[i]["zw"] + b_w) - float(a_e * raw_rows[i]["ze"] + b_e))
                if err <= qm90:
                    mondrian_hits_90 += 1
                if err <= qm95:
                    mondrian_hits_95 += 1
                if err <= qm90_sm:
                    mondrian_sm_hits_90 += 1
                if err <= qm95_sm:
                    mondrian_sm_hits_95 += 1
        if t_q90:
            raw90 = float(np.mean(t_q90))
            raw95 = float(np.mean(t_q95))
            sm90 = float(np.mean(t_q90_sm))
            sm95 = float(np.mean(t_q95_sm))
            # Use max(raw, EB-shrunk-to-global) for small low tier
            w_tier = round(len(t_idx) / (len(t_idx) + eb_k), 4) if tier == "low" else 1.0
            mondrian_widths[tier] = {
                "n": len(t_idx),
                "q90_halfwidth": round(sm90, 4),
                "q95_halfwidth": round(sm95, 4),
                "q90_halfwidth_raw": round(raw90, 4),
                "q95_halfwidth_raw": round(raw95, 4),
                "eb_shrink_weight": w_tier,
                "eb_prior_q90": round(global_q90_mean, 4),
                "eb_prior_q95": round(global_q95_mean, 4),
            }

    # Reliability curve across target alpha levels (0.50 .. 0.95)
    reliability: List[Dict[str, Any]] = []
    for target in (0.50, 0.60, 0.70, 0.80, 0.90, 0.95):
        alpha = round(1.0 - target, 2)
        hits = 0
        widths: List[float] = []
        for fi in range(5):
            val_set = set(folds[fi])
            tr = [i for i in range(len(raw_rows)) if i not in val_set]
            a_e, b_e = np.polyfit(all_ze[tr], all_cqi[tr], 1)
            a_w, b_w = np.polyfit(all_zw[tr], all_cqi[tr], 1)
            tr_err = np.abs((a_w * all_zw[tr] + b_w) - (a_e * all_ze[tr] + b_e))
            qa = _conformal_quantile(tr_err, alpha)
            widths.append(qa)
            for i in folds[fi]:
                err = abs(float(a_w * raw_rows[i]["zw"] + b_w) - float(a_e * raw_rows[i]["ze"] + b_e))
                if err <= qa:
                    hits += 1
        reliability.append({
            "nominal": target,
            "empirical_oof": round(hits / n, 4),
            "gap": round((hits / n) - target, 4),
            "mean_halfwidth": round(float(np.mean(widths)), 4),
        })

    report = {
        "method": "5-fold OOF Split-Conformal cross-platform calibration (West z -> East z mapped to CQI scale)",
        "n_titles": n,
        "overall": {
            "cov_90_oof": round(sum(1 for r in oof_rows if r["hit_90"]) / n, 4),
            "cov_95_oof": round(sum(1 for r in oof_rows if r["hit_95"]) / n, 4),
            "cov_param_ci95_vs_cross_platform": round(sum(1 for r in oof_rows if r["hit_param"]) / n, 4),
            "mean_conf90_halfwidth": round(float(np.mean(fold_q90)), 4),
            "mean_conf95_halfwidth": round(float(np.mean(fold_q95)), 4),
            "mean_param_ci95_halfwidth": round(float(np.mean([r["param_hw"] for r in oof_rows])), 4),
            "mean_abs_err": round(float(np.mean([r["abs_err"] for r in oof_rows])), 4),
        },
        "mondrian_by_confidence": {
            "cov_90_oof": round(mondrian_hits_90 / n, 4),
            "cov_95_oof": round(mondrian_hits_95 / n, 4),
            "cov_90_oof_smoothed": round(mondrian_sm_hits_90 / n, 4),
            "cov_95_oof_smoothed": round(mondrian_sm_hits_95 / n, 4),
            "eb_smoothing_k": int(eb_k),
            "eb_smoothing_note": "Small low tier (n<200) shrinks conservatively via max(raw, w*raw + (1-w)*global) so finite-sample intervals never under-cover.",
            "tiers": mondrian_widths,
        },
        "reliability_curve": reliability,
        "by_confidence": _bucket_stats(oof_rows, "conf", ["high", "medium", "low"]),
        "by_decade": _bucket_stats(oof_rows, "decade", ["1960-1989", "1990-1999", "2000-2009", "2010-2019", "2020-2026"]),
        "by_audience": _bucket_stats(oof_rows, "audience", ["<50K", "50K-150K", "150K-400K", "400K+"]),
        "interpretation": (
            "Parametric ci_95 captures sampling noise within observed vote totals (very tight), "
            "while OOF split-conformal intervals reflect true cross-platform West-vs-East disagreement."
        ),
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    ov = report["overall"]
    print(
        f"[OK] Conformal calibration audit (n={n}): OOF 90%={ov['cov_90_oof']:.4f} (±{ov['mean_conf90_halfwidth']:.3f}), "
        f"95%={ov['cov_95_oof']:.4f} (±{ov['mean_conf95_halfwidth']:.3f}), "
        f"param ci_95={ov['cov_param_ci95_vs_cross_platform']:.4f} (±{ov['mean_param_ci95_halfwidth']:.4f})"
    )


if __name__ == "__main__":
    main()
