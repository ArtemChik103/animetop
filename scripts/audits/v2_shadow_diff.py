"""Full catalog v1.x vs v2.0-shadow diff explorer dataset (zero mutation of frozen v1.x)."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
from scipy import stats

from .common import REF_YEAR


def build_v2_shadow_catalog_diff(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    # Precompute platform-composition offsets (matching OLS HC3 signs empirically, shadow only)
    # Using purely observed group means? Better: compute exact OLS residuals for has_bangumi/has_filmarks/has_anidb
    # centered to zero mean so global CQI scale never drifts.
    rows = []
    for it in catalog:
        cqi = float(it.get("cqi_rank") or it.get("cqi") or 0.0)
        mal = float(it.get("mal_score") or 0.0)
        yr = int(it.get("year") or 0)
        if not (cqi and mal):
            continue
        cult = it.get("cultural") or {}
        obs = set(cult.get("observed_platforms") or [])
        ra = float(it.get("rev_adj") or 0.0)
        age = max(0, REF_YEAR - yr) if yr > 0 else 10
        ze = cult.get("z_east")
        rows.append({
            "id": str(it.get("mal_id") or it.get("id") or ""),
            "en": str(it.get("en") or ""),
            "year": yr,
            "age": age,
            "mal": mal,
            "cqi_v1": cqi,
            "rev_adj": ra,
            "z_east": float(ze) if ze is not None else None,
            "has_bgm": 1.0 if "bangumi" in obs else 0.0,
            "has_fm": 1.0 if "filmarks" in obs else 0.0,
            "has_adb": 1.0 if "anidb" in obs else 0.0,
            "obs": len(obs),
        })

    # Fit centered linear adjustment on (has_bgm, has_adb) relative to catalog baseline
    n = len(rows)
    y_d = np.array([r["cqi_v1"] - r["mal"] for r in rows], dtype=float)
    bgm = np.array([r["has_bgm"] for r in rows], dtype=float)
    adb = np.array([r["has_adb"] for r in rows], dtype=float)
    X_p = np.column_stack([np.ones(n), bgm - bgm.mean(), adb - adb.mean()])
    bp = np.linalg.lstsq(X_p, y_d, rcond=None)[0]
    b_bgm_adj = float(bp[1])
    b_adb_adj = float(bp[2])

    # Shadow variants:
    # A) v2_half_under_6: 0.5x rev_adj for age < 6
    # B) v2_ramp_4_7: linear 0->1 over age 4..7
    # C) v2_half_plus_plat: half_under_6 + 0.5x centered platform-composition neutralization (exploratory)
    def _compute_variant(mode: str) -> Dict[str, Any]:
        c_v1 = np.array([r["cqi_v1"] for r in rows], dtype=float)
        c_new = np.empty(n, dtype=float)
        for i, r in enumerate(rows):
            if mode == "half_under_6":
                w = 1.0 if r["age"] >= 6 else 0.5
                c_new[i] = r["cqi_v1"] + (w - 1.0) * r["rev_adj"]
            elif mode == "ramp_4_7":
                w = float(np.clip((r["age"] - 4.0) / 3.0, 0.0, 1.0))
                c_new[i] = r["cqi_v1"] + (w - 1.0) * r["rev_adj"]
            else:
                w = 1.0 if r["age"] >= 6 else 0.5
                p_off = 0.5 * (b_bgm_adj * (r["has_bgm"] - bgm.mean()) + b_adb_adj * (r["has_adb"] - adb.mean()))
                c_new[i] = r["cqi_v1"] + (w - 1.0) * r["rev_adj"] - p_off

        r_v1 = np.argsort(np.argsort(-c_v1)) + 1
        r_new = np.argsort(np.argsort(-c_new)) + 1
        top100_v1 = set(np.argsort(-c_v1)[:100].tolist())
        top100_new = set(np.argsort(-c_new)[:100].tolist())
        churn = 100 - len(top100_v1 & top100_new)
        rho_all = float(stats.spearmanr(c_v1, c_new).statistic)

        east_idx = [i for i, r in enumerate(rows) if r["z_east"] is not None]
        ze = np.array([rows[i]["z_east"] for i in east_idx], dtype=float)
        m_e = np.array([rows[i]["mal"] for i in east_idx], dtype=float)
        ra_e = np.array([rows[i]["rev_adj"] for i in east_idx], dtype=float)
        age_e = np.array([rows[i]["age"] for i in east_idx], dtype=float)
        if mode == "half_under_6":
            w_e = np.where(age_e >= 6, 1.0, 0.5)
        elif mode == "ramp_4_7":
            w_e = np.clip((age_e - 4.0) / 3.0, 0.0, 1.0)
        else:
            w_e = np.where(age_e >= 6, 1.0, 0.5)
        drho_ov = float(stats.spearmanr(m_e + w_e * ra_e, ze).statistic - stats.spearmanr(m_e + ra_e, ze).statistic)
        m35 = (age_e >= 3) & (age_e <= 5)
        drho_35 = float(
            stats.spearmanr((m_e + w_e * ra_e)[m35], ze[m35]).statistic
            - stats.spearmanr((m_e + ra_e)[m35], ze[m35]).statistic
        )

        deltas = c_new - c_v1
        order_up = np.argsort(-deltas)[:10]
        order_dn = np.argsort(deltas)[:10]
        entered = sorted([rows[i] for i in (top100_new - top100_v1)], key=lambda x: x["cqi_v1"], reverse=True)
        exited = sorted([rows[i] for i in (top100_v1 - top100_new)], key=lambda x: x["cqi_v1"], reverse=True)

        return {
            "key": mode,
            "spearman_vs_v1": round(rho_all, 5),
            "top100_churn": int(churn),
            "top100_entered": [x["en"] for x in entered[:8]],
            "top100_exited": [x["en"] for x in exited[:8]],
            "delta_rho_east_overall": round(drho_ov, 4),
            "delta_rho_east_3_5y": round(drho_35, 4),
            "mean_abs_shift": round(float(np.mean(np.abs(deltas))), 4),
            "max_abs_shift": round(float(np.max(np.abs(deltas))), 4),
            "top_risers": [
                {
                    "id": rows[i]["id"],
                    "en": rows[i]["en"],
                    "year": rows[i]["year"],
                    "v1": round(float(c_v1[i]), 3),
                    "v2": round(float(c_new[i]), 3),
                    "diff": round(float(deltas[i]), 3),
                    "rank_shift": int(r_v1[i] - r_new[i]),
                }
                for i in order_up
            ],
            "top_fallers": [
                {
                    "id": rows[i]["id"],
                    "en": rows[i]["en"],
                    "year": rows[i]["year"],
                    "v1": round(float(c_v1[i]), 3),
                    "v2": round(float(c_new[i]), 3),
                    "diff": round(float(deltas[i]), 3),
                    "rank_shift": int(r_v1[i] - r_new[i]),
                }
                for i in order_dn
            ],
        }

    return {
        "schema": "v2_shadow_catalog_diff_v1",
        "generated_at": "2027-01-02",
        "formula_changed": False,
        "n_titles": n,
        "platform_raw_coefs": {
            "bangumi_vs_pool": round(b_bgm_adj, 4),
            "anidb_vs_pool": round(b_adb_adj, 4),
        },
        "variants": {
            "half_under_6": _compute_variant("half_under_6"),
            "ramp_4_7": _compute_variant("ramp_4_7"),
            "half_plus_plat": _compute_variant("half_plus_plat"),
        },
    }
