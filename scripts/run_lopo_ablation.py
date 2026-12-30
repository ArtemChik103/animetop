"""
Leave-One-Platform-Out (LOPO) Ablation Audit for Honest CQI (Anime & Reading Edition).
Measures rank stability (Spearman rho, Kendall tau, RMSE, Top-50/Top-100 churn, mean |delta|)
when dropping each individual scoring platform from the observed cross-platform consensus:
  - Anime (3,835 unique, plus 5/5-platform subset n=861): MAL, AniList, Bangumi, AniDB, Filmarks
  - Reading Edition (1,024 unique, plus 4/4-platform subset): AniList, Shikimori, Bangumi, MangaDex
Uses strictly observed platform z-scores (zero synthetic imputation).
Writes public/data/lopo_ablation_report.json.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
COLL_DIR = PUB / "collections"
OUT = PUB / "lopo_ablation_report.json"

ANIME_PLATFORMS = ["mal", "anilist", "bangumi", "anidb", "filmarks"]
READING_PLATFORMS = ["anilist", "shikimori", "bangumi", "mangadex"]


def _rank_list(vals: List[float]) -> List[float]:
    idx = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[idx[j + 1]] == vals[idx[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[idx[k]] = avg_r
        i = j + 1
    return ranks


def _pearson(a: List[float], b: List[float]) -> float:
    n = len(a)
    if n < 3:
        return 0.0
    ma = sum(a) / n
    mb = sum(b) / n
    num = sum((a[i] - ma) * (b[i] - mb) for i in range(n))
    da = math.sqrt(sum((a[i] - ma) ** 2 for i in range(n)))
    db = math.sqrt(sum((b[i] - mb) ** 2 for i in range(n)))
    return num / (da * db) if (da > 1e-12 and db > 1e-12) else 0.0


def _spearman(a: List[float], b: List[float]) -> float:
    return _pearson(_rank_list(a), _rank_list(b))


def _kendall_tau_b(a: List[float], b: List[float], max_n: int = 900) -> float:
    """Fast O(n^2) Kendall tau-b (uses deterministic evenly spaced subsample when n > max_n)."""
    n = len(a)
    if n < 3:
        return 0.0
    if n > max_n:
        step = n / max_n
        idxs = [int(i * step) for i in range(max_n)]
        a = [a[i] for i in idxs]
        b = [b[i] for i in idxs]
        n = len(a)
    conc = disc = tie_a = tie_b = 0
    for i in range(n):
        ai, bi = a[i], b[i]
        for j in range(i + 1, n):
            da = ai - a[j]
            db = bi - b[j]
            if da == 0 and db == 0:
                continue
            if da == 0:
                tie_a += 1
            elif db == 0:
                tie_b += 1
            elif (da > 0 and db > 0) or (da < 0 and db < 0):
                conc += 1
            else:
                disc += 1
    denom = math.sqrt((conc + disc + tie_a) * (conc + disc + tie_b))
    return (conc - disc) / denom if denom > 1e-12 else 0.0


def _top_k_churn(ids: List[str], full_scores: List[float], lopo_scores: List[float], k: int) -> Optional[float]:
    if len(ids) < k:
        return None
    full_top = {ids[i] for i in sorted(range(len(ids)), key=lambda i: -full_scores[i])[:k]}
    lopo_top = {ids[i] for i in sorted(range(len(ids)), key=lambda i: -lopo_scores[i])[:k]}
    return round(100.0 * (k - len(full_top & lopo_top)) / k, 2)


def _eval_drop(
    rows: List[Tuple[str, Dict[str, float], float]],
    drop_plat: str,
    full_label: str,
) -> Dict[str, Any]:
    """Compare mean z-score consensus with all observed platforms vs dropping `drop_plat`."""
    ids: List[str] = []
    full_z: List[float] = []
    lopo_z: List[float] = []
    affected_n = 0
    affected_abs: List[float] = []

    for tid, zmap, _cqi in rows:
        if not zmap:
            continue
        rem = {p: v for p, v in zmap.items() if p != drop_plat}
        if not rem:
            continue
        f_val = sum(zmap.values()) / len(zmap)
        l_val = sum(rem.values()) / len(rem)
        ids.append(tid)
        full_z.append(f_val)
        lopo_z.append(l_val)
        if drop_plat in zmap:
            affected_n += 1
            affected_abs.append(abs(l_val - f_val))

    if len(ids) < 10:
        return {"dropped_platform": drop_plat, "n_compared": len(ids), "skipped": True}

    diffs = [lopo_z[i] - full_z[i] for i in range(len(ids))]
    rmse = math.sqrt(sum(d * d for d in diffs) / len(diffs))
    mae = sum(abs(d) for d in diffs) / len(diffs)
    max_shift = max(abs(d) for d in diffs)
    return {
        "dropped_platform": drop_plat,
        "corpus": full_label,
        "n_compared": len(ids),
        "n_affected": affected_n,
        "affected_pct": round(100.0 * affected_n / max(1, len(ids)), 1),
        "spearman_rho": round(_spearman(full_z, lopo_z), 5),
        "kendall_tau": round(_kendall_tau_b(full_z, lopo_z), 5),
        "rmse_z": round(rmse, 4),
        "mae_z": round(mae, 4),
        "affected_mae_z": round(statistics.mean(affected_abs), 4) if affected_abs else 0.0,
        "max_abs_shift_z": round(max_shift, 4),
        "top50_churn_pct": _top_k_churn(ids, full_z, lopo_z, 50),
        "top100_churn_pct": _top_k_churn(ids, full_z, lopo_z, 100),
    }


def _eval_west_east_balanced(
    rows: List[Tuple[str, Dict[str, float], float]],
    west_set: set[str],
    east_set: set[str],
    drop_plat: str,
    corpus_label: str,
) -> Dict[str, Any]:
    """LOPO using the exact West/East equal-pillar z-consensus (0.5*z_west + 0.5*z_east when both exist)."""
    def _score(zmap: Dict[str, float]) -> Optional[float]:
        w_vals = [v for p, v in zmap.items() if p in west_set]
        e_vals = [v for p, v in zmap.items() if p in east_set]
        if w_vals and e_vals:
            return 0.5 * (sum(w_vals) / len(w_vals)) + 0.5 * (sum(e_vals) / len(e_vals))
        all_v = w_vals + e_vals
        return (sum(all_v) / len(all_v)) if all_v else None

    ids: List[str] = []
    full_s: List[float] = []
    lopo_s: List[float] = []
    affected_abs: List[float] = []
    for tid, zmap, _cqi in rows:
        rem = {p: v for p, v in zmap.items() if p != drop_plat}
        fs = _score(zmap)
        ls = _score(rem)
        if fs is None or ls is None:
            continue
        ids.append(tid)
        full_s.append(fs)
        lopo_s.append(ls)
        if drop_plat in zmap:
            affected_abs.append(abs(ls - fs))

    diffs = [lopo_s[i] - full_s[i] for i in range(len(ids))]
    rmse = math.sqrt(sum(d * d for d in diffs) / max(1, len(diffs)))
    return {
        "dropped_platform": drop_plat,
        "corpus": corpus_label,
        "n_compared": len(ids),
        "n_affected": len(affected_abs),
        "spearman_rho": round(_spearman(full_s, lopo_s), 5),
        "kendall_tau": round(_kendall_tau_b(full_s, lopo_s), 5),
        "rmse_z": round(rmse, 4),
        "affected_mae_z": round(statistics.mean(affected_abs), 4) if affected_abs else 0.0,
        "top50_churn_pct": _top_k_churn(ids, full_s, lopo_s, 50),
        "top100_churn_pct": _top_k_churn(ids, full_s, lopo_s, 100),
    }


def _load_anime_rows() -> List[Tuple[str, Dict[str, float], float]]:
    by_mal: Dict[str, Tuple[Dict[str, float], float]] = {}
    for p in sorted(COLL_DIR.glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            continue
        for r in data:
            mid = str(r.get("mal_id") or r.get("id") or "")
            if not mid:
                continue
            cult = r.get("cultural") or {}
            raw_z = cult.get("z_scores") or {}
            zmap = {k: float(v) for k, v in raw_z.items() if k in ANIME_PLATFORMS and v is not None}
            cqi = float(r.get("cqi_rank") if r.get("cqi_rank") is not None else (r.get("cqi") or 0.0))
            if mid not in by_mal or len(zmap) > len(by_mal[mid][0]):
                by_mal[mid] = (zmap, cqi)
    return [(mid, zv, cqi) for mid, (zv, cqi) in sorted(by_mal.items())]


def _load_reading_rows() -> List[Tuple[str, Dict[str, float], float]]:
    rd = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))
    out: List[Tuple[str, Dict[str, float], float]] = []
    for r in rd:
        rid = str(r.get("id") or "")
        z_raw = r.get("z_scores") or {}
        zmap = {k: float(v) for k, v in z_raw.items() if k in READING_PLATFORMS and v is not None}
        cqi = float(r.get("cqi_rank") if r.get("cqi_rank") is not None else (r.get("cqi") or 0.0))
        if rid and zmap:
            out.append((rid, zmap, cqi))
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    anime_all = _load_anime_rows()
    anime_5p = [r for r in anime_all if len(r[1]) == 5]
    reading_all = _load_reading_rows()
    reading_3p = [r for r in reading_all if len(r[1]) >= 3]

    west_anime = {"mal", "anilist"}
    east_anime = {"bangumi", "anidb", "filmarks"}

    anime_lopo_all = [_eval_west_east_balanced(anime_all, west_anime, east_anime, p, "anime_all") for p in ANIME_PLATFORMS]
    anime_lopo_5p = [_eval_west_east_balanced(anime_5p, west_anime, east_anime, p, "anime_5of5") for p in ANIME_PLATFORMS]
    reading_lopo_all = [_eval_drop(reading_all, p, "reading_all") for p in READING_PLATFORMS]
    reading_lopo_3p = [_eval_drop(reading_3p, p, "reading_3plus") for p in READING_PLATFORMS]

    most_influential_anime = max(anime_lopo_5p, key=lambda x: x["rmse_z"])
    most_influential_reading = max(reading_lopo_3p, key=lambda x: x["rmse_z"])

    report = {
        "schema": "lopo_ablation_v1",
        "method": "Leave-one-platform-out ablation on strictly observed z-scores (Anime: West/East balanced z-consensus; Reading: equal-weight observed z-consensus).",
        "anime_total_titles": len(anime_all),
        "anime_5of5_subset_n": len(anime_5p),
        "reading_total_titles": len(reading_all),
        "reading_3plus_subset_n": len(reading_3p),
        "anime_lopo_all": anime_lopo_all,
        "anime_lopo_5of5_subset": anime_lopo_5p,
        "reading_lopo_all": reading_lopo_all,
        "reading_lopo_3plus_subset": reading_lopo_3p,
        "summary": {
            "anime_most_influential_5of5": most_influential_anime["dropped_platform"],
            "anime_min_rho_5of5": min(x["spearman_rho"] for x in anime_lopo_5p),
            "anime_max_rmse_z_5of5": most_influential_anime["rmse_z"],
            "reading_most_influential_3plus": most_influential_reading["dropped_platform"],
            "reading_min_rho_3plus": min(x["spearman_rho"] for x in reading_lopo_3p),
            "reading_max_rmse_z_3plus": most_influential_reading["rmse_z"],
        },
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"[OK] LOPO ablation: anime={len(anime_all)} (5/5 n={len(anime_5p)}), reading={len(reading_all)} (3+ n={len(reading_3p)})")
    print("  Anime 5/5 (West/East balanced):")
    for r in anime_lopo_5p:
        print(f"    -{r['dropped_platform']:9s}: rho={r['spearman_rho']:.5f} tau={r['kendall_tau']:.5f} RMSE_z={r['rmse_z']:.4f} top50_churn={r['top50_churn_pct']}%")
    print("  Reading 3+ (equal observed):")
    for r in reading_lopo_3p:
        print(f"    -{r['dropped_platform']:9s}: rho={r['spearman_rho']:.5f} tau={r['kendall_tau']:.5f} RMSE_z={r['rmse_z']:.4f} top50_churn={r['top50_churn_pct']}%")


if __name__ == "__main__":
    main()
