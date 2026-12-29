"""
5-fold Stratified Out-Of-Fold audit of regime-aware 2M mean vs 3M median routing.

Tests whether choosing 2M mean on classics (Pre-2010) and 3M median on modern titles (2010+ / 2020+)
strictly out-of-fold beats static 2M mean or static 3M median on rev_adj and east_z using 2000x
paired bootstrap 95% confidence intervals. Zero target peeking inside folds.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import spearmanr
from sklearn.model_selection import StratifiedKFold

BASE_DIR = Path(__file__).resolve().parent.parent
ANIME_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
QWEN_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
GEMINI_PATH = BASE_DIR / "data" / "absa_gemini_audit_cache.json"
ARB_PATH = BASE_DIR / "data" / "absa_arbitration_cache.json"
OUT_PATH = BASE_DIR / "public" / "data" / "absa_arbitration_routing_oof.json"
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _mean_asp(d: Dict[str, Any]) -> Optional[float]:
    vals = [float(d[k]) for k in AXES if isinstance(d.get(k), (int, float))]
    return (sum(vals) / len(vals)) if vals else None


def _rho(xs: np.ndarray, ys: np.ndarray) -> float:
    if len(xs) < 8 or np.std(xs) < 1e-12 or np.std(ys) < 1e-12:
        return 0.0
    res = spearmanr(xs, ys)
    val = float(res.statistic) if hasattr(res, "statistic") else float(res[0])
    return val if np.isfinite(val) else 0.0


def _paired_boot_delta(cand: np.ndarray, base: np.ndarray, target: np.ndarray, n_boot: int = 2000, seed: int = 42) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    n = len(target)
    r_c = _rho(cand, target)
    r_b = _rho(base, target)
    deltas = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        deltas[b] = _rho(cand[idx], target[idx]) - _rho(base[idx], target[idx])
    lo, hi = np.percentile(deltas, [2.5, 97.5])
    return {
        "rho_candidate": round(r_c, 4),
        "rho_baseline": round(r_b, 4),
        "delta_rho": round(r_c - r_b, 4),
        "ci95_low": round(float(lo), 4),
        "ci95_high": round(float(hi), 4),
        "p_greater_than_zero": round(float(np.mean(deltas > 0)), 4),
        "significant_positive": bool(lo > 0),
    }


def _eval_split(rows: List[Dict[str, Any]], target_key: str, cutoff_year: int) -> Dict[str, Any]:
    sub = [r for r in rows if r.get(target_key) is not None]
    m2 = np.array([r["m2"] for r in sub], dtype=np.float64)
    m3 = np.array([r["m3"] for r in sub], dtype=np.float64)
    y = np.array([r[target_key] for r in sub], dtype=np.float64)
    is_modern = np.array([1 if int(r["year"]) >= cutoff_year else 0 for r in sub], dtype=np.int64)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof = np.empty_like(m2)
    fold_choices: List[Tuple[str, str]] = []
    for tr, va in skf.split(m2, is_modern):
        picks = {}
        for grp in (0, 1):
            mask_tr = tr[is_modern[tr] == grp]
            r2 = _rho(m2[mask_tr], y[mask_tr])
            r3 = _rho(m3[mask_tr], y[mask_tr])
            picks[grp] = "3m" if r3 > r2 else "2m"
        fold_choices.append((picks[0], picks[1]))
        for idx in va:
            oof[idx] = m3[idx] if picks[int(is_modern[idx])] == "3m" else m2[idx]

    return {
        "target": target_key,
        "cutoff_year": cutoff_year,
        "n": len(sub),
        "n_pre": int(np.sum(is_modern == 0)),
        "n_post": int(np.sum(is_modern == 1)),
        "fold_choices_pre_post": [{"pre": a, "post": b} for a, b in fold_choices],
        "rho_2m_mean": round(_rho(m2, y), 4),
        "rho_3m_median": round(_rho(m3, y), 4),
        "rho_oof_routed": round(_rho(oof, y), 4),
        "oof_vs_2m": _paired_boot_delta(oof, m2, y),
        "oof_vs_3m": _paired_boot_delta(oof, m3, y),
        "m3_vs_2m": _paired_boot_delta(m3, m2, y),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    anime = json.loads(ANIME_PATH.read_text(encoding="utf-8"))
    qwen = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem = json.loads(GEMINI_PATH.read_text(encoding="utf-8"))
    arb_all = json.loads(ARB_PATH.read_text(encoding="utf-8")).get("anime") or {}

    rows: List[Dict[str, Any]] = []
    for it in anime:
        mid = str(it.get("mal_id") or it.get("id"))
        arb = arb_all.get(mid)
        if not isinstance(arb, dict):
            continue
        qm = _mean_asp((qwen.get(mid) or {}).get("aspects") or {})
        gm = _mean_asp(gem.get(mid) or {})
        am = _mean_asp(arb.get("aspects") or {})
        if qm is None or gm is None or am is None:
            continue
        cult = it.get("cultural") or {}
        rows.append({
            "mal_id": mid,
            "year": int(it.get("year") or 0),
            "m2": (qm + gm) / 2.0,
            "m3": float(np.median([qm, gm, am])),
            "rev_adj": float(it["rev_adj"]) if it.get("rev_adj") is not None else None,
            "east_z": float(cult["z_east"]) if cult.get("z_east") is not None else None,
        })

    res_2010_rev = _eval_split(rows, "rev_adj", 2010)
    res_2010_east = _eval_split(rows, "east_z", 2010)
    res_2020_rev = _eval_split(rows, "rev_adj", 2020)
    res_2020_east = _eval_split(rows, "east_z", 2020)

    # Cross-target honesty check: apply the fixed rev_adj-optimal policy
    # (Pre-2010 -> 2M mean, 2010+ -> 3M median) directly onto east_z to expose any trade-off.
    east_sub = [r for r in rows if r.get("east_z") is not None]
    e_m2 = np.array([r["m2"] for r in east_sub], dtype=np.float64)
    e_m3 = np.array([r["m3"] for r in east_sub], dtype=np.float64)
    e_y = np.array([r["east_z"] for r in east_sub], dtype=np.float64)
    e_hyb = np.array([r["m3"] if int(r["year"]) >= 2010 else r["m2"] for r in east_sub], dtype=np.float64)
    cross_east = _paired_boot_delta(e_hyb, e_m2, e_y)
    cross_east["policy"] = "Pre-2010 -> 2M mean, 2010+ -> 3M median"
    cross_east["n"] = len(east_sub)
    cross_east["rho_3m_all"] = round(_rho(e_m3, e_y), 4)

    promote = bool(
        res_2010_rev["oof_vs_2m"]["significant_positive"]
        and cross_east["ci95_low"] >= -0.02
    )
    out = {
        "n_arbitrated_total": len(rows),
        "method": "5-fold StratifiedKFold regime-aware routing (2M mean vs 3M median) + 2000x paired bootstrap + cross-target east_z check",
        "decision": "PROMOTE_HYBRID_ROUTING" if promote else "KEEP_2M_MEAN_IN_CATALOG",
        "rationale": (
            "Hybrid Pre-2010 -> 2M / 2010+ -> 3M significantly lifts rev_adj without degrading east_z beyond -0.02."
            if promote
            else "Regime routing (Pre-2010 -> 2M, 2010+ -> 3M) lifts prose sentiment (rev_adj), but significantly drops Eastern platform consensus (east_z) vs pure 2M mean; keeping 2M mean in main catalog and showing 3M as diagnostic."
        ),
        "cross_target_hybrid_on_east_z": cross_east,
        "splits": [res_2010_rev, res_2010_east, res_2020_rev, res_2020_east],
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] OOF routing audit (n={len(rows)}) -> {OUT_PATH.name} | decision={out['decision']}", flush=True)
    print(
        f"  CROSS-TARGET (rev-optimal hybrid on east_z, n={cross_east['n']}): "
        f"hyb={cross_east['rho_candidate']:.4f} vs 2M={cross_east['rho_baseline']:.4f} "
        f"(Δ={cross_east['delta_rho']:+.4f} [{cross_east['ci95_low']:+.3f},{cross_east['ci95_high']:+.3f}])",
        flush=True,
    )
    for sp in out["splits"]:
        print(
            f"  cutoff={sp['cutoff_year']} {sp['target']:7s} (n={sp['n']}): "
            f"2M={sp['rho_2m_mean']:.4f} 3M={sp['rho_3m_median']:.4f} OOF={sp['rho_oof_routed']:.4f} "
            f"| OOF-2M={sp['oof_vs_2m']['delta_rho']:+.4f} [{sp['oof_vs_2m']['ci95_low']:+.3f},{sp['oof_vs_2m']['ci95_high']:+.3f}] P={sp['oof_vs_2m']['p_greater_than_zero']:.3f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
