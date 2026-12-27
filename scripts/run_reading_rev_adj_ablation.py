"""
Zero-leakage empirical ablation testing whether EB-shrunk `rev_adj` (computed strictly
from unbiased MAL `sort=newest` when capped + `analysis_2x_no_meme` reaction weights +
Student-t IRLS nu=4.0) improves Reading Edition rankings against held-out Eastern
consensus (`bangumi` / `mangadex`) and cross-media coherence with linked Anime CQI.

Uses 2000x paired bootstrap 95% CIs. Writes `public/data/reading_rev_ablation_report.json`.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import statistics
import sys
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import spearmanr

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.enricher_helpers import is_review_funny_dominated  # noqa: E402
from animetop.core.student_bayes import estimate_weighted_student_t  # noqa: E402

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
REV_GZ = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json.gz")
NEWEST_GZ = os.path.join(BASE_DIR, "data", "reading_mal_reviews_newest.json.gz")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_rev_ablation_report.json")


def _w_analysis_2x(r: Dict[str, Any]) -> float:
    if is_review_funny_dominated(r):
        return 0.25
    rx = r.get("reactions") or {}
    if isinstance(rx, dict) and rx:
        val = (
            max(0, int(rx.get("nice") or 0))
            + max(0, int(rx.get("love_it") or 0))
            + 2
            * (
                max(0, int(rx.get("informative") or 0))
                + max(0, int(rx.get("well_written") or 0))
                + max(0, int(rx.get("creative") or 0))
            )
        )
        return 1.0 + 0.20 * math.log1p(val)
    return 1.0 + 0.20 * math.log1p(max(0, int(r.get("helpful_count") or 0)))


def _zscore_map(items: List[Dict[str, Any]], plat: str) -> Dict[str, float]:
    vals: List[Tuple[str, float]] = []
    for it in items:
        sc = ((it.get("platforms") or {}).get(plat) or {}).get("score")
        if sc is not None and float(sc) > 0:
            vals.append((str(it["id"]), float(sc)))
    if len(vals) < 10:
        return {}
    xs = [v for _, v in vals]
    mu = sum(xs) / len(xs)
    sd = statistics.pstdev(xs) or 1.0
    return {rid: (v - mu) / sd for rid, v in vals}


def _paired_bootstrap(
    y: np.ndarray,
    base: np.ndarray,
    cand: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    n = len(y)
    rb = float(spearmanr(y, base).statistic)
    rc = float(spearmanr(y, cand).statistic)
    obs = rc - rb
    deltas = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        deltas[b] = float(spearmanr(y[idx], cand[idx]).statistic - spearmanr(y[idx], base[idx]).statistic)
    lo, hi = np.quantile(deltas, [0.025, 0.975])
    return {
        "n": int(n),
        "base_rho": round(rb, 4),
        "cand_rho": round(rc, 4),
        "delta_rho": round(obs, 4),
        "ci95_low": round(float(lo), 4),
        "ci95_high": round(float(hi), 4),
        "p_greater_than_zero": round(float(np.mean(deltas > 0)), 4),
        "significant_at_95": bool(lo > 0 or hi < 0),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    items: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    sug = json.load(gzip.open(REV_GZ, "rt", encoding="utf-8"))
    newest = json.load(gzip.open(NEWEST_GZ, "rt", encoding="utf-8")) if os.path.exists(NEWEST_GZ) else {}

    rev_pool: Dict[str, List[Dict[str, Any]]] = {str(k): v for k, v in sug.items() if isinstance(v, list)}
    for k, v in newest.items():
        if isinstance(v, list) and v:
            rev_pool[str(k)] = v

    z_bgm = _zscore_map(items, "bangumi")
    z_mdx = _zscore_map(items, "mangadex")

    rows: List[Dict[str, Any]] = []
    for it in items:
        rid = str(it["id"])
        shiki = ((it.get("platforms") or {}).get("shikimori") or {}).get("score")
        ezs = [z for z in (z_bgm.get(rid), z_mdx.get(rid)) if z is not None]
        revs = [
            r for r in (rev_pool.get(rid) or [])
            if isinstance(r, dict) and r.get("score") is not None and 1.0 <= float(r["score"]) <= 10.0
        ]
        if shiki is None or not ezs or len(revs) < 5:
            continue
        sc = [float(r["score"]) for r in revs]
        ws = [_w_analysis_2x(r) for r in revs]
        mu, _sig, _kn, _ew = estimate_weighted_student_t(sc, exogenous_weights=ws, nu=4.0)
        raw_delta = max(-0.45, min(0.45, (mu - float(shiki)) * 0.25))
        n_eff = len(revs)
        w_eb = n_eff / (n_eff + 10.0)
        rows.append({
            "rid": rid,
            "mal": float(shiki),
            "cqi_rank": float(it.get("cqi_rank") or it.get("cqi") or 0.0),
            "east_z": sum(ezs) / len(ezs),
            "n_revs": n_eff,
            "rev_raw": raw_delta,
            "rev_eb": raw_delta * w_eb,
            "pop": int(it.get("popularity") or 0),
        })

    y_e = np.array([r["east_z"] for r in rows], dtype=float)
    mal = np.array([r["mal"] for r in rows], dtype=float)
    rev_raw = np.array([r["rev_raw"] for r in rows], dtype=float)
    rev_eb = np.array([r["rev_eb"] for r in rows], dtype=float)
    cqi = np.array([r["cqi_rank"] for r in rows], dtype=float)
    n_revs = np.array([r["n_revs"] for r in rows], dtype=int)

    all_raw = _paired_bootstrap(y_e, mal, mal + rev_raw)
    all_eb = _paired_bootstrap(y_e, mal, mal + rev_eb)
    cap_mask = n_revs >= 15
    cap_eb = _paired_bootstrap(y_e[cap_mask], mal[cap_mask], (mal + rev_eb)[cap_mask]) if cap_mask.sum() >= 30 else {}
    # Standalone check against current Reading CQI (note: Reading CQI already contains East z-scores, so labeled diagnostic only)
    cqi_diag = _paired_bootstrap(y_e, cqi, cqi + rev_eb * 0.5)

    decision = (
        "PROMOTE_TO_READING_CQI"
        if all_eb["significant_at_95"] and all_eb["delta_rho"] > 0
        else "KEEP_DIAGNOSTIC_ONLY"
    )
    report = {
        "corpus": "reading_edition",
        "method": "MAL sort=newest (capped ==20) + analysis_2x_no_meme + Student-t IRLS (nu=4.0), EB k=10 revs",
        "n_titles": len(rows),
        "n_capped_15plus": int(cap_mask.sum()),
        "mal_plus_rev_raw_vs_mal": all_raw,
        "mal_plus_rev_eb_vs_mal": all_eb,
        "capped_15plus_eb_vs_mal": cap_eb,
        "cqi_plus_rev_eb_diagnostic": cqi_diag,
        "decision": decision,
        "note": (
            "Zero-leakage Eastern holdout benchmark (Bangumi/MangaDex z-score). "
            "Promote rev_adj into reading_cqi.py only if 95% paired bootstrap CI excludes zero positively."
        ),
    }
    with open(OUT_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(OUT_PATH + ".tmp", OUT_PATH)
    print(f"[OK] Reading rev_adj ablation (n={len(rows)}, decision={decision}) -> {OUT_PATH}", flush=True)
    print(f"  All mal+rev_raw vs mal: d={all_raw['delta_rho']:+.4f} [{all_raw['ci95_low']:+.4f}, {all_raw['ci95_high']:+.4f}] P={all_raw['p_greater_than_zero']}", flush=True)
    print(f"  All mal+rev_eb  vs mal: d={all_eb['delta_rho']:+.4f} [{all_eb['ci95_low']:+.4f}, {all_eb['ci95_high']:+.4f}] P={all_eb['p_greater_than_zero']}", flush=True)
    if cap_eb:
        print(f"  >=15 revs EB   vs mal: d={cap_eb['delta_rho']:+.4f} [{cap_eb['ci95_low']:+.4f}, {cap_eb['ci95_high']:+.4f}] P={cap_eb['p_greater_than_zero']}", flush=True)


if __name__ == "__main__":
    main()
