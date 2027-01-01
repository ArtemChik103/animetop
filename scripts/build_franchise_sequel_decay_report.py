"""
Build Within-Franchise Sequel Decay Report (1960-2026) from strictly observed catalog data.
Uses AniList-derived `sequel_info.franchise_id` and `sequel_info.depth` to compare
S2 (d=1), S3 (d=2), and S4+ (d>=3) strictly against their OWN franchise root (S1),
controlling for IP popularity and baseline quality.
Writes public/data/franchise_sequel_decay_report.json.
"""

from __future__ import annotations

import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "franchise_sequel_decay_report.json"


def _cqi(row: Dict[str, Any]) -> float:
    return float(row["cqi_rank"] if row.get("cqi_rank") is not None else (row.get("cqi") or 0.0))


def _ew(row: Dict[str, Any]) -> Optional[float]:
    c = row.get("cultural") or {}
    if c.get("z_east") is None or c.get("z_west") is None:
        return None
    return float(c["z_east"]) - float(c["z_west"])


def _ret(row: Dict[str, Any]) -> Optional[float]:
    val = (row.get("retention") or {}).get("retention_rate")
    if val is None or float(val) <= 0:
        return None
    return float(val)


def _boot_ci(vals: List[float], n_boot: int = 1000, seed: int = 42) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    if not vals:
        return None, None, None
    mean_v = statistics.mean(vals)
    if len(vals) < 5:
        return round(mean_v, 3), None, None
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot)]
    return round(mean_v, 3), round(lo, 3), round(hi, 3)


def _depth_label(depth: int) -> str:
    if depth <= 0:
        return "S1 (Root, d=0)"
    if depth == 1:
        return "S2 (d=1)"
    if depth == 2:
        return "S3 (d=2)"
    return "S4+ (d≥3)"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    by_fid: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_mal: Dict[str, Dict[str, Any]] = {}
    for row in cat:
        mid = str(row.get("mal_id") or row.get("id") or "")
        if mid:
            by_mal[mid] = row
        si = row.get("sequel_info") or {}
        fid = str(si.get("franchise_id") or "").strip()
        if fid:
            by_fid[fid].append(row)

    # Also ensure the root row itself is placed into by_fid[fid] even if its own franchise_id wasn't set
    for fid, items in list(by_fid.items()):
        seen_ids = {str(x.get("mal_id") or x.get("id") or "") for x in items}
        if fid in by_mal and fid not in seen_ids:
            items.append(by_mal[fid])

    paired_by_step: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    franchise_summaries: List[Dict[str, Any]] = []
    valid_franchises = 0
    total_paired_sequels = 0

    for fid, items in by_fid.items():
        # Root candidate: entry matching fid or earliest non-sequel / depth==0
        root = by_mal.get(fid)
        if root is None:
            roots = [x for x in items if not (x.get("sequel_info") or {}).get("is_sequel") or int((x.get("sequel_info") or {}).get("depth") or 0) == 0]
            if not roots:
                continue
            root = min(roots, key=lambda x: (int(x.get("year") or 9999), -int(x.get("members") or 0)))
        root_id = str(root.get("mal_id") or root.get("id") or "")
        root_cqi = _cqi(root)
        root_mal = float(root.get("mal_score") or 0.0)
        root_mem = max(1.0, float(root.get("members") or 0.0))
        root_ew = _ew(root)
        root_ret = _ret(root)
        if root_mal <= 0:
            continue

        sequels = [
            x for x in items
            if str(x.get("mal_id") or x.get("id") or "") != root_id
            and (x.get("sequel_info") or {}).get("is_sequel")
            and float(x.get("mal_score") or 0.0) > 0
        ]
        if not sequels:
            continue

        valid_franchises += 1
        seq_deltas_cqi: List[float] = []
        seq_deltas_mal: List[float] = []
        best_seq: Optional[Dict[str, Any]] = None
        worst_seq: Optional[Dict[str, Any]] = None

        for sq in sequels:
            depth = max(1, int((sq.get("sequel_info") or {}).get("depth") or 1))
            step = _depth_label(depth)
            sq_cqi = _cqi(sq)
            sq_mal = float(sq.get("mal_score") or 0.0)
            sq_ew = _ew(sq)
            sq_ret = _ret(sq)
            mem_ratio = min(5.0, float(sq.get("members") or 0.0) / root_mem)

            d_cqi = sq_cqi - root_cqi
            d_mal = sq_mal - root_mal
            funnel_disc = float((sq.get("sequel_info") or {}).get("discount") or 0.0)
            d_cqi_no_disc = d_cqi + funnel_disc
            d_bias = (sq_cqi - sq_mal) - (root_cqi - root_mal)
            d_ew = (sq_ew - root_ew) if (sq_ew is not None and root_ew is not None) else None
            d_ret = (sq_ret - root_ret) if (sq_ret is not None and root_ret is not None) else None

            paired_by_step[step].append({
                "d_cqi": d_cqi,
                "d_cqi_no_disc": d_cqi_no_disc,
                "funnel_disc": funnel_disc,
                "d_mal": d_mal,
                "d_bias": d_bias,
                "d_ew": d_ew,
                "d_ret": d_ret,
                "mem_ratio": mem_ratio,
                "sq_cqi": sq_cqi,
                "sq_mal": sq_mal,
                "root_cqi": root_cqi,
                "root_mal": root_mal,
            })
            total_paired_sequels += 1
            seq_deltas_cqi.append(d_cqi)
            seq_deltas_mal.append(d_mal)
            if best_seq is None or d_cqi > best_seq["d_cqi"]:
                best_seq = {"mal_id": int(sq.get("mal_id") or sq.get("id")), "en": sq.get("en"), "ru": sq.get("ru"), "depth": depth, "cqi": round(sq_cqi, 3), "mal": round(sq_mal, 2), "d_cqi": round(d_cqi, 3), "d_mal": round(d_mal, 3)}
            if worst_seq is None or d_cqi < worst_seq["d_cqi"]:
                worst_seq = {"mal_id": int(sq.get("mal_id") or sq.get("id")), "en": sq.get("en"), "ru": sq.get("ru"), "depth": depth, "cqi": round(sq_cqi, 3), "mal": round(sq_mal, 2), "d_cqi": round(d_cqi, 3), "d_mal": round(d_mal, 3)}

        mean_dc = statistics.mean(seq_deltas_cqi)
        mean_dm = statistics.mean(seq_deltas_mal)
        franchise_summaries.append({
            "franchise_id": fid,
            "root_mal_id": int(root_id),
            "root_en": root.get("en"),
            "root_ru": root.get("ru"),
            "root_year": root.get("year"),
            "root_members": int(root.get("members") or 0),
            "root_cqi": round(root_cqi, 3),
            "root_mal": round(root_mal, 2),
            "sequel_count": len(sequels),
            "mean_d_cqi": round(mean_dc, 3),
            "mean_d_mal": round(mean_dm, 3),
            "mean_d_bias": round(mean_dc - mean_dm, 3),
            "best_sequel": best_seq,
            "worst_sequel": worst_seq,
        })

    steps_order = ["S2 (d=1)", "S3 (d=2)", "S4+ (d≥3)"]
    step_rows: List[Dict[str, Any]] = []
    for st in steps_order:
        rows = paired_by_step.get(st) or []
        if not rows:
            continue
        dc_m, dc_lo, dc_hi = _boot_ci([r["d_cqi"] for r in rows], seed=42)
        dcx_m, dcx_lo, dcx_hi = _boot_ci([r["d_cqi_no_disc"] for r in rows], seed=45)
        dm_m, dm_lo, dm_hi = _boot_ci([r["d_mal"] for r in rows], seed=43)
        db_m, db_lo, db_hi = _boot_ci([r["d_bias"] for r in rows], seed=44)
        ew_vals = [r["d_ew"] for r in rows if r["d_ew"] is not None]
        ret_vals = [r["d_ret"] for r in rows if r["d_ret"] is not None]
        step_rows.append({
            "step": st,
            "n_pairs": len(rows),
            "mean_d_cqi": dc_m,
            "d_cqi_ci95": [dc_lo, dc_hi],
            "mean_funnel_discount": round(statistics.mean([r["funnel_disc"] for r in rows]), 3),
            "mean_d_cqi_ex_discount": dcx_m,
            "d_cqi_ex_discount_ci95": [dcx_lo, dcx_hi],
            "mean_d_mal": dm_m,
            "d_mal_ci95": [dm_lo, dm_hi],
            "mean_d_bias": db_m,
            "d_bias_ci95": [db_lo, db_hi],
            "mean_d_ew": round(statistics.mean(ew_vals), 3) if ew_vals else None,
            "mean_d_ret": round(statistics.mean(ret_vals), 2) if ret_vals else None,
            "median_mem_ratio": round(statistics.median([r["mem_ratio"] for r in rows]), 3),
            "pct_beat_root_cqi": round(100.0 * sum(1 for r in rows if r["d_cqi"] > 0) / len(rows), 1),
            "pct_beat_root_mal": round(100.0 * sum(1 for r in rows if r["d_mal"] > 0) / len(rows), 1),
            "abs_root_cqi_mean": round(statistics.mean([r["root_cqi"] for r in rows]), 3),
            "abs_seq_cqi_mean": round(statistics.mean([r["sq_cqi"] for r in rows]), 3),
            "abs_root_mal_mean": round(statistics.mean([r["root_mal"] for r in rows]), 3),
            "abs_seq_mal_mean": round(statistics.mean([r["sq_mal"] for r in rows]), 3),
        })

    all_rows = [r for st in steps_order for r in paired_by_step.get(st, [])]
    ov_dc, ov_dc_lo, ov_dc_hi = _boot_ci([r["d_cqi"] for r in all_rows], seed=101)
    ov_dcx, ov_dcx_lo, ov_dcx_hi = _boot_ci([r["d_cqi_no_disc"] for r in all_rows], seed=104)
    ov_dm, ov_dm_lo, ov_dm_hi = _boot_ci([r["d_mal"] for r in all_rows], seed=102)
    ov_db, ov_db_lo, ov_db_hi = _boot_ci([r["d_bias"] for r in all_rows], seed=103)

    # Multi-entry notable franchises for highlights (>=50k root members)
    notable = [f for f in franchise_summaries if f["root_members"] >= 50000]
    top_risers = sorted(notable, key=lambda x: x["mean_d_cqi"], reverse=True)[:10]
    top_decliners = sorted(notable, key=lambda x: x["mean_d_cqi"])[:10]
    deepest = sorted(franchise_summaries, key=lambda x: (-x["sequel_count"], -x["root_members"]))[:10]

    # Cohort retention slope check: does lower audience survival inflate MAL relative to CQI?
    funnel_buckets: List[Dict[str, Any]] = []
    for label, lo, hi in [("<35% survive", 0.0, 0.35), ("35–60%", 0.35, 0.60), ("60–85%", 0.60, 0.85), ("85%+", 0.85, 5.1)]:
        sub = [r for r in all_rows if lo <= r["mem_ratio"] < hi]
        if len(sub) < 10:
            continue
        funnel_buckets.append({
            "bucket": label,
            "n": len(sub),
            "mean_d_cqi": round(statistics.mean([r["d_cqi"] for r in sub]), 3),
            "mean_d_mal": round(statistics.mean([r["d_mal"] for r in sub]), 3),
            "mean_d_bias": round(statistics.mean([r["d_bias"] for r in sub]), 3),
        })

    out = {
        "schema": "franchise_sequel_decay_v1",
        "franchises_count": valid_franchises,
        "paired_sequels_count": total_paired_sequels,
        "overall_paired": {
            "n_pairs": len(all_rows),
            "mean_d_cqi": ov_dc,
            "d_cqi_ci95": [ov_dc_lo, ov_dc_hi],
            "mean_funnel_discount": round(statistics.mean([r["funnel_disc"] for r in all_rows]), 3),
            "mean_d_cqi_ex_discount": ov_dcx,
            "d_cqi_ex_discount_ci95": [ov_dcx_lo, ov_dcx_hi],
            "mean_d_mal": ov_dm,
            "d_mal_ci95": [ov_dm_lo, ov_dm_hi],
            "mean_d_bias": ov_db,
            "d_bias_ci95": [ov_db_lo, ov_db_hi],
            "pct_beat_root_cqi": round(100.0 * sum(1 for r in all_rows if r["d_cqi"] > 0) / max(1, len(all_rows)), 1),
            "pct_beat_root_mal": round(100.0 * sum(1 for r in all_rows if r["d_mal"] > 0) / max(1, len(all_rows)), 1),
        },
        "by_step": step_rows,
        "by_funnel_survival": funnel_buckets,
        "top_rising_franchises": top_risers,
        "top_declining_franchises": top_decliners,
        "longest_franchises": deepest,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] Franchise Sequel Decay: {valid_franchises} franchises, {total_paired_sequels} paired sequels")
    print(f"  Overall: dCQI={ov_dc:+.3f} (ex-disc={ov_dcx:+.3f}, mean_disc={out['overall_paired']['mean_funnel_discount']:.3f}) | dMAL={ov_dm:+.3f} | dBias={ov_db:+.3f}")
    for r in step_rows:
        print(f"  {r['step']:10s} n={r['n_pairs']:3d} dCQI={r['mean_d_cqi']:+.3f} (ex-disc={r['mean_d_cqi_ex_discount']:+.3f}, disc={r['mean_funnel_discount']:.3f}) dMAL={r['mean_d_mal']:+.3f} dBias={r['mean_d_bias']:+.3f}")


if __name__ == "__main__":
    main()
