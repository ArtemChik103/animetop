"""Simpson paradox and right-censoring decomposition for Reading Edition status."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Dict, List

import numpy as np

from .common import REF_YEAR, norm_p, ols_hc3, zscore


def build_reading_status_controlled(reading: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in reading:
        st = str(it.get("status") or "").upper()
        if st not in ("FINISHED", "RELEASING"):
            continue
        yr = it.get("year")
        if not yr:
            continue
        cat = str(it.get("reading_category") or "manga")
        obs = len(it.get("observed_platforms") or [])
        pop = max(10.0, float(it.get("popularity") or 100.0))
        pg = str(((it.get("genres") or ["Other"])[0]))
        ew = None
        if it.get("east_z") is not None and it.get("west_z") is not None:
            ew = float(it["east_z"]) - float(it["west_z"])
        rows.append({
            "id": str(it.get("id")),
            "releasing": 1.0 if st == "RELEASING" else 0.0,
            "cqi_rank": float(it.get("cqi_rank") or 0.0),
            "ref_score": float(it.get("ref_score") or 0.0),
            "delta_vs_ref": float(it.get("delta_vs_ref") or 0.0),
            "ew": ew,
            "year": int(yr),
            "age": max(0.0, float(REF_YEAR - int(yr))),
            "cat": cat,
            "obs": float(obs),
            "log_pop": math.log10(pop),
            "genre": pg,
        })

    n = len(rows)
    cats = ["light_novel", "manhwa", "manhua", "web_novel"]
    g_cnt = Counter(r["genre"] for r in rows)
    top_genres = [g for g, c in g_cnt.most_common() if c >= 25 and g != "Drama"]

    def _fit_target(sub: List[Dict[str, Any]], key: str, spec: str) -> Dict[str, Any]:
        y = np.array([r[key] for r in sub], dtype=float)
        cols = [np.ones(len(sub)), np.array([r["releasing"] for r in sub])]
        names = ["intercept", "releasing"]
        if spec in ("cat", "cat_age", "full"):
            for c in cats:
                cols.append(np.array([1.0 if r["cat"] == c else 0.0 for r in sub]))
                names.append(f"cat_{c}")
        if spec in ("cat_age", "full"):
            cols.append(zscore(np.array([r["age"] for r in sub])))
            names.append("age_z")
        if spec == "full":
            cols.append(zscore(np.array([r["obs"] for r in sub])))
            names.append("obs_z")
            cols.append(zscore(np.array([r["log_pop"] for r in sub])))
            names.append("log_pop_z")
            for g in top_genres:
                cols.append(np.array([1.0 if r["genre"] == g else 0.0 for r in sub]))
                names.append(f"genre_{g}")
        X = np.column_stack(cols)
        b, se, _, ar2 = ols_hc3(X, y)
        z = float(b[1] / se[1]) if se[1] > 1e-12 else 0.0
        out: Dict[str, Any] = {
            "n": len(sub),
            "releasing_coef": round(float(b[1]), 4),
            "se_hc3": round(float(se[1]), 4),
            "ci95_hc3": [round(float(b[1] - 1.96 * se[1]), 4), round(float(b[1] + 1.96 * se[1]), 4)],
            "p_hc3": round(norm_p(z), 4),
            "sig_95": abs(z) >= 1.96,
            "adj_r2": round(ar2, 4),
        }
        if "age_z" in names:
            ai = names.index("age_z")
            az = float(b[ai] / se[ai]) if se[ai] > 1e-12 else 0.0
            out["age_z_coef"] = round(float(b[ai]), 4)
            out["age_z_p"] = round(norm_p(az), 4)
        return out

    ew_rows = [r for r in rows if r["ew"] is not None]
    targets = {
        "cqi_rank": {sp: _fit_target(rows, "cqi_rank", sp) for sp in ("raw", "cat", "cat_age", "full")},
        "ref_score": {sp: _fit_target(rows, "ref_score", sp) for sp in ("raw", "cat", "cat_age", "full")},
        "delta_vs_ref": {sp: _fit_target(rows, "delta_vs_ref", sp) for sp in ("raw", "cat", "cat_age", "full")},
        "east_minus_west": {sp: _fit_target(ew_rows, "ew", sp) for sp in ("raw", "cat", "cat_age", "full")},
    }

    overlap = [r for r in rows if 2015 <= r["year"] <= 2023]
    overlap_ew = [r for r in ew_rows if 2015 <= r["year"] <= 2023]
    cohort_overlap = {
        "year_range": [2015, 2023],
        "n": len(overlap),
        "finished_n": sum(1 for r in overlap if r["releasing"] == 0.0),
        "releasing_n": sum(1 for r in overlap if r["releasing"] == 1.0),
        "cqi_rank_full": _fit_target(overlap, "cqi_rank", "full"),
        "east_minus_west_full": _fit_target(overlap_ew, "ew", "full"),
    }

    ew_dec = [r for r in ew_rows if r["year"] <= 1999 or r["year"] >= 2020]

    def _ew_shift_model(sub: List[Dict[str, Any]], with_cat: bool) -> Dict[str, Any]:
        y = np.array([r["ew"] for r in sub], dtype=float)
        cols = [np.ones(len(sub)), np.array([1.0 if r["year"] >= 2020 else 0.0 for r in sub])]
        if with_cat:
            for c in cats:
                cols.append(np.array([1.0 if r["cat"] == c else 0.0 for r in sub]))
        X = np.column_stack(cols)
        b, se, _, ar2 = ols_hc3(X, y)
        z = float(b[1] / se[1]) if se[1] > 1e-12 else 0.0
        return {
            "n": len(sub),
            "coef_2020s_vs_pre2000": round(float(b[1]), 4),
            "ci95_hc3": [round(float(b[1] - 1.96 * se[1]), 4), round(float(b[1] + 1.96 * se[1]), 4)],
            "p_hc3": round(norm_p(z), 4),
            "adj_r2": round(ar2, 4),
        }

    by_cat = []
    for c in ["manga", "light_novel", "manhwa", "manhua", "web_novel"]:
        sub = [r for r in rows if r["cat"] == c]
        fin = np.array([r["cqi_rank"] for r in sub if r["releasing"] == 0.0])
        rel = np.array([r["cqi_rank"] for r in sub if r["releasing"] == 1.0])
        y = np.array([r["cqi_rank"] for r in sub])
        X = np.column_stack([np.ones(len(sub)), np.array([r["releasing"] for r in sub]), zscore(np.array([r["age"] for r in sub]))])
        b, se, _, _ = ols_hc3(X, y)
        z = float(b[1] / se[1]) if se[1] > 1e-12 else 0.0
        by_cat.append({
            "category": c,
            "finished_n": len(fin),
            "releasing_n": len(rel),
            "raw_diff": round(float(rel.mean() - fin.mean()), 4),
            "age_ctrl_diff": round(float(b[1]), 4),
            "age_ctrl_ci95": [round(float(b[1] - 1.96 * se[1]), 4), round(float(b[1] + 1.96 * se[1]), 4)],
            "age_ctrl_p": round(norm_p(z), 4),
            "mean_year_finished": round(float(np.mean([r["year"] for r in sub if r["releasing"] == 0.0])), 1),
            "mean_year_releasing": round(float(np.mean([r["year"] for r in sub if r["releasing"] == 1.0])), 1),
        })

    return {
        "schema": "reading_status_controlled_v1",
        "generated_at": "2027-01-02",
        "n_dated_fin_rel": n,
        "n_with_ew": len(ew_rows),
        "controls_full": [
            "reading_category (ref=manga)",
            "age_z (2027-year)",
            "obs_count_z",
            "log10_pop_z",
            f"primary_genre ({len(top_genres)} dummies >=25, ref=Drama)",
        ],
        "targets": targets,
        "cohort_overlap_2015_2023": cohort_overlap,
        "ew_decade_shift_decomposition": {
            "raw_2020s_vs_pre2000": _ew_shift_model(ew_dec, False),
            "cat_controlled_2020s_vs_pre2000": _ew_shift_model(ew_dec, True),
            "manga_only_2020s_vs_pre2000": _ew_shift_model([r for r in ew_dec if r["cat"] == "manga"], False),
        },
        "by_category_age_controlled": by_cat,
    }
