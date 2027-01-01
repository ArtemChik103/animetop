"""
Build Review-Adjustment / ABSA Sensitivity & Pre-2000 Underrated Classics Gap Shortlist:
  - Compares full Honest CQI (`cqi_rank`) vs counterfactual without `rev_adj` (`cqi_rank - rev_adj`)
    using Spearman rho and Top-100 overlap/churn globally and across 4 eras.
  - Compiles a curated Top-50 shortlist of pre-2000 classics missing Filmarks or AniDB
    (prioritized by Honest CQI and member reach) to guide future polite backfills.
Outputs compact public/data/rev_sensitivity_and_classic_gaps.json.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "rev_sensitivity_and_classic_gaps.json"


def _era(yr: int) -> str:
    if yr < 2001:
        return "pre_2001"
    if yr <= 2009:
        return "2001_2009"
    if yr <= 2019:
        return "2010_2019"
    return "2020_2026"


def _slice_stats(rows: List[Dict[str, Any]], top_k: int = 100) -> Dict[str, Any]:
    if len(rows) < 5:
        return {"n": len(rows), "spearman_rho": None, "top_k": 0, "top_k_churn_count": 0, "top_k_churn_pct": 0.0, "mean_abs_rev_adj": 0.0}
    c_on = [float(x.get("cqi_rank") or x.get("cqi") or 0.0) for x in rows]
    r_adj = [float(x.get("rev_adj") or 0.0) for x in rows]
    c_off = [on - rv for on, rv in zip(c_on, r_adj, strict=True)]
    rho = float(spearmanr(c_on, c_off).statistic)
    k = min(top_k, len(rows))
    top_on = {str(x["mal_id"]) for x in sorted(rows, key=lambda r: -float(r.get("cqi_rank") or r.get("cqi") or 0.0))[:k]}
    top_off = {str(x["mal_id"]) for x in sorted(rows, key=lambda r: -(float(r.get("cqi_rank") or r.get("cqi") or 0.0) - float(r.get("rev_adj") or 0.0)))[:k]}
    churn = len(top_on - top_off)
    abs_r = [abs(v) for v in r_adj]
    active_r = sum(1 for v in abs_r if v >= 0.01)
    return {
        "n": len(rows),
        "active_rev_adj_n": active_r,
        "active_rev_adj_pct": round(100.0 * active_r / len(rows), 1),
        "mean_abs_rev_adj": round(sum(abs_r) / len(rows), 4),
        "max_abs_rev_adj": round(max(abs_r), 4),
        "spearman_rho": round(rho, 4),
        "top_k": k,
        "top_k_churn_count": churn,
        "top_k_churn_pct": round(100.0 * churn / k, 1),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat: List[Dict[str, Any]] = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    overall = _slice_stats(cat, top_k=100)
    by_era: Dict[str, Any] = {}
    for e_key in ("pre_2001", "2001_2009", "2010_2019", "2020_2026"):
        sub = [x for x in cat if _era(int(x.get("year") or 0)) == e_key]
        by_era[e_key] = _slice_stats(sub, top_k=100)

    # Top-10 biggest movers caused by rev_adj (ON vs OFF)
    movers = sorted(
        cat,
        key=lambda x: -abs(float(x.get("rev_adj") or 0.0)),
    )[:15]
    top_movers = [
        {
            "mal_id": int(x["mal_id"]) if str(x["mal_id"]).isdigit() else x["mal_id"],
            "en": x.get("en"),
            "year": x.get("year"),
            "cqi_on": round(float(x.get("cqi_rank") or 0.0), 3),
            "cqi_off": round(float(x.get("cqi_rank") or 0.0) - float(x.get("rev_adj") or 0.0), 3),
            "rev_adj": round(float(x.get("rev_adj") or 0.0), 4),
            "members": int(x.get("members") or 0),
        }
        for x in movers
    ]

    # Pre-2000 classics missing Filmarks or AniDB (curated shortlist)
    classic_gaps = []
    for x in cat:
        yr = int(x.get("year") or 9999)
        if yr >= 2000:
            continue
        obs = (x.get("cultural") or {}).get("observed_platforms") or []
        miss = [p for p in ("bangumi", "filmarks", "anidb") if p not in obs]
        if not miss:
            continue
        classic_gaps.append(
            {
                "mal_id": int(x["mal_id"]) if str(x["mal_id"]).isdigit() else x["mal_id"],
                "en": x.get("en"),
                "year": yr,
                "cqi_rank": round(float(x.get("cqi_rank") or 0.0), 3),
                "mal_score": round(float(x.get("mal_score") or 0.0), 2),
                "delta": round(float(x.get("delta") or 0.0), 3),
                "members": int(x.get("members") or 0),
                "obs_count": len(obs),
                "missing_platforms": miss,
                "confidence_tier": x.get("confidence_tier"),
            }
        )
    classic_gaps.sort(key=lambda r: (-float(r["cqi_rank"]), -int(r["members"])))

    payload = {
        "schema": "rev_sensitivity_and_classic_gaps_v1",
        "generated_at": datetime.date.today().isoformat(),
        "total_titles": len(cat),
        "overall": overall,
        "by_era": by_era,
        "top_rev_adj_movers": top_movers,
        "classic_pre2000_missing_count": len(classic_gaps),
        "classic_pre2000_missing_top50": classic_gaps[:50],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: "
        f"rho={overall['spearman_rho']}, top100_churn={overall['top_k_churn_count']}/100 ({overall['top_k_churn_pct']}%), "
        f"pre2000_gaps={len(classic_gaps)}"
    )


if __name__ == "__main__":
    main()
