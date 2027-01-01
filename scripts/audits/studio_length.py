"""Controlled Studio Premium & Season Length audits (OLS HC3 + franchise-cluster bootstrap)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any, Dict, List

import numpy as np

from .common import era_bucket, fmt_bucket, norm_p, ols_hc3, zscore


def _ep_bucket(ep: int) -> str:
    if ep <= 1:
        return "single"
    if ep <= 13:
        return "cour_1_13"
    if ep <= 26:
        return "cour_14_26"
    if ep <= 52:
        return "long_27_52"
    return "mega_53plus"


def build_studio_length_controlled(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in catalog:
        cqi = float(it.get("cqi_rank") or it.get("cqi") or 0.0)
        mal = float(it.get("mal_score") or 0.0)
        if not (cqi and mal):
            continue
        yr = int(it.get("year") or 0)
        ep = int(it.get("episodes") or 0)
        if yr <= 0:
            continue
        cult = it.get("cultural") or {}
        obs = len(cult.get("observed_platforms") or [])
        seq = it.get("sequel_info") or {}
        fid = str(seq.get("franchise_id") or it.get("mal_id") or it.get("id") or "")
        st = str(it.get("studio") or "Unknown").strip()
        rows.append({
            "fid": fid,
            "studio": st,
            "delta": cqi - mal,
            "cqi": cqi,
            "mal": mal,
            "era": era_bucket(yr),
            "fmt": fmt_bucket(str(it.get("format_type") or "")),
            "ep_b": _ep_bucket(ep if ep > 0 else 12),
            "is_seq": 1.0 if seq.get("is_sequel") else 0.0,
            "log_mem": math.log10(max(100, int(it.get("members") or 100))),
            "obs": float(obs),
        })

    n = len(rows)
    y = np.array([r["delta"] for r in rows], dtype=float)
    st_counts = Counter(r["studio"] for r in rows if r["studio"] and r["studio"].lower() != "unknown")
    top_studios = [s for s, c in st_counts.most_common(16) if c >= 25]

    eras = ["2000s", "2010s", "2020s"]  # ref = pre2000
    fmts = ["movie", "ova", "ona", "long_running"]  # ref = tv
    ep_bs = ["cour_14_26", "long_27_52", "mega_53plus", "single"]  # ref = cour_1_13

    # Build base design matrix: intercept + era + fmt + is_seq + log_mem_z + obs_c
    cols_base = [np.ones(n)]
    names_base = ["intercept"]
    for e in eras:
        cols_base.append(np.array([1.0 if r["era"] == e else 0.0 for r in rows]))
        names_base.append(f"era_{e}")
    for f in fmts:
        cols_base.append(np.array([1.0 if r["fmt"] == f else 0.0 for r in rows]))
        names_base.append(f"fmt_{f}")
    cols_base.append(np.array([r["is_seq"] for r in rows]))
    names_base.append("is_sequel")
    cols_base.append(zscore(np.array([r["log_mem"] for r in rows])))
    names_base.append("log_members_z")
    obs_arr = np.array([r["obs"] for r in rows])
    cols_base.append(obs_arr - obs_arr.mean())
    names_base.append("obs_count_c")

    # 1. Studio premium: add top-16 studio dummies on top of controls + ep_bs
    cols_st = list(cols_base)
    names_st = list(names_base)
    for eb in ep_bs:
        cols_st.append(np.array([1.0 if r["ep_b"] == eb else 0.0 for r in rows]))
        names_st.append(f"ep_{eb}")
    for st in top_studios:
        cols_st.append(np.array([1.0 if r["studio"] == st else 0.0 for r in rows]))
        names_st.append(f"st::{st}")

    X_st = np.column_stack(cols_st)
    b_st, se_st, r2_st, adj_r2_st = ols_hc3(X_st, y)

    # Cluster bootstrap for both studio and episode length coefficients
    clusters: Dict[str, List[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        clusters[r["fid"]].append(i)
    cl_list = list(clusters.values())
    n_cl = len(cl_list)
    rng = np.random.default_rng(42)

    # Precompute fast OLS projection? 500x cluster bootstrap on ~3838x30 is fast (~0.4s)
    b_iters = 500
    boot_mat = np.empty((b_iters, X_st.shape[1]), dtype=float)
    for bi in range(b_iters):
        pick = rng.integers(0, n_cl, size=n_cl)
        idx = [i for c_i in pick for i in cl_list[c_i]]
        Xb = X_st[idx]
        yb = y[idx]
        try:
            boot_mat[bi] = np.linalg.solve(Xb.T @ Xb + 1e-6 * np.eye(Xb.shape[1]), Xb.T @ yb)
        except np.linalg.LinAlgError:
            boot_mat[bi] = b_st

    idx_map = {nm: i for i, nm in enumerate(names_st)}
    mean_all = float(y.mean())

    studio_results = []
    for st in top_studios:
        k = idx_map[f"st::{st}"]
        sub_y = np.array([r["delta"] for r in rows if r["studio"] == st])
        raw_diff = float(sub_y.mean() - mean_all)
        lo, hi = np.percentile(boot_mat[:, k], [2.5, 97.5])
        z_hc3 = float(b_st[k] / se_st[k]) if se_st[k] > 1e-9 else 0.0
        studio_results.append({
            "studio": st,
            "n": int(len(sub_y)),
            "raw_delta_vs_pool": round(raw_diff, 4),
            "adj_coef": round(float(b_st[k]), 4),
            "hc3_se": round(float(se_st[k]), 4),
            "hc3_p": round(norm_p(z_hc3), 4),
            "cluster_ci95": [round(float(lo), 4), round(float(hi), 4)],
            "survives_controls": bool(lo > 0 or hi < 0),
        })
    studio_results.sort(key=lambda r: r["adj_coef"], reverse=True)

    # 2. Season Length audit (ref = cour_1_13 TV-length)
    ep_labels = {
        "cour_1_13": "1-cour (2–13 ep, ref)",
        "cour_14_26": "2-cour (14–26 ep)",
        "long_27_52": "Long (27–52 ep)",
        "mega_53plus": "Mega (53+ ep)",
        "single": "Single (1 ep / film)",
    }
    ref_mean = float(np.mean([r["delta"] for r in rows if r["ep_b"] == "cour_1_13"]))
    length_results = [{
        "bucket": "cour_1_13",
        "label": ep_labels["cour_1_13"],
        "n": sum(1 for r in rows if r["ep_b"] == "cour_1_13"),
        "raw_diff_vs_1cour": 0.0,
        "adj_coef": 0.0,
        "hc3_p": 1.0,
        "cluster_ci95": [0.0, 0.0],
        "survives_controls": False,
    }]
    for eb in ep_bs:
        k = idx_map[f"ep_{eb}"]
        sub_y = np.array([r["delta"] for r in rows if r["ep_b"] == eb])
        lo, hi = np.percentile(boot_mat[:, k], [2.5, 97.5])
        z_hc3 = float(b_st[k] / se_st[k]) if se_st[k] > 1e-9 else 0.0
        length_results.append({
            "bucket": eb,
            "label": ep_labels[eb],
            "n": int(len(sub_y)),
            "raw_diff_vs_1cour": round(float(sub_y.mean() - ref_mean), 4),
            "adj_coef": round(float(b_st[k]), 4),
            "hc3_p": round(norm_p(z_hc3), 4),
            "cluster_ci95": [round(float(lo), 4), round(float(hi), 4)],
            "survives_controls": bool(lo > 0 or hi < 0),
        })

    # Base model R² for comparison
    _, _, r2_raw, adj_r2_raw = ols_hc3(X_st[:, : len(names_base)], y)
    surv_studios = [s["studio"] for s in studio_results if s["survives_controls"]]
    return {
        "schema": "studio_length_controlled_v1",
        "generated_at": "2027-01-02",
        "n_titles": n,
        "unique_franchises": n_cl,
        "bootstrap_iters": b_iters,
        "target": "delta_cqi_minus_mal",
        "model_fit": {
            "controls_only_r2": round(r2_raw, 4),
            "controls_only_adj_r2": round(adj_r2_raw, 4),
            "full_r2": round(r2_st, 4),
            "full_adj_r2": round(adj_r2_st, 4),
        },
        "studios_surviving_controls": surv_studios,
        "studios": studio_results,
        "season_lengths": length_results,
        "verdict": (
            f"Of {len(studio_results)} major studios (n≥25), {len(surv_studios)} keep a statistically significant "
            f"Honest CQI−MAL premium/discount after era, format, sequel, audience, obs_count, and length controls "
            f"(adj R²={adj_r2_st:.3f})."
        ),
    }
