"""Platform composition & missingness decomposition audit (Bangumi vs Filmarks vs AniDB)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any, Dict, List

import numpy as np

from .common import boot_ci, era_bucket, fmt_bucket, norm_p, ols_hc3, zscore


def build_platform_composition_audit(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    combo_groups: Dict[str, List[float]] = defaultdict(list)
    combo_eras: Dict[str, Counter[str]] = defaultdict(Counter)

    for it in catalog:
        cqi = float(it.get("cqi_rank") or it.get("cqi") or 0.0)
        mal = float(it.get("mal_score") or 0.0)
        yr = int(it.get("year") or 0)
        if not (cqi and mal and yr > 0):
            continue
        cult = it.get("cultural") or {}
        obs = sorted(set(cult.get("observed_platforms") or []))
        has_bgm = 1.0 if "bangumi" in obs else 0.0
        has_fm = 1.0 if "filmarks" in obs else 0.0
        has_adb = 1.0 if "anidb" in obs else 0.0
        has_al = 1.0 if "anilist" in obs else 0.0
        era = era_bucket(yr)
        combo = "+".join(
            tag for flag, tag in ((has_bgm, "BGM"), (has_fm, "FM"), (has_adb, "ADB")) if flag > 0
        ) or "WEST_ONLY"
        delta = cqi - mal
        combo_groups[combo].append(delta)
        combo_eras[combo][era] += 1
        seq = it.get("sequel_info") or {}
        rows.append({
            "delta": delta,
            "has_bgm": has_bgm,
            "has_fm": has_fm,
            "has_adb": has_adb,
            "has_al": has_al,
            "era": era,
            "fmt": fmt_bucket(str(it.get("format_type") or "")),
            "is_seq": 1.0 if seq.get("is_sequel") else 0.0,
            "log_mem": math.log10(max(100, int(it.get("members") or 100))),
            "combo": combo,
        })

    n = len(rows)
    y = np.array([r["delta"] for r in rows], dtype=float)

    by_combo = []
    for combo, vals in sorted(combo_groups.items(), key=lambda kv: -len(kv[1])):
        arr = np.array(vals, dtype=float)
        by_combo.append({
            "eastern_combo": combo,
            "n": len(vals),
            "mean_delta": round(float(arr.mean()), 4),
            "ci95_delta": boot_ci(arr, iters=1500) if len(arr) >= 5 else [round(float(arr.mean()), 4)] * 2,
            "top_era": combo_eras[combo].most_common(1)[0][0],
            "era_mix": dict(combo_eras[combo]),
        })

    # OLS HC3: delta ~ era + fmt + is_seq + log_mem_z + has_bgm + has_fm + has_adb
    cols_base = [np.ones(n)]
    names_base = ["intercept"]
    for e in ("2000s", "2010s", "2020s"):
        cols_base.append(np.array([1.0 if r["era"] == e else 0.0 for r in rows]))
        names_base.append(f"era_{e}")
    for f in ("movie", "ova", "ona", "long_running"):
        cols_base.append(np.array([1.0 if r["fmt"] == f else 0.0 for r in rows]))
        names_base.append(f"fmt_{f}")
    cols_base.append(np.array([r["is_seq"] for r in rows]))
    names_base.append("is_sequel")
    cols_base.append(zscore(np.array([r["log_mem"] for r in rows])))
    names_base.append("log_members_z")

    _, _, r2_base, adj_r2_base = ols_hc3(np.column_stack(cols_base), y)

    cols_full = list(cols_base) + [
        np.array([r["has_bgm"] for r in rows]),
        np.array([r["has_fm"] for r in rows]),
        np.array([r["has_adb"] for r in rows]),
    ]
    names_full = list(names_base) + ["has_bangumi", "has_filmarks", "has_anidb"]
    beta, se, r2_full, adj_r2_full = ols_hc3(np.column_stack(cols_full), y)

    idx_map = {nm: i for i, nm in enumerate(names_full)}
    plat_effects = {}
    for pk in ("has_bangumi", "has_filmarks", "has_anidb"):
        k = idx_map[pk]
        z = float(beta[k] / se[k]) if se[k] > 1e-9 else 0.0
        plat_effects[pk] = {
            "coef": round(float(beta[k]), 4),
            "hc3_se": round(float(se[k]), 4),
            "p": round(norm_p(z), 4),
            "sig": bool(norm_p(z) < 0.05),
        }

    # Check how much of the era_2020s (vs pre2000) coefficient changes once platform presence is controlled
    b_no_plat, se_no_plat, _, _ = ols_hc3(np.column_stack(cols_base), y)
    i20 = names_base.index("era_2020s")
    era_2020s_shift = {
        "before_platform_controls": round(float(b_no_plat[i20]), 4),
        "after_platform_controls": round(float(beta[i20]), 4),
        "delta_attenuation": round(float(beta[i20] - b_no_plat[i20]), 4),
        "se_after": round(float(se[i20]), 4),
    }

    return {
        "schema": "platform_composition_audit_v1",
        "generated_at": "2027-01-02",
        "n_titles": n,
        "missing_counts": {
            "bangumi": sum(1 for r in rows if r["has_bgm"] == 0),
            "filmarks": sum(1 for r in rows if r["has_fm"] == 0),
            "anidb": sum(1 for r in rows if r["has_adb"] == 0),
        },
        "model_fit": {
            "no_platform_adj_r2": round(adj_r2_base, 4),
            "with_platform_adj_r2": round(adj_r2_full, 4),
            "adj_r2_gain": round(adj_r2_full - adj_r2_base, 4),
        },
        "platform_presence_hc3": plat_effects,
        "era_2020s_vs_pre2000_check": era_2020s_shift,
        "by_eastern_combo": by_combo,
        "verdict": (
            f"Controlling for era, format, sequel, and audience, Bangumi presence shifts CQI−MAL by "
            f"{plat_effects['has_bangumi']['coef']:+.3f} (p={plat_effects['has_bangumi']['p']}), "
            f"Filmarks by {plat_effects['has_filmarks']['coef']:+.3f}, and AniDB by "
            f"{plat_effects['has_anidb']['coef']:+.3f}. Adding platform flags moves adj R² "
            f"{adj_r2_base:.3f} → {adj_r2_full:.3f}; era_2020s−pre2000 moves "
            f"{era_2020s_shift['before_platform_controls']:+.3f} → {era_2020s_shift['after_platform_controls']:+.3f}."
        ),
    }
