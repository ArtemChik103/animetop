"""
Build Length & Format Effect Report (1960-2026) from strictly observed catalog data.
Analyzes how anime format (TV, Movie, OVA, ONA, Special) and episode length bucket
correlate with Honest CQI, MAL score, Δ vs MAL, East-West z-gap, retention, and sequel share.
Writes public/data/length_format_report.json.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "length_format_report.json"


def _mean_or_none(vals: List[float], digits: int = 3) -> float | None:
    return round(statistics.mean(vals), digits) if vals else None


def _ep_bucket(row: Dict[str, Any]) -> str:
    fmt = str(row.get("format_type") or "tv_series").lower()
    eps = int(row.get("episodes") or 0)
    if fmt == "movie_special" and eps <= 1:
        return "Movie / 1-ep Special"
    if eps <= 0:
        return "Unknown"
    if eps == 1:
        return "1 ep"
    if eps <= 6:
        return "2-6 ep"
    if eps <= 13:
        return "7-13 ep (1 cour)"
    if eps <= 26:
        return "14-26 ep (2 cour)"
    if eps <= 52:
        return "27-52 ep"
    return "53+ ep"


def _agg(rows: List[Dict[str, Any]], label: str) -> Dict[str, Any]:
    cqi = [float(x.get("cqi_rank") if x.get("cqi_rank") is not None else (x.get("cqi") or 0)) for x in rows]
    mal = [float(x.get("mal_score") or 0) for x in rows if float(x.get("mal_score") or 0) > 0]
    deltas = [
        float(x.get("cqi_rank") if x.get("cqi_rank") is not None else (x.get("cqi") or 0)) - float(x["mal_score"])
        for x in rows
        if float(x.get("mal_score") or 0) > 0
    ]
    ew = [
        float(x["cultural"]["z_east"]) - float(x["cultural"]["z_west"])
        for x in rows
        if (x.get("cultural") or {}).get("z_east") is not None and (x.get("cultural") or {}).get("z_west") is not None
    ]
    ret = [
        float((x.get("retention") or {}).get("retention_rate"))
        for x in rows
        if (x.get("retention") or {}).get("retention_rate") is not None
        and float((x.get("retention") or {}).get("retention_rate")) > 0
    ]
    seq_n = sum(1 for x in rows if (x.get("sequel_info") or {}).get("is_sequel"))
    high_n = sum(1 for x in rows if x.get("confidence_tier") == "high")
    return {
        "bucket": label,
        "n": len(rows),
        "cqi_mean": _mean_or_none(cqi),
        "mal_mean": _mean_or_none(mal),
        "delta_mean": _mean_or_none(deltas),
        "ew_gap_mean": _mean_or_none(ew),
        "retention_mean": _mean_or_none(ret),
        "sequel_share_pct": round(100.0 * seq_n / max(1, len(rows)), 1),
        "high_conf_pct": round(100.0 * high_n / max(1, len(rows)), 1),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    by_fmt: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_len: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    tv_by_dec: Dict[str, List[float]] = defaultdict(list)

    for row in cat:
        fmt = str(row.get("format_type") or "TV").strip()
        if fmt:
            by_fmt[fmt].append(row)
        b = _ep_bucket(row)
        if b != "Unknown":
            by_len[b].append(row)
        yr = row.get("year")
        eps = int(row.get("episodes") or 0)
        if fmt.lower() in ("tv_series", "tv_ongoing") and yr and 1960 <= int(yr) <= 2026 and 1 <= eps <= 200:
            dec = f"{(int(yr) // 10) * 10}s"
            tv_by_dec[dec].append(float(eps))

    fmt_rows = [_agg(rows, lbl) for lbl, rows in sorted(by_fmt.items(), key=lambda kv: -len(kv[1])) if len(rows) >= 10]
    len_order = ["Movie / 1-ep Special", "1 ep", "2-6 ep", "7-13 ep (1 cour)", "14-26 ep (2 cour)", "27-52 ep", "53+ ep"]
    len_rows = [_agg(by_len[b], b) for b in len_order if len(by_len.get(b) or []) >= 10]

    # Standalone vs Sequel comparison
    stand = [x for x in cat if not (x.get("sequel_info") or {}).get("is_sequel")]
    seqs = [x for x in cat if (x.get("sequel_info") or {}).get("is_sequel")]

    tv_dec_rows = [
        {"decade": d, "n": len(tv_by_dec[d]), "mean_episodes": round(statistics.mean(tv_by_dec[d]), 2), "median_episodes": round(statistics.median(tv_by_dec[d]), 1)}
        for d in sorted(tv_by_dec.keys())
    ]

    out = {
        "schema": "length_format_effect_v1",
        "total_titles": len(cat),
        "by_format": fmt_rows,
        "by_length_bucket": len_rows,
        "standalone_vs_sequel": {
            "standalone": _agg(stand, "Standalone / Entry"),
            "sequel": _agg(seqs, "Sequel / Continuation"),
        },
        "tv_episodes_by_decade": tv_dec_rows,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Length & Format report: n={len(cat)}, formats={len(fmt_rows)}, buckets={len(len_rows)}")
    for r in len_rows:
        print(f"  {r['bucket']:18s} n={r['n']:4d} CQI={r['cqi_mean']:.3f} MAL={r['mal_mean']:.3f} Δ={r['delta_mean']:+.3f} E-W={r['ew_gap_mean']:+.3f} seq={r['sequel_share_pct']}%")


if __name__ == "__main__":
    main()
