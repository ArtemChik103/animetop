"""Controlled decomposition of the Anime - Source (Reading Edition) adaptation gap."""

from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np

from .common import boot_ci, era_bucket, fmt_bucket, norm_p, ols_hc3, zscore


def build_adaptation_gap_controlled(catalog: List[Dict[str, Any]], reading: List[Dict[str, Any]]) -> Dict[str, Any]:
    anime_by_id = {str(x.get("mal_id") or x.get("id") or ""): x for x in catalog}
    rows = []
    for rd in reading:
        aa = rd.get("anime_adaptation")
        if not aa:
            continue
        mid = str(aa.get("mal_id") or "")
        an = anime_by_id.get(mid)
        if not an:
            continue
        c_an = float(an.get("cqi_rank") or an.get("cqi") or 0.0)
        c_rd = float(rd.get("cqi_rank") or rd.get("cqi") or 0.0)
        if not (c_an and c_rd):
            continue
        yr = int(an.get("year") or aa.get("year") or 0)
        obs_an = len((an.get("cultural") or {}).get("observed_platforms") or [])
        obs_rd = len(rd.get("observed_platforms") or [])
        rows.append({
            "anime_id": mid,
            "reading_id": str(rd.get("id") or ""),
            "cat": str(rd.get("reading_category") or "unknown"),
            "era": era_bucket(yr) if yr > 0 else "2010s",
            "fmt": fmt_bucket(str(an.get("format_type") or "")),
            "year": yr,
            "gap": c_an - c_rd,
            "d_obs": float(obs_an - obs_rd),
            "log_mem_an": math.log10(max(100, int(an.get("members") or 100))),
            "is_releasing": 1.0 if str(rd.get("status") or "").upper() == "RELEASING" else 0.0,
            "title_en": str(an.get("en") or aa.get("en") or mid),
            "src_en": str(rd.get("en") or ""),
        })

    n = len(rows)
    y = np.array([r["gap"] for r in rows], dtype=float)
    by_cat: Dict[str, Any] = {}
    for cat in sorted({r["cat"] for r in rows}):
        vals = np.array([r["gap"] for r in rows if r["cat"] == cat], dtype=float)
        by_cat[cat] = {
            "n": int(len(vals)),
            "mean_gap": round(float(vals.mean()), 4),
            "ci95": boot_ci(vals, iters=1500) if len(vals) >= 5 else [round(float(vals.mean()), 4)] * 2,
            "anime_wins_pct": round(float((vals > 0).mean() * 100.0), 1),
        }

    by_era: Dict[str, Any] = {}
    for era in ("pre2000", "2000s", "2010s", "2020s"):
        vals = np.array([r["gap"] for r in rows if r["era"] == era], dtype=float)
        if len(vals) == 0:
            continue
        by_era[era] = {
            "n": int(len(vals)),
            "mean_gap": round(float(vals.mean()), 4),
            "ci95": boot_ci(vals, iters=1500) if len(vals) >= 5 else [round(float(vals.mean()), 4)] * 2,
        }

    # OLS HC3: gap ~ category + era + fmt + d_obs + log_mem_an_z + is_releasing
    cols = [np.ones(n)]
    names = ["intercept"]
    for cat in ("light_novel", "manhwa", "manhua", "web_novel"):  # ref = manga
        if sum(1 for r in rows if r["cat"] == cat) >= 5:
            cols.append(np.array([1.0 if r["cat"] == cat else 0.0 for r in rows]))
            names.append(f"cat_{cat}")
    for era in ("2000s", "2010s", "2020s"):  # ref = pre2000
        cols.append(np.array([1.0 if r["era"] == era else 0.0 for r in rows]))
        names.append(f"era_{era}")
    for fmt in ("movie", "ova", "ona"):  # ref = tv
        if sum(1 for r in rows if r["fmt"] == fmt) >= 5:
            cols.append(np.array([1.0 if r["fmt"] == fmt else 0.0 for r in rows]))
            names.append(f"fmt_{fmt}")
    d_obs = np.array([r["d_obs"] for r in rows])
    cols.append(d_obs - d_obs.mean())
    names.append("d_obs_c")
    cols.append(zscore(np.array([r["log_mem_an"] for r in rows])))
    names.append("log_members_anime_z")
    cols.append(np.array([r["is_releasing"] for r in rows]))
    names.append("source_releasing")

    X = np.column_stack(cols)
    beta, se, r2, adj_r2 = ols_hc3(X, y)
    # Centered adjusted intercept = predicted gap at mean covariates
    coefs = []
    for nm, b, s in zip(names, beta, se, strict=True):
        z = float(b / s) if s > 1e-9 else 0.0
        coefs.append({
            "term": nm,
            "coef": round(float(b), 4),
            "hc3_se": round(float(s), 4),
            "p": round(norm_p(z), 4),
            "sig": bool(norm_p(z) < 0.05),
        })

    # Mean-centered gap accounting for d_obs (obs imbalance between anime & reading)
    obs_idx = names.index("d_obs_c")
    gap_obs_eq = y - beta[obs_idx] * d_obs
    rows_sorted = sorted(rows, key=lambda r: r["gap"], reverse=True)
    return {
        "schema": "adaptation_gap_controlled_v1",
        "generated_at": "2027-01-02",
        "n_pairs": n,
        "raw_mean_gap": round(float(y.mean()), 4),
        "raw_ci95": boot_ci(y, iters=2000),
        "anime_wins_pct": round(float((y > 0).mean() * 100.0), 1),
        "obs_equalized_mean_gap": round(float(gap_obs_eq.mean()), 4),
        "obs_equalized_ci95": boot_ci(gap_obs_eq, iters=2000),
        "model_fit": {"r2": round(r2, 4), "adj_r2": round(adj_r2, 4)},
        "by_category": by_cat,
        "by_era": by_era,
        "coefficients": coefs,
        "top_anime_upgrades": [
            {"title": r["title_en"], "source": r["src_en"], "cat": r["cat"], "gap": round(r["gap"], 3)}
            for r in rows_sorted[:8]
        ],
        "top_source_wins": [
            {"title": r["title_en"], "source": r["src_en"], "cat": r["cat"], "gap": round(r["gap"], 3)}
            for r in rows_sorted[-8:][::-1]
        ],
        "verdict": (
            f"Across {n} matched anime-source pairs, raw anime−source gap is {float(y.mean()):+.3f} "
            f"(anime wins {float((y > 0).mean() * 100):.1f}%). Controls explain {adj_r2 * 100:.1f}% of variance."
        ),
    }
