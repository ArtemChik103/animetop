"""Build Reading Edition status bias & East-West decade shift audit (v1.74.0).

Tests two empirical questions across the 1,024-title Reading Edition:
1. Does Reading Edition show the same 1990s->2020s East-West cultural Z-gap flip
   observed in Anime (east_west_decade_shift.json), or do print/web formats behave differently?
2. Is there a statistically significant status bias (FINISHED vs RELEASING vs CANCELLED)
   in CQI, reference score, delta_vs_ref, and East-West gap (2,000x seeded bootstrap CIs)?
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
READING_PATH = ROOT / "public" / "data" / "reading_catalog.json"
OUT_PATH = ROOT / "public" / "data" / "reading_status_and_decade_shift.json"

BOOT_ITERS = 2000
DECADES: Tuple[Tuple[str, int, int], ...] = (
    ("<=1989", 1900, 1989),
    ("1990s", 1990, 1999),
    ("2000s", 2000, 2009),
    ("2010s", 2010, 2019),
    ("2020s", 2020, 2029),
)


def _boot_mean(vals: Sequence[float], rng: random.Random) -> Dict[str, Any]:
    n = len(vals)
    if n == 0:
        return {"n": 0, "mean": 0.0, "ci95": [0.0, 0.0]}
    mu = sum(vals) / n
    if n == 1:
        return {"n": 1, "mean": round(mu, 4), "ci95": [round(mu, 4), round(mu, 4)]}
    samples = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT_ITERS))
    return {
        "n": n,
        "mean": round(mu, 4),
        "ci95": [round(samples[int(0.025 * BOOT_ITERS)], 4), round(samples[int(0.975 * BOOT_ITERS)], 4)],
    }


def _boot_diff(a: Sequence[float], b: Sequence[float], rng: random.Random) -> Dict[str, Any]:
    na, nb = len(a), len(b)
    if na == 0 or nb == 0:
        return {"diff": 0.0, "ci95": [0.0, 0.0], "significant_95": False}
    diff = (sum(a) / na) - (sum(b) / nb)
    samples = sorted(
        (sum(a[rng.randrange(na)] for _ in range(na)) / na)
        - (sum(b[rng.randrange(nb)] for _ in range(nb)) / nb)
        for _ in range(BOOT_ITERS)
    )
    lo = samples[int(0.025 * BOOT_ITERS)]
    hi = samples[int(0.975 * BOOT_ITERS)]
    return {
        "diff": round(diff, 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "significant_95": bool(lo > 0 or hi < 0),
    }


def main() -> None:
    raw = json.loads(READING_PATH.read_text(encoding="utf-8"))
    items = raw.get("items") if isinstance(raw, dict) else list(raw)
    rng = random.Random(1740)

    # 1. East-West Z-gap by decade
    ew_by_decade: List[Dict[str, Any]] = []
    ew_raw_dec: Dict[str, List[float]] = {}
    for lbl, lo, hi in DECADES:
        ew_vals: List[float] = []
        manga_ew: List[float] = []
        cqi_vals: List[float] = []
        for it in items:
            yr = it.get("year")
            if not yr or not (lo <= int(yr) <= hi):
                continue
            if it.get("cqi_rank") is not None:
                cqi_vals.append(float(it["cqi_rank"]))
            ez, wz = it.get("east_z"), it.get("west_z")
            if ez is not None and wz is not None:
                gap = float(ez) - float(wz)
                ew_vals.append(gap)
                if it.get("reading_category") == "manga":
                    manga_ew.append(gap)
        ew_raw_dec[lbl] = ew_vals
        st_all = _boot_mean(ew_vals, rng)
        st_mg = _boot_mean(manga_ew, rng)
        east_pct = round(100.0 * sum(1 for v in ew_vals if v > 0) / len(ew_vals), 1) if ew_vals else 0.0
        ew_by_decade.append({
            "decade": lbl,
            "n_dated": len(cqi_vals),
            "ew_all": st_all,
            "ew_manga_only": st_mg,
            "east_higher_pct": east_pct,
        })

    shift_2020s_vs_1990s = _boot_diff(ew_raw_dec.get("2020s", []), ew_raw_dec.get("1990s", []), rng)
    shift_2020s_vs_2000s = _boot_diff(ew_raw_dec.get("2020s", []), ew_raw_dec.get("2000s", []), rng)

    # 2. Completion status bias (FINISHED vs RELEASING vs CANCELLED)
    status_groups: Dict[str, List[Dict[str, Any]]] = {"FINISHED": [], "RELEASING": [], "CANCELLED": []}
    for it in items:
        s = str(it.get("status") or "").upper()
        if s in status_groups:
            status_groups[s].append(it)

    by_status: List[Dict[str, Any]] = []
    for st_name in ("FINISHED", "RELEASING", "CANCELLED"):
        grp = status_groups[st_name]
        cqi_v = [float(x["cqi_rank"]) for x in grp if x.get("cqi_rank") is not None]
        ref_v = [float(x["ref_score"]) for x in grp if x.get("ref_score") is not None]
        dlt_v = [float(x["delta_vs_ref"]) for x in grp if x.get("delta_vs_ref") is not None]
        ew_v = [float(x["east_z"]) - float(x["west_z"]) for x in grp if x.get("east_z") is not None and x.get("west_z") is not None]
        by_status.append({
            "status": st_name,
            "n": len(grp),
            "cqi_rank": _boot_mean(cqi_v, rng),
            "ref_score": _boot_mean(ref_v, rng),
            "delta_vs_ref": _boot_mean(dlt_v, rng),
            "east_minus_west": _boot_mean(ew_v, rng),
        })

    fin_cqi = [float(x["cqi_rank"]) for x in status_groups["FINISHED"] if x.get("cqi_rank") is not None]
    rel_cqi = [float(x["cqi_rank"]) for x in status_groups["RELEASING"] if x.get("cqi_rank") is not None]
    fin_ew = [float(x["east_z"]) - float(x["west_z"]) for x in status_groups["FINISHED"] if x.get("east_z") is not None and x.get("west_z") is not None]
    rel_ew = [float(x["east_z"]) - float(x["west_z"]) for x in status_groups["RELEASING"] if x.get("east_z") is not None and x.get("west_z") is not None]
    fin_ref = [float(x["ref_score"]) for x in status_groups["FINISHED"] if x.get("ref_score") is not None]
    rel_ref = [float(x["ref_score"]) for x in status_groups["RELEASING"] if x.get("ref_score") is not None]

    # Within-manga control (avoids mixing manhwa/manhua ongoing share!)
    fin_mg_cqi = [float(x["cqi_rank"]) for x in status_groups["FINISHED"] if x.get("reading_category") == "manga" and x.get("cqi_rank") is not None]
    rel_mg_cqi = [float(x["cqi_rank"]) for x in status_groups["RELEASING"] if x.get("reading_category") == "manga" and x.get("cqi_rank") is not None]

    # Format x status breakdown
    cats = ("manga", "light_novel", "manhwa", "manhua", "web_novel")
    by_category_status: List[Dict[str, Any]] = []
    for cat in cats:
        fin = [float(x["cqi_rank"]) for x in status_groups["FINISHED"] if x.get("reading_category") == cat and x.get("cqi_rank") is not None]
        rel = [float(x["cqi_rank"]) for x in status_groups["RELEASING"] if x.get("reading_category") == cat and x.get("cqi_rank") is not None]
        by_category_status.append({
            "category": cat,
            "finished_n": len(fin),
            "finished_cqi": round(sum(fin) / len(fin), 3) if fin else None,
            "releasing_n": len(rel),
            "releasing_cqi": round(sum(rel) / len(rel), 3) if rel else None,
            "diff_releasing_minus_finished": round((sum(rel) / len(rel)) - (sum(fin) / len(fin)), 3) if (fin and rel) else None,
        })

    out = {
        "schema": "reading_status_and_decade_shift_v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bootstrap_iters": BOOT_ITERS,
        "total_titles": len(items),
        "titles_with_ew": sum(1 for x in items if x.get("east_z") is not None and x.get("west_z") is not None),
        "ew_by_decade": ew_by_decade,
        "ew_shift_2020s_vs_1990s": shift_2020s_vs_1990s,
        "ew_shift_2020s_vs_2000s": shift_2020s_vs_2000s,
        "by_status": by_status,
        "releasing_minus_finished": {
            "cqi_rank": _boot_diff(rel_cqi, fin_cqi, rng),
            "ref_score": _boot_diff(rel_ref, fin_ref, rng),
            "east_minus_west": _boot_diff(rel_ew, fin_ew, rng),
            "manga_only_cqi_rank": _boot_diff(rel_mg_cqi, fin_mg_cqi, rng),
        },
        "by_category_status": by_category_status,
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] Wrote {OUT_PATH.relative_to(ROOT)}: n={len(items)}, ew={out['titles_with_ew']}")
    print("  EW 2020s-1990s:", shift_2020s_vs_1990s)
    print("  REL-FIN cqi:", out["releasing_minus_finished"]["cqi_rank"], "manga_only:", out["releasing_minus_finished"]["manga_only_cqi_rank"])
    print("  REL-FIN ref:", out["releasing_minus_finished"]["ref_score"], "ew:", out["releasing_minus_finished"]["east_minus_west"])


if __name__ == "__main__":
    main()
