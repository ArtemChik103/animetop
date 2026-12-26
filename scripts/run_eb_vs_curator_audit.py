"""
Promotion Stress-Test Audit: Should East-blind 2D EB-Shrink (eb_2d_log_neff, k=16)
replace flat rev_adj in Honest CQI Curator default formula (v2.0 candidate)?

Evaluates strictly on public/data/catalog_index.json across 5 criteria:
  1. Eastern Holdout Spearman rho (2000x paired bootstrap delta vs Curator flat)
  2. Top-100 stability (rank churn, Jaccard overlap, displaced & promoted titles)
  3. Niche masterpiece preservation (count of <200K member gems in Top-100)
  4. 5-year survival / classic era correlation (<=2021 releases, East holdout)
  5. Per-era consistency (pre-2010, 2010s, 2020-2024, 2025-2026)

Writes data/eb_vs_curator_report.json and public/data/eb_vs_curator_report.json.
"""

from __future__ import annotations

import concurrent.futures
import json
import math
import os
import sys
from typing import Any, Dict, List

import numpy as np
from scipy.stats import rankdata as _scipy_rankdata

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "eb_vs_curator_report.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "eb_vs_curator_report.json")


def _rankdata(arr: np.ndarray) -> np.ndarray:
    return np.asarray(_scipy_rankdata(arr), dtype=float)


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 8:
        return 0.0
    rx, ry = _rankdata(x), _rankdata(y)
    rx -= rx.mean()
    ry -= ry.mean()
    den = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    return float((rx * ry).sum() / den) if den > 1e-12 else 0.0


def _eb_weight(item: Dict[str, Any], k: float = 16.0) -> float:
    seq = item.get("sequel_info") or {}
    m = max(1000.0, float(seq.get("members_root") or item.get("members") or 0.0))
    m_fac = max(0.0, min(1.0, (math.log10(m) - 4.0) / 1.6))
    tl = item.get("rating_timeline") or []
    tl_cnt = sum(float(pt.get("count") or 0) for pt in tl if isinstance(pt, dict))
    n_raw = float(item.get("n_revs") or tl_cnt or 0.0)
    n_eff = n_raw if n_raw > 0 else (12.0 if item.get("why_loved") else 1.5)
    return m_fac * (n_eff / (n_eff + k))


def _east_target(item: Dict[str, Any], east_stats: Dict[str, tuple[float, float]]) -> float | None:
    cult = item.get("cultural") or {}
    zs: List[float] = []
    for pk in ("bangumi", "anidb", "filmarks"):
        sc = float(cult.get(pk) or 0.0)
        if sc > 0 and pk in east_stats:
            mu, sd = east_stats[pk]
            zs.append((sc - mu) / sd)
    return sum(zs) / len(zs) if zs else None


def _bootstrap_delta(base: np.ndarray, cand: np.ndarray, tgt: np.ndarray, n_boot: int = 2000) -> Dict[str, Any]:
    n = len(tgt)
    rb = _spearman(base, tgt)
    rc = _spearman(cand, tgt)
    rng = np.random.default_rng(42)
    deltas = np.empty(n_boot, dtype=float)
    chunk = 250
    for start in range(0, n_boot, chunk):
        end = min(n_boot, start + chunk)
        idx = rng.integers(0, n, size=(end - start, n))
        rk_t = _scipy_rankdata(tgt[idx], axis=1)
        rk_t -= rk_t.mean(axis=1, keepdims=True)
        nt = np.sum(rk_t * rk_t, axis=1)
        rk_c = _scipy_rankdata(cand[idx], axis=1)
        rk_c -= rk_c.mean(axis=1, keepdims=True)
        rk_b = _scipy_rankdata(base[idx], axis=1)
        rk_b -= rk_b.mean(axis=1, keepdims=True)
        dc = np.sqrt(np.sum(rk_c * rk_c, axis=1) * nt)
        db = np.sqrt(np.sum(rk_b * rk_b, axis=1) * nt)
        rho_c = np.where((nt > 1e-12) & (dc > 1e-12), np.sum(rk_c * rk_t, axis=1) / np.where(dc > 1e-12, dc, 1.0), 0.0)
        rho_b = np.where((nt > 1e-12) & (db > 1e-12), np.sum(rk_b * rk_t, axis=1) / np.where(db > 1e-12, db, 1.0), 0.0)
        deltas[start:end] = np.where(nt > 1e-12, rho_c - rho_b, 0.0)
    deltas.sort()
    lo = float(deltas[int(0.025 * n_boot)])
    hi = float(deltas[int(0.975 * n_boot)])
    return {
        "n": n,
        "rho_curator": round(rb, 4),
        "rho_eb": round(rc, 4),
        "delta_rho": round(rc - rb, 4),
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
        "p_gt_zero": round(float(np.mean(deltas > 0)), 4),
        "sig95": lo > 0,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))

    # Compute global East platform mean/std solely for holdout evaluation
    east_stats: Dict[str, tuple[float, float]] = {}
    for pk in ("bangumi", "anidb", "filmarks"):
        vals = []
        for it in catalog:
            cult = it.get("cultural") or {}
            sc = float(cult.get(pk) or 0.0)
            if sc > 0:
                vals.append(sc)
        if len(vals) >= 20:
            arr = np.array(vals, dtype=float)
            east_stats[pk] = (float(arr.mean()), max(0.2, float(arr.std())))

    # Score every item with:
    # (a) FULL production cqi_rank vs EB-adjusted cqi_rank (for Top-100 churn & niche preservation)
    # (b) STRICTLY East-blind proxy: 0.5*(MAL+AL)+rev_adj vs 0.5*(MAL+AL)+w_eb*rev_adj (ZERO East leakage!)
    scored: List[Dict[str, Any]] = []
    for it in catalog:
        cur_raw = it.get("cqi_rank")
        cqi_cur = float(cur_raw) if cur_raw is not None else float(it.get("cqi") or 0.0)
        rev_adj = float(it.get("rev_adj") or 0.0)
        w_eb = _eb_weight(it, k=16.0)
        cqi_eb = max(1.0, min(10.0, cqi_cur + (w_eb - 1.0) * rev_adj))
        cult = it.get("cultural") or {}
        mal_sc = float(it.get("mal_score") or cult.get("mal") or 0.0)
        al_sc = float(cult.get("anilist") or 0.0)
        west_base = 0.5 * (mal_sc + al_sc) if (mal_sc > 0 and al_sc > 0) else (mal_sc or al_sc)
        blind_flat = west_base + rev_adj
        blind_eb = west_base + w_eb * rev_adj
        seq = it.get("sequel_info") or {}
        mem_root = float(seq.get("members_root") or it.get("members") or 0.0)
        yr = int(it.get("release_year") or it.get("year") or 0) if str(it.get("release_year") or it.get("year") or "").isdigit() else 0
        et = _east_target(it, east_stats)
        scored.append({
            "id": str(it.get("mal_id") or it.get("id")),
            "en": str(it.get("en") or ""),
            "year": yr,
            "members_root": mem_root,
            "w_eb": round(w_eb, 3),
            "rev_adj": round(rev_adj, 3),
            "cqi_cur": round(cqi_cur, 4),
            "cqi_eb": round(cqi_eb, 4),
            "blind_flat": round(blind_flat, 4),
            "blind_eb": round(blind_eb, 4),
            "shift": round(cqi_eb - cqi_cur, 4),
            "east_z": et,
            "conf": str(it.get("confidence_tier") or "low"),
        })

    # 1. Top-100 stability & niche preservation
    top_cur = sorted(scored, key=lambda x: -x["cqi_cur"])[:100]
    top_eb = sorted(scored, key=lambda x: -x["cqi_eb"])[:100]
    ids_cur = {x["id"] for x in top_cur}
    ids_eb = {x["id"] for x in top_eb}
    inter = ids_cur & ids_eb
    jaccard = round(len(inter) / max(1, len(ids_cur | ids_eb)), 4)
    niche_cur = sum(1 for x in top_cur if 0 < x["members_root"] < 200_000)
    niche_eb = sum(1 for x in top_eb if 0 < x["members_root"] < 200_000)

    rank_cur = {x["id"]: i + 1 for i, x in enumerate(sorted(scored, key=lambda r: -r["cqi_cur"]))}
    rank_eb = {x["id"]: i + 1 for i, x in enumerate(sorted(scored, key=lambda r: -r["cqi_eb"]))}
    mean_abs_shift_top100 = round(sum(abs(rank_eb[x["id"]] - rank_cur[x["id"]]) for x in top_cur) / 100.0, 2)
    promoted = [
        {"en": x["en"], "rank_cur": rank_cur[x["id"]], "rank_eb": rank_eb[x["id"]], "shift": x["shift"], "w_eb": x["w_eb"]}
        for x in top_eb if x["id"] not in ids_cur
    ][:8]
    displaced = [
        {"en": x["en"], "rank_cur": rank_cur[x["id"]], "rank_eb": rank_eb[x["id"]], "shift": x["shift"], "w_eb": x["w_eb"]}
        for x in top_cur if x["id"] not in ids_eb
    ][:8]

    # 2. Strictly East-blind holdout correlation (zero Eastern leakage into West+Rev proxy!)
    def _eval_slice(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        sub = [r for r in rows if r["east_z"] is not None]
        if len(sub) < 20:
            return {"n": len(sub), "skipped": True}
        return _bootstrap_delta(
            np.array([r["blind_flat"] for r in sub], dtype=float),
            np.array([r["blind_eb"] for r in sub], dtype=float),
            np.array([r["east_z"] for r in sub], dtype=float),
            n_boot=2000,
        )

    slice_inputs: Dict[str, List[Dict[str, Any]]] = {
        "overall": scored,
        "survival_5y": [r for r in scored if 0 < r["year"] <= 2021],
        "pre_2010": [r for r in scored if 0 < r["year"] < 2010],
        "era_2010s": [r for r in scored if 2010 <= r["year"] <= 2019],
        "era_2020_2024": [r for r in scored if 2020 <= r["year"] <= 2024],
        "era_2025_2026": [r for r in scored if r["year"] >= 2025],
        "high": [r for r in scored if r["conf"] == "high"],
        "medium": [r for r in scored if r["conf"] == "medium"],
        "low": [r for r in scored if r["conf"] == "low"],
    }
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(slice_inputs), os.cpu_count() or 4)) as pool:
        futs = {k: pool.submit(_eval_slice, v) for k, v in slice_inputs.items()}
        sr = {k: f.result() for k, f in futs.items()}
    overall = sr["overall"]
    survival_5y = sr["survival_5y"]
    eras = {k: sr[k] for k in ("pre_2010", "era_2010s", "era_2020_2024", "era_2025_2026")}
    by_conf = {c: sr[c] for c in ("high", "medium", "low")}

    # Honest promotion verdict
    promotes = bool(
        overall.get("delta_rho", 0) > 0
        and overall.get("p_gt_zero", 0) >= 0.95
        and survival_5y.get("delta_rho", 0) >= -0.002
        and niche_eb >= niche_cur - 3
    )
    verdict = (
        "PROMOTE_TO_DEFAULT_V2: EB-Shrink improves Eastern holdout significantly while preserving Top-100 stability and niche gems."
        if promotes
        else "KEEP_OPTIONAL_PRESET: EB-Shrink shows mixed/modest shift on full CQI pipeline — keep as optional toolbar lens until further validation."
    )

    report: Dict[str, Any] = {
        "total_titles": len(scored),
        "eb_k": 16.0,
        "overall_holdout": overall,
        "survival_5yr_le2021": survival_5y,
        "by_era": eras,
        "by_confidence": by_conf,
        "top100_stability": {
            "overlap_count": len(inter),
            "jaccard": jaccard,
            "mean_abs_rank_shift": mean_abs_shift_top100,
            "niche_gems_lt200k_curator": niche_cur,
            "niche_gems_lt200k_eb": niche_eb,
            "promoted": promoted,
            "displaced": displaced,
        },
        "recommend_promote_v2": promotes,
        "verdict": verdict,
    }
    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(
        f"[OK] EB vs Curator audit (N={len(scored)}): Δρ={overall.get('delta_rho'):+.4f} "
        f"(P={overall.get('p_gt_zero')}), Top-100 overlap={len(inter)}/100, "
        f"niche={niche_cur}->{niche_eb}, recommend={promotes}"
    )


if __name__ == "__main__":
    main()
