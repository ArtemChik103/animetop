"""Controlled multivariate OLS audit of blind 5D ABSA drivers for East-West gap."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any, Dict, List, Tuple

import numpy as np

from .common import AXES, era_bucket, fmt_bucket, norm_p, ols_hc3, zscore


def build_east_west_absa_controlled(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in catalog:
        cult = it.get("cultural") or {}
        ze, zw = cult.get("z_east"), cult.get("z_west")
        asp = it.get("aspects") or {}
        models = it.get("absa_models") or []
        yr = int(it.get("year") or 0)
        if ze is None or zw is None or len(models) < 2 or yr <= 0:
            continue
        if any(asp.get(a) is None for a in AXES):
            continue
        seq = it.get("sequel_info") or {}
        obs = len(cult.get("observed_platforms") or [])
        fid = str(seq.get("franchise_id") or seq.get("root_title") or it.get("mal_id") or it.get("id"))
        pg = str(it.get("primary_genre") or ((it.get("genres") or ["Other"])[0]))
        rows.append({
            "mal_id": str(it.get("mal_id") or it.get("id")),
            "ew": float(ze) - float(zw),
            "year": yr,
            "era": era_bucket(yr),
            "fmt": fmt_bucket(str(it.get("format_type") or "")),
            "is_seq": 1.0 if seq.get("is_sequel") else 0.0,
            "obs": float(obs),
            "log_mem": math.log10(max(100.0, float(it.get("members") or 1000.0))),
            "genre": pg,
            "franchise": fid,
            **{a: float(asp[a]) for a in AXES},
        })

    n = len(rows)
    y = np.array([r["ew"] for r in rows])
    A_raw = np.column_stack([[r[a] for r in rows] for a in AXES])
    A = np.column_stack([zscore(A_raw[:, j]) for j in range(5)])

    g_counts = Counter(r["genre"] for r in rows)
    top_genres = [g for g, c in g_counts.most_common() if c >= 25 and g != "Action"]
    eras = ["2000s", "2010s", "2020s"]
    fmts = ["movie", "ova", "ona", "long_running"]

    def _build_design(include_controls: bool, include_era_inter: bool) -> Tuple[np.ndarray, List[str]]:
        cols = [np.ones(n)]
        names = ["intercept"]
        for j, a in enumerate(AXES):
            cols.append(A[:, j])
            names.append(a)
        if include_controls:
            for er in eras:
                cols.append(np.array([1.0 if r["era"] == er else 0.0 for r in rows]))
                names.append(f"era_{er}")
            for fm in fmts:
                cols.append(np.array([1.0 if r["fmt"] == fm else 0.0 for r in rows]))
                names.append(f"fmt_{fm}")
            cols.append(np.array([r["is_seq"] for r in rows]))
            names.append("is_sequel")
            cols.append(zscore(np.array([r["obs"] for r in rows])))
            names.append("obs_z")
            cols.append(zscore(np.array([r["log_mem"] for r in rows])))
            names.append("log_members_z")
            for g in top_genres:
                cols.append(np.array([1.0 if r["genre"] == g else 0.0 for r in rows]))
                names.append(f"genre_{g}")
        if include_era_inter:
            is_2020s = np.array([1.0 if r["era"] == "2020s" else 0.0 for r in rows])
            is_2010s = np.array([1.0 if r["era"] == "2010s" else 0.0 for r in rows])
            is_2000s = np.array([1.0 if r["era"] == "2000s" else 0.0 for r in rows])
            if not include_controls:
                cols.extend([is_2000s, is_2010s, is_2020s])
                names.extend(["era_2000s", "era_2010s", "era_2020s"])
            for j, a in enumerate(AXES):
                cols.append(A[:, j] * is_2020s)
                names.append(f"{a}_x_2020s")
                cols.append(A[:, j] * is_2010s)
                names.append(f"{a}_x_2010s")
                cols.append(A[:, j] * is_2000s)
                names.append(f"{a}_x_2000s")
        return np.column_stack(cols), names

    X_raw, nm_raw = _build_design(False, False)
    b_raw, se_raw, r2_raw, ar2_raw = ols_hc3(X_raw, y)

    X_ctrl, nm_ctrl = _build_design(True, False)
    b_ctrl, se_ctrl, r2_ctrl, ar2_ctrl = ols_hc3(X_ctrl, y)

    X_int, nm_int = _build_design(True, True)
    b_int, se_int, r2_int, ar2_int = ols_hc3(X_int, y)

    clusters: Dict[str, List[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        clusters[r["franchise"]].append(i)
    cluster_lists = list(clusters.values())
    rng = np.random.default_rng(42)
    boot_betas = []
    for _ in range(600):
        pick = rng.integers(0, len(cluster_lists), size=len(cluster_lists))
        idx = np.fromiter((ii for c_i in pick for ii in cluster_lists[c_i]), dtype=int)
        Xb = X_int[idx]
        yb = y[idx]
        try:
            bb = np.linalg.solve(Xb.T @ Xb + 1e-6 * np.eye(Xb.shape[1]), Xb.T @ yb)
            boot_betas.append(bb)
        except np.linalg.LinAlgError:
            continue
    boot_arr = np.array(boot_betas)

    idx_2020_map = {a: nm_int.index(f"{a}_x_2020s") for a in AXES}
    perm_p: Dict[str, float] = {}
    perm_iters = 1000
    for a in AXES:
        col_k = idx_2020_map[a]
        keep = [k for k in range(X_int.shape[1]) if k != col_k]
        Xr = X_int[:, keep]
        try:
            xr_inv = np.linalg.inv(Xr.T @ Xr + 1e-6 * np.eye(Xr.shape[1]))
        except np.linalg.LinAlgError:
            xr_inv = np.linalg.pinv(Xr.T @ Xr + 1e-6 * np.eye(Xr.shape[1]))
        res_y = y - Xr @ (xr_inv @ (Xr.T @ y))
        res_x = X_int[:, col_k] - Xr @ (xr_inv @ (Xr.T @ X_int[:, col_k]))
        denom = float(res_x @ res_x)
        obs_stat = abs(float(res_x @ res_y) / max(denom, 1e-9))
        extreme = 0
        for _ in range(perm_iters):
            rp = rng.permutation(res_y)
            st = abs(float(res_x @ rp) / max(denom, 1e-9))
            if st >= obs_stat - 1e-12:
                extreme += 1
        perm_p[a] = round((extreme + 1) / (perm_iters + 1), 4)

    sa_rows = [r for r in rows if r["is_seq"] == 0.0]
    sa_idx = np.array([i for i, r in enumerate(rows) if r["is_seq"] == 0.0])
    X_sa = X_int[sa_idx]
    seq_col = nm_int.index("is_sequel")
    keep_sa = [k for k in range(X_sa.shape[1]) if k != seq_col]
    nm_sa = [nm_int[k] for k in keep_sa]
    b_sa, se_sa, _, ar2_sa = ols_hc3(X_sa[:, keep_sa], y[sa_idx])

    def _pack(names: List[str], b: np.ndarray, se: np.ndarray, keys: List[str]) -> Dict[str, Any]:
        out = {}
        for k in keys:
            if k not in names:
                continue
            i = names.index(k)
            z = float(b[i] / se[i]) if se[i] > 1e-12 else 0.0
            out[k] = {
                "beta": round(float(b[i]), 4),
                "se_hc3": round(float(se[i]), 4),
                "ci95_hc3": [round(float(b[i] - 1.96 * se[i]), 4), round(float(b[i] + 1.96 * se[i]), 4)],
                "p_hc3": round(norm_p(z), 4),
                "sig_95": abs(z) >= 1.96,
            }
        return out

    inter_2020_summary = {}
    for a in AXES:
        k = f"{a}_x_2020s"
        i = nm_int.index(k)
        lo_c, hi_c = np.percentile(boot_arr[:, i], [2.5, 97.5])
        z = float(b_int[i] / se_int[i]) if se_int[i] > 1e-12 else 0.0
        sa_i = nm_sa.index(k)
        sa_z = float(b_sa[sa_i] / se_sa[sa_i]) if se_sa[sa_i] > 1e-12 else 0.0
        inter_2020_summary[a] = {
            "diff_2020s_vs_pre2000": round(float(b_int[i]), 4),
            "se_hc3": round(float(se_int[i]), 4),
            "ci95_hc3": [round(float(b_int[i] - 1.96 * se_int[i]), 4), round(float(b_int[i] + 1.96 * se_int[i]), 4)],
            "ci95_cluster_boot": [round(float(lo_c), 4), round(float(hi_c), 4)],
            "p_hc3": round(norm_p(z), 4),
            "p_perm_freedman_lane": perm_p[a],
            "survives_controls_hc3": abs(z) >= 1.96,
            "survives_cluster_boot": bool(lo_c > 0 or hi_c < 0),
            "standalone_diff": round(float(b_sa[sa_i]), 4),
            "standalone_sig_95": abs(sa_z) >= 1.96,
        }

    era_counts = dict(Counter(r["era"] for r in rows))
    era_effects = _pack(nm_ctrl, b_ctrl, se_ctrl, ["era_2000s", "era_2010s", "era_2020s", "is_sequel", "obs_z", "log_members_z"])

    return {
        "schema": "east_west_absa_controlled_v1",
        "generated_at": "2027-01-02",
        "n": n,
        "unique_franchises": len(clusters),
        "era_counts": era_counts,
        "controls": [
            "era (ref=pre2000)",
            "format_type (ref=tv)",
            "is_sequel",
            "obs_count_z",
            "log10_members_z",
            f"primary_genre ({len(top_genres)} dummies >=25, ref=Action)",
        ],
        "cluster_bootstrap_iters": len(boot_arr),
        "permutation_iters": perm_iters,
        "models": {
            "raw_aspects_only": {"r2": round(r2_raw, 4), "adj_r2": round(ar2_raw, 4), "coef": _pack(nm_raw, b_raw, se_raw, AXES)},
            "controlled_additive": {
                "r2": round(r2_ctrl, 4),
                "adj_r2": round(ar2_ctrl, 4),
                "coef": _pack(nm_ctrl, b_ctrl, se_ctrl, AXES),
                "controls_coef": era_effects,
            },
            "controlled_with_era_interactions": {
                "r2": round(r2_int, 4),
                "adj_r2": round(ar2_int, 4),
                "standalone_n": len(sa_rows),
                "standalone_adj_r2": round(ar2_sa, 4),
            },
        },
        "interaction_2020s_vs_pre2000": inter_2020_summary,
        "verdict": {
            "characters_survives_hc3": inter_2020_summary["characters"]["survives_controls_hc3"],
            "characters_survives_cluster_boot": inter_2020_summary["characters"]["survives_cluster_boot"],
            "characters_perm_p": inter_2020_summary["characters"]["p_perm_freedman_lane"],
            "animation_survives_hc3": inter_2020_summary["animation"]["survives_controls_hc3"],
            "animation_perm_p": inter_2020_summary["animation"]["p_perm_freedman_lane"],
        },
    }
