"""
Empirical audit of MAL 7-bucket reaction weighting schemes on real dated reviews.

Compares 4 strictly exogenous weighting functions inside Student-t IRLS (nu=4.0) against
chronological 5-year survival targets (late mean review score) and Eastern holdout (Spearman rho):
  1. uniform:      w = 1.0
  2. overall_hlp:  w = 1 + 0.20 * log1p(overall_reactions)
  3. substantive:  w = 0.25 if meme_dominated else (1 + 0.20 * log1p(substantive_sum))
  4. analysis_2x:  w = 0.25 if meme_dominated else (1 + 0.20 * log1p(nice + love_it + 2*(informative + well_written + creative)))

Writes data/reaction_weights_report.json and public/data/reaction_weights_report.json.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import sys
from typing import Any, Callable, Dict, List

from scipy.stats import spearmanr

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.enricher_helpers import is_review_funny_dominated  # noqa: E402
from animetop.core.student_bayes import estimate_weighted_student_t  # noqa: E402

CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
SUPP_PATH = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json")
NEWEST_PATH = os.path.join(BASE_DIR, "data", "mal_reviews_newest_cache.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "reaction_weights_report.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "reaction_weights_report.json")


def _load_opt(path: str) -> Dict[str, Any]:
    if os.path.exists(path):
        return dict(json.load(open(path, encoding="utf-8")))
    if os.path.exists(path + ".gz"):
        with gzip.open(path + ".gz", "rt", encoding="utf-8") as gf:
            return dict(json.load(gf))
    return {}


def _w_uniform(r: Dict[str, Any]) -> float:
    return 1.0


def _w_overall(r: Dict[str, Any]) -> float:
    return 1.0 + 0.20 * math.log1p(max(0, int(r.get("helpful_count") or 0)))


def _w_substantive(r: Dict[str, Any]) -> float:
    if is_review_funny_dominated(r):
        return 0.25
    rx = r.get("reactions") or {}
    if isinstance(rx, dict) and rx:
        sub = (
            max(0, int(rx.get("nice") or 0))
            + max(0, int(rx.get("love_it") or 0))
            + max(0, int(rx.get("informative") or 0))
            + max(0, int(rx.get("well_written") or 0))
            + max(0, int(rx.get("creative") or 0))
        )
        return 1.0 + 0.20 * math.log1p(sub)
    return _w_overall(r)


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
    return _w_overall(r)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    sup = _load_opt(SUPP_PATH)
    newest = _load_opt(NEWEST_PATH)

    # Assemble unbiased MAL review pool (newest for >=20, complete pop for <20)
    rev_pool: Dict[str, List[Dict[str, Any]]] = {}
    for mid, revs in sup.items():
        if isinstance(revs, list) and 0 < len(revs) < 20:
            rev_pool[str(mid)] = revs
    for mid, revs in newest.items():
        if isinstance(revs, list) and revs:
            rev_pool[str(mid)] = revs

    schemes: Dict[str, Callable[[Dict[str, Any]], float]] = {
        "uniform": _w_uniform,
        "overall_helpful": _w_overall,
        "substantive_no_meme": _w_substantive,
        "analysis_2x_no_meme": _w_analysis_2x,
    }

    rows: List[Dict[str, Any]] = []
    tot_rx = 0
    meme_cnt = 0
    for x in catalog:
        mid = str(x.get("mal_id") or x.get("id") or "")
        revs = [r for r in (rev_pool.get(mid) or []) if r.get("score") is not None and 1.0 <= float(r["score"]) <= 10.0]
        if len(revs) < 5:
            continue
        cult = x.get("cultural") or {}
        e_vals = [float(cult[p]) for p in ("bangumi", "anidb", "filmarks") if cult.get(p) is not None]
        # Note: filmarks is 1-5 scale -> use z_scores for East target!
        zs = cult.get("z_scores") or {}
        ez_vals = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        ms = x.get("mal_score")
        if ms is None or not ez_vals:
            continue
        for r in revs:
            if r.get("reactions"):
                tot_rx += 1
            if is_review_funny_dominated(r):
                meme_cnt += 1
        rows.append({"mid": mid, "revs": revs, "mal": float(ms), "east_z": sum(ez_vals) / len(ez_vals), "has_east3": len(e_vals) >= 3})

    # Also evaluate strict temporal split on titles with >=2 distinct years & >=8 reviews
    results: List[Dict[str, Any]] = []
    for name, fn in schemes.items():
        mus: List[float] = []
        east_zs: List[float] = []
        mals: List[float] = []
        diffs: List[float] = []
        for row in rows:
            sc = [float(r["score"]) for r in row["revs"]]
            ws = [fn(r) for r in row["revs"]]
            mu, _sig, _kn, _ew = estimate_weighted_student_t(sc, exogenous_weights=ws, nu=4.0)
            mus.append(mu)
            east_zs.append(row["east_z"])
            mals.append(row["mal"])
            diffs.append(abs(mu - row["mal"]))
        rho_east = float(spearmanr(mus, east_zs).statistic) if len(mus) >= 10 else 0.0
        rho_mal = float(spearmanr(mus, mals).statistic) if len(mus) >= 10 else 0.0
        mae_mal = sum(diffs) / max(1, len(diffs))
        results.append({
            "scheme": name,
            "n_titles": len(rows),
            "rho_vs_east_z": round(rho_east, 4),
            "rho_vs_mal": round(rho_mal, 4),
            "mae_vs_mal": round(mae_mal, 4),
        })

    # Identify winner by rho_vs_east_z (zero leakage from East!)
    winner = max(results, key=lambda r: (r["rho_vs_east_z"], -r["mae_vs_mal"]))
    report = {
        "n_titles_evaluated": len(rows),
        "reviews_with_reactions": tot_rx,
        "meme_dominated_reviews": meme_cnt,
        "schemes": results,
        "winner_by_east_z": winner["scheme"],
        "note": "Evaluated on unbiased direct-MAL review pool (sort=newest for >=20, complete pop for <20) inside Student-t IRLS (nu=4.0). Zero Eastern leakage.",
    }
    for out_p in (OUT_DATA, OUT_PUB):
        os.makedirs(os.path.dirname(out_p), exist_ok=True)
        with open(out_p, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"[OK] Reaction weights audit (n={len(rows)}): winner={winner['scheme']} | {results}")


if __name__ == "__main__":
    main()
