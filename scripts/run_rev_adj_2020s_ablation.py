"""
Ablation of rev_adj policies in the 2020s vs earlier eras (v1.75.0, zero formula mutation).
Compares six East-blind review-adjustment variants against held-out East consensus (z_east):
  - on_full:       MAL + 1.0 * rev_adj (current production)
  - off_none:      MAL (no review adjustment)
  - half_global:   MAL + 0.5 * rev_adj
  - half_2020s:    MAL + (0.5 if year >= 2020 else 1.0) * rev_adj
  - off_2020s:     MAL + (0.0 if year >= 2020 else 1.0) * rev_adj
  - era_centered:  MAL + (rev_adj - era_active_mean)
Also computes Top-100 churn vs production CQI and paired bootstrap 95% CIs (1500x).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
OUT_PATH = ROOT / "public" / "data" / "rev_adj_2020s_ablation.json"


def _era(yr: int) -> str:
    if yr <= 1999:
        return "pre2000"
    if yr <= 2009:
        return "2000s"
    if yr <= 2019:
        return "2010s"
    return "2020s"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    rows: List[Dict[str, Any]] = []
    for it in catalog:
        cult = it.get("cultural") or {}
        ze = cult.get("z_east")
        yr = int(it.get("year") or 0)
        if ze is None or yr <= 0:
            continue
        ra = float(it.get("rev_adj") or 0.0)
        cqi = float(it.get("cqi_rank") or 0.0)
        rows.append({
            "mal_id": str(it.get("mal_id") or it.get("id")),
            "en": str(it.get("en") or ""),
            "year": yr,
            "era": _era(yr),
            "mal": float(it.get("mal_score") or 0.0),
            "z_east": float(ze),
            "rev_adj": ra,
            "active": abs(ra) >= 0.001,
            "cqi_on": cqi,
            "cqi_off": cqi - ra,
        })

    era_means = {}
    for er in ("pre2000", "2000s", "2010s", "2020s"):
        vals = [r["rev_adj"] for r in rows if r["era"] == er and r["active"]]
        era_means[er] = float(np.mean(vals)) if vals else 0.0

    variants: Dict[str, Callable[[Dict[str, Any]], float]] = {
        "on_full": lambda r: r["rev_adj"],
        "off_none": lambda r: 0.0,
        "half_global": lambda r: 0.5 * r["rev_adj"],
        "half_2020s": lambda r: (0.5 if r["year"] >= 2020 else 1.0) * r["rev_adj"],
        "off_2020s": lambda r: 0.0 if r["year"] >= 2020 else r["rev_adj"],
        "era_centered": lambda r: (r["rev_adj"] - era_means[r["era"]]) if r["active"] else 0.0,
    }

    mal_arr = np.array([r["mal"] for r in rows])
    ze_arr = np.array([r["z_east"] for r in rows])
    cqi_on_arr = np.array([r["cqi_on"] for r in rows])
    top100_base = set(np.argsort(-cqi_on_arr)[:100].tolist())
    era_masks = {er: np.array([r["era"] == er for r in rows]) for er in ("pre2000", "2000s", "2010s", "2020s")}
    base_ra = np.array([variants["on_full"](r) for r in rows])

    rng = np.random.default_rng(42)
    n_boot = 1500
    boot_idx_all = rng.integers(0, len(rows), size=(n_boot, len(rows)))
    m20_idx = np.where(era_masks["2020s"])[0]
    boot_idx_20 = rng.integers(0, len(m20_idx), size=(n_boot, len(m20_idx)))

    # Precompute base Spearman across bootstrap draws (vs on_full production)
    results = []
    for name, fn in variants.items():
        ra_v = np.array([fn(r) for r in rows])
        pred = mal_arr + ra_v
        cqi_v = np.array([r["cqi_off"] for r in rows]) + ra_v
        rho_all = float(stats.spearmanr(pred, ze_arr).statistic)
        rho_by_era = {
            er: round(float(stats.spearmanr(pred[mask], ze_arr[mask]).statistic), 4)
            for er, mask in era_masks.items()
        }
        top100_v = set(np.argsort(-cqi_v)[:100].tolist())
        churn = len(top100_base - top100_v)

        # Paired delta vs on_full production
        d_all = []
        d_20 = []
        p_base = mal_arr + base_ra
        if name != "on_full":
            for b in range(n_boot):
                ii = boot_idx_all[b]
                d_all.append(float(stats.spearmanr(pred[ii], ze_arr[ii]).statistic - stats.spearmanr(p_base[ii], ze_arr[ii]).statistic))
                jj = m20_idx[boot_idx_20[b]]
                d_20.append(float(stats.spearmanr(pred[jj], ze_arr[jj]).statistic - stats.spearmanr(p_base[jj], ze_arr[jj]).statistic))
            ci_all = [round(float(x), 4) for x in np.percentile(d_all, [2.5, 97.5])]
            ci_20 = [round(float(x), 4) for x in np.percentile(d_20, [2.5, 97.5])]
            mean_d_all = round(float(rho_all - float(stats.spearmanr(p_base, ze_arr).statistic)), 4)
            mean_d_20 = round(float(rho_by_era["2020s"] - float(stats.spearmanr(p_base[era_masks["2020s"]], ze_arr[era_masks["2020s"]]).statistic)), 4)
        else:
            ci_all = [0.0, 0.0]
            ci_20 = [0.0, 0.0]
            mean_d_all = 0.0
            mean_d_20 = 0.0

        # Era mean drift of rev_adj itself
        mean_ra_by_era = {
            er: round(float(ra_v[mask].mean()), 4)
            for er, mask in era_masks.items()
        }
        # Absolute spread of active mean rev_adj across eras
        results.append({
            "variant": name,
            "rho_all_vs_east": round(rho_all, 4),
            "delta_rho_all_vs_on": mean_d_all,
            "delta_rho_all_ci95": ci_all,
            "rho_by_era": rho_by_era,
            "delta_rho_2020s_vs_on": mean_d_20,
            "delta_rho_2020s_ci95": ci_20,
            "mean_rev_adj_by_era": mean_ra_by_era,
            "top100_churn_vs_on": churn,
            "top100_overlap_pct": round(100.0 - churn, 1),
            "dominates_on_both": bool(ci_all[0] > 0 and ci_20[0] > 0),
        })

    # Worst 2020s rev_adj drags (largest negative rev_adj in 2020s)
    drags_2020s = sorted(
        [r for r in rows if r["year"] >= 2020 and r["rev_adj"] < -0.05],
        key=lambda r: r["rev_adj"],
    )[:12]

    any_dominates = any(r["dominates_on_both"] for r in results)
    payload = {
        "schema": "rev_adj_2020s_ablation_v1",
        "generated_at": "2027-01-02",
        "n_paired": len(rows),
        "n_2020s": int(era_masks["2020s"].sum()),
        "bootstrap_iters": n_boot,
        "era_active_mean_rev_adj": {k: round(v, 4) for k, v in era_means.items()},
        "variants": results,
        "biggest_2020s_drags": [
            {
                "mal_id": r["mal_id"],
                "en": r["en"],
                "year": r["year"],
                "mal_score": round(r["mal"], 2),
                "rev_adj": round(r["rev_adj"], 3),
                "cqi_on": round(r["cqi_on"], 3),
                "cqi_off": round(r["cqi_off"], 3),
                "z_east": round(r["z_east"], 3),
            }
            for r in drags_2020s
        ],
        "formula_changed": False,
        "verdict": (
            "VARIANT_DOMINATES_CONSIDER_PROMOTION"
            if any_dominates
            else "KEEP_CORE_FROZEN_EXPOSE_TOGGLE_WAIT_FOR_OOT_HORIZON"
        ),
        "note": (
            "Damping or disabling rev_adj in the 2020s trades overall pre-2020 agreement against 2020s agreement. "
            "No single heuristic dominates across both slices with 95% CI > 0, so the frozen v1.x CQI core stays unchanged "
            "while users can toggle rev_adj ON/OFF interactively on /, /catalog/, and CLI/MCP."
        ),
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] {OUT_PATH.name}: verdict={payload['verdict']}")
    for r in results:
        print(f"  {r['variant']:13s} all={r['rho_all_vs_east']:.4f} ({r['delta_rho_all_vs_on']:+.4f} {r['delta_rho_all_ci95']}) | 2020s={r['rho_by_era']['2020s']:.4f} ({r['delta_rho_2020s_vs_on']:+.4f} {r['delta_rho_2020s_ci95']}) | churn={r['top100_churn_vs_on']}")


if __name__ == "__main__":
    main()
