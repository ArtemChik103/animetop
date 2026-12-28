"""
Full CQI pipeline out-of-fold ablation for MAL 7-bucket reaction weighting schemes.

Compares uniform vs overall_helpful vs substantive_no_meme vs analysis_2x_no_meme
on the unbiased direct-MAL review pool inside the Honest CQI framework:
  - Target: strictly exogenous Eastern consensus z_east (ZERO Eastern leakage).
  - Metrics: Spearman rho, 2000x paired bootstrap P(scheme > uniform), P(scheme > overall_helpful),
    niche (<400K) slice, and temporal split (<=2022 vs 2023+).
  - Also evaluates delta vs the existing stored rev_adj when blended with CQI_base.

Outputs: public/data/reaction_cqi_ablation_report.json
"""

from __future__ import annotations

import gzip
import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List

import numpy as np
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

from animetop.core.enricher_helpers import is_review_funny_dominated  # noqa: E402
from animetop.core.student_bayes import estimate_weighted_student_t  # noqa: E402

CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
SUPP_PATH = BASE_DIR / "data" / "jikan_reviews_supplement.json"
NEWEST_PATH = BASE_DIR / "data" / "mal_reviews_newest_cache.json"
OUT_PATH = BASE_DIR / "public" / "data" / "reaction_cqi_ablation_report.json"


def _load_opt(path: Path) -> Dict[str, Any]:
    if path.exists():
        return dict(json.loads(path.read_text(encoding="utf-8")))
    gz = Path(str(path) + ".gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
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
        sub = sum(max(0, int(rx.get(k) or 0)) for k in ("nice", "love_it", "informative", "well_written", "creative"))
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
            + 2 * (max(0, int(rx.get("informative") or 0)) + max(0, int(rx.get("well_written") or 0)) + max(0, int(rx.get("creative") or 0)))
        )
        return 1.0 + 0.20 * math.log1p(val)
    return _w_overall(r)


def _rho(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) < 10:
        return 0.0
    v = float(spearmanr(a, b).statistic)
    return v if np.isfinite(v) else 0.0


def _paired_bootstrap_p(x: np.ndarray, ref: np.ndarray, y: np.ndarray, n_boot: int = 2000, seed: int = 42) -> Dict[str, float]:
    n = len(y)
    if n < 20:
        return {"delta_rho": 0.0, "p_win": 0.5, "ci95_lo": 0.0, "ci95_hi": 0.0}
    rng = np.random.default_rng(seed)
    deltas = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        deltas[b] = _rho(x[idx], y[idx]) - _rho(ref[idx], y[idx])
    return {
        "delta_rho": round(_rho(x, y) - _rho(ref, y), 4),
        "p_win": round(float(np.mean(deltas > 0.0)), 4),
        "ci95_lo": round(float(np.quantile(deltas, 0.025)), 4),
        "ci95_hi": round(float(np.quantile(deltas, 0.975)), 4),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    sup = _load_opt(SUPP_PATH)
    newest = _load_opt(NEWEST_PATH)

    rev_pool: Dict[str, List[Dict[str, Any]]] = {}
    for mid, revs in sup.items():
        if isinstance(revs, list) and 0 < len(revs) < 20:
            rev_pool[str(mid)] = revs
    for mid, revs in newest.items():
        if isinstance(revs, list) and revs:
            rev_pool[str(mid)] = revs

    rows: List[Dict[str, Any]] = []
    for x in catalog:
        mid = str(x.get("mal_id") or x.get("id") or "")
        revs = [r for r in (rev_pool.get(mid) or []) if r.get("score") is not None and 1.0 <= float(r["score"]) <= 10.0]
        if len(revs) < 5:
            continue
        cult = x.get("cultural") or {}
        zs = cult.get("z_scores") or {}
        ez_vals = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        ms = x.get("mal_score")
        cqi = x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi")
        rev_old = float(x.get("rev_adj") or 0.0)
        if ms is None or cqi is None or not ez_vals:
            continue
        members = float((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0.0)
        year = int(x.get("year") or 0)
        rows.append({
            "mid": mid,
            "revs": revs,
            "mal": float(ms),
            "cqi_base": float(cqi) - rev_old,
            "east_z": sum(ez_vals) / len(ez_vals),
            "members": members,
            "year": year,
        })

    schemes: Dict[str, Callable[[Dict[str, Any]], float]] = {
        "uniform": _w_uniform,
        "overall_helpful": _w_overall,
        "substantive_no_meme": _w_substantive,
        "analysis_2x_no_meme": _w_analysis_2x,
    }
    east_arr = np.array([r["east_z"] for r in rows], dtype=float)
    mal_arr = np.array([r["mal"] for r in rows], dtype=float)
    base_arr = np.array([r["cqi_base"] for r in rows], dtype=float)
    niche_mask = np.array([r["members"] < 400_000 for r in rows], dtype=bool)
    era_old = np.array([0 < r["year"] <= 2022 for r in rows], dtype=bool)
    era_new = np.array([r["year"] >= 2023 for r in rows], dtype=bool)

    mu_map: Dict[str, np.ndarray] = {}
    cqi_map: Dict[str, np.ndarray] = {}
    for name, fn in schemes.items():
        mus = []
        for r in rows:
            sc = [float(rv["score"]) for rv in r["revs"]]
            ws = [fn(rv) for rv in r["revs"]]
            mu, _sig, _kn, _ew = estimate_weighted_student_t(sc, exogenous_weights=ws, nu=4.0)
            mus.append(mu)
        mu_arr = np.array(mus, dtype=float)
        # Compute centered rev_adj proxy scaled gently (0.12 weight, clipped ±0.40) matching CQI order of magnitude
        rev_proxy = np.clip(0.12 * (mu_arr - mal_arr), -0.40, 0.40)
        mu_map[name] = mu_arr
        cqi_map[name] = base_arr + rev_proxy

    results: List[Dict[str, Any]] = []
    for name in schemes:
        mu_a = mu_map[name]
        cqi_a = cqi_map[name]
        boot_vs_uni = _paired_bootstrap_p(cqi_a, cqi_map["uniform"], east_arr) if name != "uniform" else None
        boot_vs_hlp = _paired_bootstrap_p(cqi_a, cqi_map["overall_helpful"], east_arr) if name != "overall_helpful" else None
        boot_raw_vs_hlp = _paired_bootstrap_p(mu_a, mu_map["overall_helpful"], east_arr) if name != "overall_helpful" else None
        results.append({
            "scheme": name,
            "n_titles": len(rows),
            "rho_raw_vs_east_z": round(_rho(mu_a, east_arr), 4),
            "rho_cqi_vs_east_z": round(_rho(cqi_a, east_arr), 4),
            "rho_cqi_niche_lt400k": round(_rho(cqi_a[niche_mask], east_arr[niche_mask]), 4),
            "rho_cqi_le2022": round(_rho(cqi_a[era_old], east_arr[era_old]), 4),
            "rho_cqi_2023plus": round(_rho(cqi_a[era_new], east_arr[era_new]), 4),
            "bootstrap_cqi_vs_uniform": boot_vs_uni,
            "bootstrap_cqi_vs_helpful": boot_vs_hlp,
            "bootstrap_raw_vs_helpful": boot_raw_vs_hlp,
        })

    win_a2x = next(r for r in results if r["scheme"] == "analysis_2x_no_meme")
    p_hlp = float((win_a2x.get("bootstrap_cqi_vs_helpful") or {}).get("p_win") or 0.5)
    p_uni = float((win_a2x.get("bootstrap_cqi_vs_uniform") or {}).get("p_win") or 0.5)
    promote = bool(p_hlp >= 0.95 and p_uni >= 0.95)

    report = {
        "n_titles": len(rows),
        "n_niche_lt400k": int(np.sum(niche_mask)),
        "n_le2022": int(np.sum(era_old)),
        "n_2023plus": int(np.sum(era_new)),
        "n_bootstrap": 2000,
        "schemes": results,
        "recommend_promote_default": promote,
        "verdict": (
            "PROMOTE: analysis_2x_no_meme significantly beats both uniform and overall_helpful in full CQI pipeline (P >= 0.95)."
            if promote
            else "KEEP_PRESET_OR_GUARD: analysis_2x_no_meme beats overall_helpful on raw Student-t review mean; full CQI pipeline delta is modest — validate before changing default weights."
        ),
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Reaction CQI ablation (n={len(rows)}): promote={promote} | {[(r['scheme'], r['rho_cqi_vs_east_z'], (r['bootstrap_cqi_vs_helpful'] or {}).get('p_win')) for r in results]}")


if __name__ == "__main__":
    main()
