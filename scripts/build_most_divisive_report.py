"""
Most Divisive & Culturally Polarizing Anime (1960-2026).
Combines observed East-West Z-gap (z_east - z_west), Qwen vs Gemini ABSA disagreement MAE,
and CQI_rank - MAL delta. Strictly real observed data — zero synthetic metrics.
Writes public/data/most_divisive_report.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "most_divisive_report.json"


def _slim(x: Dict[str, Any], ew_gap: float | None, pol_score: float) -> Dict[str, Any]:
    cult = x.get("cultural") or {}
    return {
        "mal_id": x.get("mal_id") or x.get("id"),
        "en": x.get("en"),
        "ru": x.get("ru") or "",
        "year": x.get("year"),
        "studio": x.get("studio"),
        "members": int(x.get("members") or 0),
        "mal_score": round(float(x.get("mal_score") or 0.0), 2),
        "cqi_rank": round(float(x.get("cqi_rank") or x.get("cqi") or 0.0), 3),
        "delta_cqi_mal": round(float(x.get("cqi_rank") or 0.0) - float(x.get("mal_score") or 0.0), 3),
        "east_minus_west": round(ew_gap, 3) if ew_gap is not None else None,
        "z_east": round(float(cult["z_east"]), 3) if cult.get("z_east") is not None else None,
        "z_west": round(float(cult["z_west"]), 3) if cult.get("z_west") is not None else None,
        "absa_mae": round(float(x["absa_disagreement"]), 3) if x.get("absa_disagreement") is not None else None,
        "divisiveness_index": round(pol_score, 3),
        "obs_platforms": len(cult.get("observed_platforms") or []),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    rows: List[Dict[str, Any]] = []
    scatter_pts: List[Dict[str, Any]] = []
    for x in cat:
        cult = x.get("cultural") or {}
        if cult.get("z_east") is None or cult.get("z_west") is None:
            continue
        if len(cult.get("observed_platforms") or []) < 3:
            continue
        ew = float(cult["z_east"]) - float(cult["z_west"])
        mae = float(x.get("absa_disagreement") or 0.0)
        # Composite divisiveness: combines cultural gap + cross-model review ambiguity
        div_idx = 0.65 * abs(ew) + 0.35 * mae
        rec = _slim(x, ew, div_idx)
        rows.append(rec)
        scatter_pts.append({
            "mal_id": rec["mal_id"],
            "en": rec["en"],
            "year": rec["year"],
            "ew": rec["east_minus_west"],
            "mae": rec["absa_mae"],
            "cqi": rec["cqi_rank"],
            "div": rec["divisiveness_index"],
        })

    # Keep notable titles (>=25k members) for spotlight lists so ultra-obscure 1-vote noise doesn't dominate
    notable = [r for r in rows if r["members"] >= 25_000]
    east_cult = sorted(notable, key=lambda r: -(r["east_minus_west"] or 0.0))[:12]
    west_hype = sorted(notable, key=lambda r: (r["east_minus_west"] or 0.0))[:12]
    most_divisive = sorted(notable, key=lambda r: -r["divisiveness_index"])[:15]
    top_absa_split = sorted([r for r in notable if r["absa_mae"] is not None], key=lambda r: -(r["absa_mae"] or 0.0))[:12]

    out = {
        "schema": "most_divisive_v1",
        "total_eligible": len(rows),
        "notable_members_min": 25_000,
        "notable_count": len(notable),
        "east_cult_classics": east_cult,
        "west_favored_outliers": west_hype,
        "most_divisive_overall": most_divisive,
        "highest_absa_disagreement": top_absa_split,
        # Top-60 highest divisiveness points for lightweight chart rendering
        "spotlight_scatter": sorted(scatter_pts, key=lambda p: -p["div"])[:60],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] Most Divisive Report: eligible={len(rows)}, notable={len(notable)}")
    print("  #1 East cult:", east_cult[0]["en"], f"E-W={east_cult[0]['east_minus_west']:+.3f}")
    print("  #1 West fav :", west_hype[0]["en"], f"E-W={west_hype[0]['east_minus_west']:+.3f}")
    print("  #1 Divisive :", most_divisive[0]["en"], f"div={most_divisive[0]['divisiveness_index']:.3f}")


if __name__ == "__main__":
    main()
