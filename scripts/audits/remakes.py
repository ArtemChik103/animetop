"""Paired Remake / Reboot comparison audit (Remake minus Original on East, West, MAL, CQI)."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats

from .common import boot_ci

# Verified MAL ID pairs directly checked against public/data/catalog_index.json
REMAKE_PAIRS: List[Tuple[str, str, str]] = [
    ("Fullmetal Alchemist", "121", "5114"),
    ("Hunter x Hunter", "136", "11061"),
    ("Fruits Basket", "120", "38680"),
    ("Spice and Wolf", "2966", "51122"),
    ("Rurouni Kenshin", "45", "50613"),
    ("Ranma ½", "210", "59145"),
    ("Legend of the Galactic Heroes", "820", "31433"),
    ("Trigun", "6", "52093"),
    ("Dororo", "5760", "37520"),
    ("Kanon", "144", "1530"),
    ("Hellsing", "270", "777"),
    ("Evangelion (TV vs 1.0)", "30", "2759"),
    ("Kino's Journey", "486", "35079"),
    ("Dragon Quest: Dai", "2229", "40906"),
    ("Devilman", "2252", "35120"),
    ("Berserk (97 vs Memorial)", "33", "52976"),
]


def build_remake_comparison_audit(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_id = {str(it.get("mal_id") or it.get("id")): it for it in catalog}
    pairs_out: List[Dict[str, Any]] = []

    for label, id_orig, id_rem in REMAKE_PAIRS:
        orig = by_id.get(id_orig)
        rem = by_id.get(id_rem)
        if not orig or not rem:
            continue
        co, cr = orig.get("cultural") or {}, rem.get("cultural") or {}
        d_cqi = float(rem.get("cqi_rank") or 0.0) - float(orig.get("cqi_rank") or 0.0)
        d_mal = float(rem.get("mal_score") or 0.0) - float(orig.get("mal_score") or 0.0)
        d_ze = (float(cr["z_east"]) - float(co["z_east"])) if (cr.get("z_east") is not None and co.get("z_east") is not None) else None
        d_zw = (float(cr["z_west"]) - float(co["z_west"])) if (cr.get("z_west") is not None and co.get("z_west") is not None) else None
        d_ew = (d_ze - d_zw) if (d_ze is not None and d_zw is not None) else None
        d_bgm = (float(cr["bangumi"]) - float(co["bangumi"])) if (cr.get("bangumi") is not None and co.get("bangumi") is not None) else None

        pairs_out.append({
            "franchise": label,
            "orig_id": id_orig,
            "remake_id": id_rem,
            "orig_title": str(orig.get("en") or ""),
            "remake_title": str(rem.get("en") or ""),
            "orig_year": orig.get("year"),
            "remake_year": rem.get("year"),
            "year_gap": (int(rem.get("year") or 0) - int(orig.get("year") or 0)),
            "orig_cqi": round(float(orig.get("cqi_rank") or 0.0), 3),
            "remake_cqi": round(float(rem.get("cqi_rank") or 0.0), 3),
            "d_cqi": round(d_cqi, 3),
            "orig_mal": round(float(orig.get("mal_score") or 0.0), 2),
            "remake_mal": round(float(rem.get("mal_score") or 0.0), 2),
            "d_mal": round(d_mal, 2),
            "d_z_east": round(d_ze, 3) if d_ze is not None else None,
            "d_z_west": round(d_zw, 3) if d_zw is not None else None,
            "d_ew_gap": round(d_ew, 3) if d_ew is not None else None,
            "d_bangumi": round(d_bgm, 2) if d_bgm is not None else None,
            "remake_wins_cqi": d_cqi > 0,
            "remake_wins_mal": d_mal > 0,
        })

    arr_cqi = np.array([p["d_cqi"] for p in pairs_out])
    arr_mal = np.array([p["d_mal"] for p in pairs_out])
    arr_ew = np.array([p["d_ew_gap"] for p in pairs_out if p["d_ew_gap"] is not None])
    arr_ze = np.array([p["d_z_east"] for p in pairs_out if p["d_z_east"] is not None])
    arr_zw = np.array([p["d_z_west"] for p in pairs_out if p["d_z_west"] is not None])
    arr_bgm = np.array([p["d_bangumi"] for p in pairs_out if p["d_bangumi"] is not None])

    return {
        "schema": "remake_comparison_audit_v1",
        "generated_at": "2027-01-02",
        "n_pairs": len(pairs_out),
        "summary": {
            "mean_d_cqi": round(float(arr_cqi.mean()), 4),
            "ci95_d_cqi": boot_ci(arr_cqi),
            "mean_d_mal": round(float(arr_mal.mean()), 4),
            "ci95_d_mal": boot_ci(arr_mal),
            "mean_d_z_east": round(float(arr_ze.mean()), 4),
            "ci95_d_z_east": boot_ci(arr_ze),
            "mean_d_z_west": round(float(arr_zw.mean()), 4),
            "ci95_d_z_west": boot_ci(arr_zw),
            "mean_d_ew_gap": round(float(arr_ew.mean()), 4),
            "ci95_d_ew_gap": boot_ci(arr_ew),
            "mean_d_bangumi": round(float(arr_bgm.mean()), 4) if len(arr_bgm) else None,
            "remake_win_rate_cqi_pct": round(100.0 * sum(1 for p in pairs_out if p["remake_wins_cqi"]) / max(1, len(pairs_out)), 1),
            "remake_win_rate_mal_pct": round(100.0 * sum(1 for p in pairs_out if p["remake_wins_mal"]) / max(1, len(pairs_out)), 1),
            "wilcoxon_p_ew_gap": round(float(stats.wilcoxon(arr_ew).pvalue), 4) if len(arr_ew) >= 6 else None,
        },
        "pairs": sorted(pairs_out, key=lambda r: r["d_cqi"], reverse=True),
    }
