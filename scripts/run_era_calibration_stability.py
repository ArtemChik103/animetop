"""
Era Calibration Stability Audit: tests whether Honest CQI calibration holds consistently across
  - Classic (<2001)
  - 2001-2009 (early digital era — expanded toward 3x candidate pool)
  - 2010-2019 (streaming boom)
  - 2020-2026 (modern/recent era)
Computes Spearman rho(East, West), mean/std of (East - West) z-gap, (CQI - MAL) shift with
bootstrap 95% CIs, high-confidence coverage, and multi-platform density per era.
Writes public/data/era_calibration_stability_report.json.
"""

from __future__ import annotations

import json
import math
import random
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "era_calibration_stability_report.json"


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


def _spearman(a: List[float], b: List[float]) -> Optional[float]:
    n = len(a)
    if n < 5:
        return None
    ra, rb = _rank_list(a), _rank_list(b)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
    da = math.sqrt(sum((ra[i] - ma) ** 2 for i in range(n)))
    db = math.sqrt(sum((rb[i] - mb) ** 2 for i in range(n)))
    return round(num / (da * db), 4) if (da > 1e-12 and db > 1e-12) else None


def _boot_ci(vals: List[float], n_boot: int = 1000, seed: int = 42) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    if not vals:
        return None, None, None
    m = statistics.mean(vals)
    if len(vals) < 10:
        return round(m, 4), None, None
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return round(m, 4), round(means[int(0.025 * n_boot)], 4), round(means[int(0.975 * n_boot)], 4)


def _era_bucket(year: int) -> str:
    if year < 2001:
        return "pre_2001"
    if year <= 2009:
        return "2001_2009"
    if year <= 2019:
        return "2010_2019"
    return "2020_2026"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    dhm = json.loads((PUB / "data_health_matrix.json").read_text(encoding="utf-8")) if (PUB / "data_health_matrix.json").exists() else {}

    buckets: Dict[str, List[Dict[str, Any]]] = {k: [] for k in ("pre_2001", "2001_2009", "2010_2019", "2020_2026")}
    for r in cat:
        yr = r.get("year")
        if not yr:
            continue
        buckets[_era_bucket(int(yr))].append(r)

    # Pool candidate ratios per era from data_health_matrix
    year_ratios: Dict[int, float] = {}
    for rr in dhm.get("rows") or []:
        cid = str(rr.get("id") or "")
        if cid.endswith("-year") and cid[:4].isdigit():
            cands = float(rr.get("candidates") or rr.get("cands") or 0)
            n_top = float(rr.get("n") or rr.get("items") or 1)
            if n_top > 0 and cands > 0:
                year_ratios[int(cid[:4])] = cands / n_top

    era_rows: List[Dict[str, Any]] = []
    for idx, era in enumerate(("pre_2001", "2001_2009", "2010_2019", "2020_2026")):
        items = buckets[era]
        ew_pairs = [
            (float(x["cultural"]["z_east"]), float(x["cultural"]["z_west"]))
            for x in items
            if (x.get("cultural") or {}).get("z_east") is not None and (x.get("cultural") or {}).get("z_west") is not None
        ]
        ew_diffs = [e - w for e, w in ew_pairs]
        deltas = [
            float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi") or 0.0) - float(x.get("mal_score") or 0.0)
            for x in items
            if (x.get("mal_score") or 0) > 0
        ]
        cqi_vals = [float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi") or 0.0) for x in items]
        mal_vals = [float(x.get("mal_score") or 0.0) for x in items if (x.get("mal_score") or 0) > 0]
        obs_cnts = [len((x.get("cultural") or {}).get("observed_platforms") or []) for x in items if (x.get("cultural") or {}).get("observed_platforms")]
        dm, dlo, dhi = _boot_ci(deltas, seed=100 + idx)
        em, elo, ehi = _boot_ci(ew_diffs, seed=200 + idx)
        era_ratios = [v for y, v in year_ratios.items() if _era_bucket(y) == era]
        era_rows.append({
            "era": era,
            "n_titles": len(items),
            "n_ew_paired": len(ew_pairs),
            "spearman_east_west": _spearman([p[0] for p in ew_pairs], [p[1] for p in ew_pairs]),
            "ew_gap_mean": em,
            "ew_gap_ci95": [elo, ehi],
            "ew_gap_std": round(statistics.pstdev(ew_diffs), 4) if len(ew_diffs) >= 2 else None,
            "cqi_mean": round(statistics.mean(cqi_vals), 3) if cqi_vals else None,
            "mal_mean": round(statistics.mean(mal_vals), 3) if mal_vals else None,
            "delta_cqi_minus_mal_mean": dm,
            "delta_ci95": [dlo, dhi],
            "delta_std": round(statistics.pstdev(deltas), 4) if len(deltas) >= 2 else None,
            "avg_observed_platforms": round(statistics.mean(obs_cnts), 2) if obs_cnts else None,
            "high_conf_pct": round(100.0 * sum(1 for x in items if x.get("confidence_tier") == "high") / max(1, len(items)), 1),
            "low_conf_pct": round(100.0 * sum(1 for x in items if x.get("confidence_tier") == "low") / max(1, len(items)), 1),
            "absa_llm_pct": round(100.0 * sum(1 for x in items if x.get("absa_is_llm")) / max(1, len(items)), 1),
            "avg_candidate_ratio": round(statistics.mean(era_ratios), 2) if era_ratios else None,
        })

    by_era = {r["era"]: r for r in era_rows}
    d_01_09 = by_era["2001_2009"]["delta_cqi_minus_mal_mean"] or 0.0
    d_10_19 = by_era["2010_2019"]["delta_cqi_minus_mal_mean"] or 0.0
    d_20_26 = by_era["2020_2026"]["delta_cqi_minus_mal_mean"] or 0.0
    rho_01_09 = by_era["2001_2009"]["spearman_east_west"]
    rho_20_26 = by_era["2020_2026"]["spearman_east_west"]

    report = {
        "schema": "era_calibration_stability_v1",
        "total_titles": len(cat),
        "eras": era_rows,
        "stability_checks": {
            "delta_gap_2001_2009_vs_2010_2019": round(d_01_09 - d_10_19, 4),
            "delta_gap_2001_2009_vs_2020_2026": round(d_01_09 - d_20_26, 4),
            "ew_rho_2001_2009": rho_01_09,
            "ew_rho_2020_2026": rho_20_26,
            "monotonic_old_era_relief": bool(
                (by_era["pre_2001"]["delta_cqi_minus_mal_mean"] or 0.0)
                > (by_era["2001_2009"]["delta_cqi_minus_mal_mean"] or 0.0)
                > (by_era["2020_2026"]["delta_cqi_minus_mal_mean"] or 0.0)
            ),
        },
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"[OK] Era calibration stability: {len(cat)} titles across 4 eras")
    for r in era_rows:
        print(
            f"  {r['era']:10s} n={r['n_titles']:4d} E-W rho={r['spearman_east_west']} "
            f"d(CQI-MAL)={r['delta_cqi_minus_mal_mean']:+.3f} {r['delta_ci95']} "
            f"plats={r['avg_observed_platforms']} low_conf={r['low_conf_pct']}%"
        )


if __name__ == "__main__":
    main()
