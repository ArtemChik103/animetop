"""v2.0 shadow ablation of age-gated rev_adj variants vs held-out z_east (frozen v1.x untouched)."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats

from .common import REF_YEAR


def _gate_weights(variant: str, ages: np.ndarray, years: np.ndarray) -> np.ndarray:
    if variant == "v1_full":
        return np.ones_like(ages, dtype=float)
    if variant == "off":
        return np.zeros_like(ages, dtype=float)
    if variant == "gate_2020s_off":
        return np.where(years >= 2020, 0.0, 1.0)
    if variant == "gate_age_ge_6":
        return np.where(ages >= 6, 1.0, 0.0)
    if variant == "half_under_6":
        return np.where(ages >= 6, 1.0, 0.5)
    if variant == "smooth_ramp_3_to_8":
        return np.clip((ages - 3.0) / 5.0, 0.0, 1.0)
    if variant == "smooth_ramp_4_to_7":
        return np.clip((ages - 4.0) / 3.0, 0.0, 1.0)
    raise ValueError(f"Unknown variant: {variant}")


def build_rev_adj_v2_shadow(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in catalog:
        cult = it.get("cultural") or {}
        ze = cult.get("z_east")
        yr = int(it.get("year") or 0)
        mal = float(it.get("mal_score") or 0.0)
        if ze is None or yr <= 0 or mal <= 0:
            continue
        ra = float(it.get("rev_adj") or 0.0)
        cqi = float(it.get("cqi_rank") or it.get("cqi") or 0.0)
        rows.append({
            "id": str(it.get("mal_id") or it.get("id") or ""),
            "year": yr,
            "age": max(0, REF_YEAR - yr),
            "mal": mal,
            "cqi": cqi,
            "z_east": float(ze),
            "rev_adj": ra,
        })

    n = len(rows)
    ages = np.array([r["age"] for r in rows], dtype=float)
    years = np.array([r["year"] for r in rows], dtype=int)
    mal = np.array([r["mal"] for r in rows], dtype=float)
    cqi = np.array([r["cqi"] for r in rows], dtype=float)
    ra = np.array([r["rev_adj"] for r in rows], dtype=float)
    ze = np.array([r["z_east"] for r in rows], dtype=float)

    base_top100 = set(np.argsort(-cqi)[:100].tolist())
    slices: List[Tuple[str, np.ndarray]] = [
        ("overall", np.ones(n, dtype=bool)),
        ("age_0_2y", ages <= 2),
        ("age_3_5y", (ages >= 3) & (ages <= 5)),
        ("age_6_10y", (ages >= 6) & (ages <= 10)),
        ("age_11plus", ages >= 11),
        ("era_2020s", years >= 2020),
        ("pre_2020", years < 2020),
    ]

    variants_spec = [
        ("v1_full", "v1.x Frozen (100% all ages)"),
        ("off", "No rev_adj (0% all ages)"),
        ("gate_2020s_off", "OFF for 2020s (year >= 2020)"),
        ("gate_age_ge_6", "Hard Gate (age >= 6y)"),
        ("half_under_6", "Half Weight (age < 6y → 0.5×)"),
        ("smooth_ramp_3_to_8", "Smooth Ramp (0→1 over 3–8y)"),
        ("smooth_ramp_4_to_7", "Smooth Ramp (0→1 over 4–7y)"),
    ]

    rng = np.random.default_rng(42)
    b_iters = 1000
    base_score = mal + ra

    # Pre-sample bootstrap indices for paired variance reduction
    boot_idx_overall = rng.integers(0, n, size=(b_iters, n))
    mask_2020s = years >= 2020
    n_2020s = int(mask_2020s.sum())
    boot_idx_2020s = rng.integers(0, n_2020s, size=(b_iters, n_2020s))
    mask_3_5 = (ages >= 3) & (ages <= 5)
    n_3_5 = int(mask_3_5.sum())
    boot_idx_3_5 = rng.integers(0, n_3_5, size=(b_iters, n_3_5))

    def _boot_delta(cand: np.ndarray, ref: np.ndarray, target_z: np.ndarray, idx_mat: np.ndarray) -> List[float]:
        diffs = np.empty(idx_mat.shape[0], dtype=float)
        for i in range(idx_mat.shape[0]):
            ii = idx_mat[i]
            diffs[i] = (
                float(stats.spearmanr(cand[ii], target_z[ii]).statistic)
                - float(stats.spearmanr(ref[ii], target_z[ii]).statistic)
            )
        lo, hi = np.percentile(diffs, [2.5, 97.5])
        return [round(float(lo), 4), round(float(hi), 4)]

    # 5-fold deterministic temporal-stratified CV checking mean rank gain vs v1_full
    fold_ids = np.arange(n) % 5

    variants_out = []
    for key, label in variants_spec:
        w = _gate_weights(key, ages, years)
        cand_pure = mal + w * ra
        cand_cqi = cqi + (w - 1.0) * ra
        cand_top100 = set(np.argsort(-cand_cqi)[:100].tolist())
        churn = 100 - len(base_top100 & cand_top100)

        by_slice: Dict[str, Any] = {}
        for sname, m in slices:
            r_c = float(stats.spearmanr(cand_pure[m], ze[m]).statistic)
            r_b = float(stats.spearmanr(base_score[m], ze[m]).statistic)
            by_slice[sname] = {
                "n": int(m.sum()),
                "rho": round(r_c, 4),
                "delta_vs_v1": round(r_c - r_b, 4),
            }

        ci_overall = [0.0, 0.0] if key == "v1_full" else _boot_delta(cand_pure, base_score, ze, boot_idx_overall)
        ci_2020s = [0.0, 0.0] if key == "v1_full" else _boot_delta(cand_pure[mask_2020s], base_score[mask_2020s], ze[mask_2020s], boot_idx_2020s)
        ci_3_5 = [0.0, 0.0] if key == "v1_full" else _boot_delta(cand_pure[mask_3_5], base_score[mask_3_5], ze[mask_3_5], boot_idx_3_5)

        cv_gains = []
        for f in range(5):
            mf = fold_ids == f
            cv_gains.append(
                float(stats.spearmanr(cand_pure[mf], ze[mf]).statistic)
                - float(stats.spearmanr(base_score[mf], ze[mf]).statistic)
            )
        win_folds = sum(1 for g in cv_gains if g > 0)

        variants_out.append({
            "key": key,
            "label": label,
            "top100_churn": int(churn),
            "slices": by_slice,
            "ci95_overall_vs_v1": ci_overall,
            "ci95_2020s_vs_v1": ci_2020s,
            "ci95_3_5y_vs_v1": ci_3_5,
            "cv5_mean_delta_vs_v1": round(float(np.mean(cv_gains)), 5),
            "cv5_folds_improved": int(win_folds),
            "strictly_beats_v1_overall": bool(ci_overall[0] > 0),
            "strictly_beats_v1_3_5y": bool(ci_3_5[0] > 0),
        })

    best_shadow = max(
        [v for v in variants_out if v["key"] != "v1_full"],
        key=lambda v: (v["slices"]["overall"]["delta_vs_v1"], v["slices"]["age_3_5y"]["delta_vs_v1"]),
    )
    return {
        "schema": "rev_adj_v2_shadow_age_gate_v1",
        "generated_at": "2027-01-02",
        "ref_year": REF_YEAR,
        "formula_changed": False,
        "n_paired": n,
        "bootstrap_iters": b_iters,
        "variants": variants_out,
        "recommended_v2_candidate": best_shadow["key"],
        "verdict": (
            f"Shadow candidate '{best_shadow['key']}' shifts overall Δρ={best_shadow['slices']['overall']['delta_vs_v1']:+.4f} "
            f"and 3–5y Δρ={best_shadow['slices']['age_3_5y']['delta_vs_v1']:+.4f} vs frozen v1.x "
            f"(Top-100 churn={best_shadow['top100_churn']}). v1.x formula stays frozen until v2.0 RFC."
        ),
    }
