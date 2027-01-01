"""Reading Edition platform-composition decomposition (Bangumi, Shikimori, MangaDex)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any, Dict, List

import numpy as np

from .common import boot_ci, norm_p, ols_hc3, zscore


def build_reading_platform_composition(reading: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    combo_groups: Dict[str, List[float]] = defaultdict(list)
    cat_missing: Dict[str, Dict[str, int]] = defaultdict(lambda: {"n": 0, "no_bgm": 0, "no_shiki": 0, "no_mdx": 0})

    for rd in reading:
        cqi = float(rd.get("cqi_rank") or rd.get("cqi") or 0.0)
        ref = float(rd.get("ref_score") or 0.0)
        if not (cqi and ref):
            continue
        obs = set(rd.get("observed_platforms") or [])
        cat = str(rd.get("reading_category") or "manga")
        has_bgm = 1.0 if "bangumi" in obs else 0.0
        has_sh = 1.0 if "shikimori" in obs else 0.0
        has_mdx = 1.0 if "mangadex" in obs else 0.0
        combo = "+".join(
            tag for flag, tag in ((has_bgm, "BGM"), (has_sh, "SH"), (has_mdx, "MDX")) if flag > 0
        ) or "AL_ONLY"
        delta = cqi - ref
        combo_groups[combo].append(delta)
        cat_missing[cat]["n"] += 1
        cat_missing[cat]["no_bgm"] += int(has_bgm == 0)
        cat_missing[cat]["no_shiki"] += int(has_sh == 0)
        cat_missing[cat]["no_mdx"] += int(has_mdx == 0)
        rows.append({
            "delta": delta,
            "cqi": cqi,
            "cat": cat,
            "has_bgm": has_bgm,
            "has_sh": has_sh,
            "has_mdx": has_mdx,
            "is_rel": 1.0 if str(rd.get("status") or "").upper() == "RELEASING" else 0.0,
            "log_pop": math.log10(max(10, int(rd.get("popularity") or 10))),
            "yr": int(rd.get("year") or 2015),
        })

    n = len(rows)
    y = np.array([r["delta"] for r in rows], dtype=float)
    cols_base = [np.ones(n)]
    names_base = ["intercept"]
    for c in ("light_novel", "manhwa", "manhua", "web_novel"):
        cols_base.append(np.array([1.0 if r["cat"] == c else 0.0 for r in rows]))
        names_base.append(f"cat_{c}")
    cols_base.append(np.array([r["is_rel"] for r in rows]))
    names_base.append("is_releasing")
    cols_base.append(zscore(np.array([r["log_pop"] for r in rows])))
    names_base.append("log_pop_z")
    cols_base.append(zscore(np.array([float(r["yr"]) for r in rows])))
    names_base.append("year_z")

    _, _, _, adj_r2_base = ols_hc3(np.column_stack(cols_base), y)

    cols_full = list(cols_base) + [
        np.array([r["has_bgm"] for r in rows]),
        np.array([r["has_sh"] for r in rows]),
        np.array([r["has_mdx"] for r in rows]),
    ]
    names_full = list(names_base) + ["has_bangumi", "has_shikimori", "has_mangadex"]
    beta, se, _, adj_r2_full = ols_hc3(np.column_stack(cols_full), y)
    idx_map = {nm: i for i, nm in enumerate(names_full)}

    plat_effects = {}
    for pk in ("has_bangumi", "has_shikimori", "has_mangadex"):
        k = idx_map[pk]
        z = float(beta[k] / se[k]) if se[k] > 1e-9 else 0.0
        plat_effects[pk] = {
            "coef": round(float(beta[k]), 4),
            "hc3_se": round(float(se[k]), 4),
            "p": round(norm_p(z), 4),
            "sig": bool(norm_p(z) < 0.05),
        }

    # Check manhwa & manhua coefficient shift before vs after platform controls
    b_base, _, _, _ = ols_hc3(np.column_stack(cols_base), y)
    cat_shift = {}
    for c in ("manhwa", "manhua", "light_novel", "web_novel"):
        k = names_base.index(f"cat_{c}")
        cat_shift[c] = {
            "before_platform_controls": round(float(b_base[k]), 4),
            "after_platform_controls": round(float(beta[k]), 4),
            "delta_attenuation": round(float(beta[k] - b_base[k]), 4),
        }

    by_combo = []
    for combo, vals in sorted(combo_groups.items(), key=lambda kv: -len(kv[1])):
        arr = np.array(vals, dtype=float)
        by_combo.append({
            "combo": combo,
            "n": len(vals),
            "mean_delta": round(float(arr.mean()), 4),
            "ci95_delta": boot_ci(arr, iters=1200) if len(arr) >= 5 else [round(float(arr.mean()), 4)] * 2,
        })

    return {
        "schema": "reading_platform_composition_v1",
        "generated_at": "2027-01-02",
        "n_titles": n,
        "by_category_missing": dict(cat_missing),
        "model_fit": {
            "no_platform_adj_r2": round(adj_r2_base, 4),
            "with_platform_adj_r2": round(adj_r2_full, 4),
            "adj_r2_gain": round(adj_r2_full - adj_r2_base, 4),
        },
        "platform_presence_hc3": plat_effects,
        "category_coef_check": cat_shift,
        "by_combo": by_combo,
        "category_counts": dict(Counter(r["cat"] for r in rows)),
        "verdict": (
            f"In Reading Edition (n={n}), Bangumi presence shifts CQI−ref by {plat_effects['has_bangumi']['coef']:+.3f} "
            f"(p={plat_effects['has_bangumi']['p']}), Shikimori by {plat_effects['has_shikimori']['coef']:+.3f}, "
            f"MangaDex by {plat_effects['has_mangadex']['coef']:+.3f} (adj R² {adj_r2_base:.3f} → {adj_r2_full:.3f})."
        ),
    }
