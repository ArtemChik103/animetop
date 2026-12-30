"""
Audit the real before-vs-after impact of merging +271 Bangumi ratings into Reading Edition
(comparing git commit HEAD~1 `public/data/reading_catalog.json` vs current `v1.52/v1.53`).
Writes `public/data/reading_bangumi_impact_report.json`.
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB_RC = ROOT / "public" / "data" / "reading_catalog.json"
OUT = ROOT / "public" / "data" / "reading_bangumi_impact_report.json"


def _load_baseline_from_git(rev: str = "addeb069") -> List[Dict[str, Any]]:
    raw = subprocess.check_output(["git", "show", f"{rev}:public/data/reading_catalog.json"], cwd=ROOT)
    return json.loads(raw.decode("utf-8"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    before = _load_baseline_from_git("addeb069")
    after = json.loads(PUB_RC.read_text(encoding="utf-8"))
    b_map = {str(x["id"]): x for x in before}

    deltas_all: List[float] = []
    rank_shifts: List[Dict[str, Any]] = []
    by_cat: Dict[str, List[float]] = defaultdict(list)
    by_cat_rank: Dict[str, List[int]] = defaultdict(list)
    by_cat_bgm_minus_ref: Dict[str, List[float]] = defaultdict(list)
    conf_before = Counter(x.get("confidence_tier") for x in before)
    conf_after = Counter(x.get("confidence_tier") for x in after)
    n_newly_scored = 0

    for cur in after:
        rid = str(cur["id"])
        prev = b_map.get(rid)
        if not prev:
            continue
        had_bgm = "bangumi" in (prev.get("observed_platforms") or [])
        has_bgm = "bangumi" in (cur.get("observed_platforms") or [])
        if not had_bgm and has_bgm:
            n_newly_scored += 1
            cat = str(cur.get("reading_category") or "unknown")
            dcqi = round(float(cur["cqi_rank"]) - float(prev["cqi_rank"]), 4)
            drank = int(prev["global_rank"]) - int(cur["global_rank"])  # positive = climbed up
            deltas_all.append(dcqi)
            by_cat[cat].append(dcqi)
            by_cat_rank[cat].append(drank)
            bgm_sc = float(((cur.get("platforms") or {}).get("bangumi") or {}).get("score") or 0)
            ref_sc = float(cur.get("ref_score") or 0)
            if bgm_sc > 0 and ref_sc > 0:
                by_cat_bgm_minus_ref[cat].append(round(bgm_sc - ref_sc, 4))
            rank_shifts.append({
                "id": cur["id"],
                "en": cur["en"],
                "cat": cat,
                "bgm_score": round(bgm_sc, 2),
                "ref_score": round(ref_sc, 2),
                "cqi_before": prev["cqi_rank"],
                "cqi_after": cur["cqi_rank"],
                "delta_cqi": dcqi,
                "rank_before": prev["global_rank"],
                "rank_after": cur["global_rank"],
                "rank_gain": drank,
                "conf_before": prev.get("confidence_tier"),
                "conf_after": cur.get("confidence_tier"),
            })

    rank_shifts_sorted = sorted(rank_shifts, key=lambda r: r["delta_cqi"])
    cat_summary: Dict[str, Any] = {}
    for cat in sorted(by_cat.keys()):
        vals = by_cat[cat]
        rvals = by_cat_rank[cat]
        bmr = by_cat_bgm_minus_ref[cat]
        cat_summary[cat] = {
            "n_added": len(vals),
            "mean_delta_cqi": round(statistics.mean(vals), 4),
            "median_delta_cqi": round(statistics.median(vals), 4),
            "mean_rank_gain": round(statistics.mean(rvals), 1),
            "mean_bgm_minus_ref": round(statistics.mean(bmr), 3) if bmr else None,
        }

    # Global rank stability (Spearman via rank difference)
    n_tot = len(after)
    d2 = sum((int(cur["global_rank"]) - int(b_map[str(cur["id"])]["global_rank"])) ** 2 for cur in after if str(cur["id"]) in b_map)
    spearman_global = round(1.0 - (6.0 * d2) / (n_tot * (n_tot ** 2 - 1)), 4)

    # Paired cross-media adaptation_delta shift
    adapt_before = [float(x["adaptation_delta"]) for x in before if x.get("adaptation_delta") is not None]
    adapt_after = [float(x["adaptation_delta"]) for x in after if x.get("adaptation_delta") is not None]

    report = {
        "schema": "reading_bangumi_impact_v1",
        "baseline_commit": "addeb069",
        "total_titles": n_tot,
        "with_bangumi_before": sum(1 for x in before if "bangumi" in (x.get("observed_platforms") or [])),
        "with_bangumi_after": sum(1 for x in after if "bangumi" in (x.get("observed_platforms") or [])),
        "newly_scored_count": n_newly_scored,
        "multi_platform_before": sum(1 for x in before if len(x.get("observed_platforms") or []) >= 2),
        "multi_platform_after": sum(1 for x in after if len(x.get("observed_platforms") or []) >= 2),
        "global_rank_spearman": spearman_global,
        "mean_delta_cqi_newly_scored": round(statistics.mean(deltas_all), 4) if deltas_all else 0.0,
        "median_delta_cqi_newly_scored": round(statistics.median(deltas_all), 4) if deltas_all else 0.0,
        "confidence_before": dict(conf_before),
        "confidence_after": dict(conf_after),
        "mean_adaptation_delta_before": round(statistics.mean(adapt_before), 4) if adapt_before else None,
        "mean_adaptation_delta_after": round(statistics.mean(adapt_after), 4) if adapt_after else None,
        "by_category": cat_summary,
        "biggest_drops": rank_shifts_sorted[:8],
        "biggest_lifts": list(reversed(rank_shifts_sorted[-8:])),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Bangumi Impact Audit: +{n_newly_scored} newly scored ({report['with_bangumi_before']}->{report['with_bangumi_after']}), global ρ={spearman_global}, mean Δ={report['mean_delta_cqi_newly_scored']:+.4f}")
    print(f"  conf: {dict(conf_before)} -> {dict(conf_after)}")
    for c, s in cat_summary.items():
        print(f"  {c:12s}: n={s['n_added']:3d}  ΔCQI={s['mean_delta_cqi']:+.4f}  rank_gain={s['mean_rank_gain']:+6.1f}  BGM-ref={s['mean_bgm_minus_ref']:+.3f}")


if __name__ == "__main__":
    main()
