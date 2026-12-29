"""
Compute decade-level score inflation across MAL, AniList, Bangumi, AniDB, Filmarks vs Honest CQI.
Outputs public/data/decade_inflation_report.json using all 3,835 catalog entries (observed-only).
"""

from __future__ import annotations

import json
import os
import statistics
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
OUT_PATH = BASE_DIR / "public" / "data" / "decade_inflation_report.json"
DECADES = (1960, 1970, 1980, 1990, 2000, 2010, 2020)


def _mean_opt(vals: List[float]) -> float | None:
    return round(statistics.mean(vals), 3) if vals else None


def main() -> None:
    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for dec in DECADES:
        bucket = [x for x in catalog if dec <= int(x.get("year") or 0) <= dec + 9]
        if not bucket:
            continue
        mal_v = [float(x["mal_score"]) for x in bucket if x.get("mal_score") is not None]
        al_v = [float((x.get("cultural") or {})["anilist"]) for x in bucket if (x.get("cultural") or {}).get("anilist") is not None]
        bgm_v = [float((x.get("cultural") or {})["bangumi"]) for x in bucket if (x.get("cultural") or {}).get("bangumi") is not None]
        adb_v = [float((x.get("cultural") or {})["anidb"]) for x in bucket if (x.get("cultural") or {}).get("anidb") is not None]
        fm_v = [float((x.get("cultural") or {})["filmarks"]) for x in bucket if (x.get("cultural") or {}).get("filmarks") is not None]
        cqi_v = [float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x["cqi"]) for x in bucket if (x.get("cqi_rank") is not None or x.get("cqi") is not None)]
        delta_v = [float(x["delta"]) for x in bucket if x.get("delta") is not None]
        rows.append({
            "decade": f"{dec}s",
            "n": len(bucket),
            "mal_mean": _mean_opt(mal_v),
            "anilist_mean": _mean_opt(al_v),
            "bangumi_mean": _mean_opt(bgm_v),
            "anidb_mean": _mean_opt(adb_v),
            "filmarks_mean": _mean_opt(fm_v),
            "filmarks_mean_10": round(statistics.mean(fm_v) * 2.0, 3) if fm_v else None,
            "cqi_mean": _mean_opt(cqi_v),
            "mean_delta": _mean_opt(delta_v),
            "share_high_conf_pct": round(100.0 * sum(1 for x in bucket if x.get("confidence_tier") == "high") / len(bucket), 1),
        })

    mal_range = [r["mal_mean"] for r in rows if r["mal_mean"] is not None]
    cqi_range = [r["cqi_mean"] for r in rows if r["cqi_mean"] is not None]
    out = {
        "total_titles": len(catalog),
        "mal_spread_decades": round(max(mal_range) - min(mal_range), 3) if mal_range else 0.0,
        "cqi_spread_decades": round(max(cqi_range) - min(cqi_range), 3) if cqi_range else 0.0,
        "peak_mal_decade": max(rows, key=lambda r: r["mal_mean"] or -1)["decade"] if rows else None,
        "peak_cqi_decade": max(rows, key=lambda r: r["cqi_mean"] or -1)["decade"] if rows else None,
        "rows": rows,
    }
    tmp = str(OUT_PATH) + ".tmp"
    Path(tmp).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Decade inflation report ({len(catalog)} titles, {len(rows)} decades) -> {OUT_PATH.name}")
    for r in rows:
        print(f"  {r['decade']}: n={r['n']:4d} MAL={r['mal_mean']} AL={r['anilist_mean']} BGM={r['bangumi_mean']} FMx2={r['filmarks_mean_10']} CQI={r['cqi_mean']} Δ={r['mean_delta']:+.3f}")


if __name__ == "__main__":
    main()
