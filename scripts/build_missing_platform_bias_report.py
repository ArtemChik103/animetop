"""
Missing-Platform Observation Bias Audit (obs=2/3 vs obs=4/5 + per-missing-platform impact).
Uses 2,000x seeded percentile bootstrap on public/data/catalog_index.json to measure:
  - Mean Honest CQI, mean Delta(CQI - MAL), mean CI-95 width, and low_conf share by obs count (2..5)
  - Paired contrast when each Eastern platform (Filmarks, AniDB, Bangumi) is missing vs observed
    (both raw across catalog and controlled on year >= 2010 modern cohort)
Outputs compact public/data/missing_platform_bias_report.json.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "missing_platform_bias_report.json"


def _boot_ci(vals: List[float], rng: np.random.Generator, n_boot: int = 2000) -> Dict[str, Any]:
    if not vals:
        return {"mean": None, "ci95": [None, None], "n": 0}
    arr = np.asarray(vals, dtype=float)
    n = len(arr)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {"mean": round(float(arr.mean()), 4), "ci95": [round(float(lo), 4), round(float(hi), 4)], "n": n}


def _group_stats(rows: List[Dict[str, Any]], rng: np.random.Generator) -> Dict[str, Any]:
    cqi = [float(x.get("cqi_rank") or x.get("cqi") or 0.0) for x in rows]
    delta = [float(x.get("delta") or 0.0) for x in rows]
    ci_w = [
        float(x["ci_95"][1]) - float(x["ci_95"][0])
        for x in rows
        if isinstance(x.get("ci_95"), list) and len(x["ci_95"]) == 2
    ]
    n = len(rows)
    low_cnt = sum(1 for x in rows if x.get("confidence_tier") == "low")
    hi_cnt = sum(1 for x in rows if x.get("confidence_tier") == "high")
    yrs = [int(x["year"]) for x in rows if x.get("year")]
    return {
        "n": n,
        "mean_year": round(float(np.mean(yrs)), 1) if yrs else None,
        "cqi": _boot_ci(cqi, rng),
        "delta_vs_mal": _boot_ci(delta, rng),
        "ci95_width": _boot_ci(ci_w, rng),
        "high_conf_pct": round(100.0 * hi_cnt / n, 1) if n else 0.0,
        "low_conf_pct": round(100.0 * low_cnt / n, 1) if n else 0.0,
    }


def _diff_ci(a: List[float], b: List[float], rng: np.random.Generator, n_boot: int = 2000) -> Dict[str, Any]:
    if not a or not b:
        return {"diff": None, "ci95": [None, None]}
    aa = np.asarray(a, dtype=float)
    bb = np.asarray(b, dtype=float)
    ia = rng.integers(0, len(aa), size=(n_boot, len(aa)))
    ib = rng.integers(0, len(bb), size=(n_boot, len(bb)))
    diffs = aa[ia].mean(axis=1) - bb[ib].mean(axis=1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": round(float(aa.mean() - bb.mean()), 4), "ci95": [round(float(lo), 4), round(float(hi), 4)]}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat: List[Dict[str, Any]] = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(42)

    by_obs: Dict[str, Any] = {}
    for k in (2, 3, 4, 5):
        grp = [x for x in cat if len((x.get("cultural") or {}).get("observed_platforms") or []) == k]
        by_obs[str(k)] = _group_stats(grp, rng)

    per_platform: List[Dict[str, Any]] = []
    for plat in ("bangumi", "filmarks", "anidb"):
        obs_all = [x for x in cat if plat in ((x.get("cultural") or {}).get("observed_platforms") or [])]
        miss_all = [x for x in cat if plat not in ((x.get("cultural") or {}).get("observed_platforms") or [])]
        obs_mod = [x for x in obs_all if int(x.get("year") or 0) >= 2010]
        miss_mod = [x for x in miss_all if int(x.get("year") or 0) >= 2010]
        per_platform.append(
            {
                "platform": plat,
                "observed_n": len(obs_all),
                "missing_n": len(miss_all),
                "missing_pct": round(100.0 * len(miss_all) / len(cat), 1),
                "delta_diff_missing_minus_obs": _diff_ci(
                    [float(x.get("delta") or 0.0) for x in miss_all],
                    [float(x.get("delta") or 0.0) for x in obs_all],
                    rng,
                ),
                "ci_width_diff_missing_minus_obs": _diff_ci(
                    [float(x["ci_95"][1]) - float(x["ci_95"][0]) for x in miss_all if isinstance(x.get("ci_95"), list) and len(x["ci_95"]) == 2],
                    [float(x["ci_95"][1]) - float(x["ci_95"][0]) for x in obs_all if isinstance(x.get("ci_95"), list) and len(x["ci_95"]) == 2],
                    rng,
                ),
                "modern_2010p_delta_diff": _diff_ci(
                    [float(x.get("delta") or 0.0) for x in miss_mod],
                    [float(x.get("delta") or 0.0) for x in obs_mod],
                    rng,
                ),
                "modern_2010p_missing_n": len(miss_mod),
                "modern_2010p_observed_n": len(obs_mod),
            }
        )

    payload = {
        "schema": "missing_platform_bias_v1",
        "generated_at": datetime.date.today().isoformat(),
        "total_titles": len(cat),
        "bootstrap_iters": 2000,
        "seed": 42,
        "by_obs_count": by_obs,
        "per_platform_missing_impact": per_platform,
        "obs2_vs_obs5_ci_width_ratio": round(
            float(by_obs["2"]["ci95_width"]["mean"]) / float(by_obs["5"]["ci95_width"]["mean"]), 3
        ) if by_obs["5"]["ci95_width"]["mean"] else None,
        "obs2_vs_obs5_delta_diff": _diff_ci(
            [float(x.get("delta") or 0.0) for x in cat if len((x.get("cultural") or {}).get("observed_platforms") or []) == 2],
            [float(x.get("delta") or 0.0) for x in cat if len((x.get("cultural") or {}).get("observed_platforms") or []) == 5],
            rng,
        ),
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: n={len(cat)}, "
        f"CI width obs2={by_obs['2']['ci95_width']['mean']} vs obs5={by_obs['5']['ci95_width']['mean']} "
        f"(ratio={payload['obs2_vs_obs5_ci_width_ratio']}x), "
        f"delta obs2-obs5={payload['obs2_vs_obs5_delta_diff']['diff']:+.4f}"
    )


if __name__ == "__main__":
    main()
