"""
Archive weekly top-250 Honest CQI rank snapshots into data/history/YYYY-WW.json
and emit public/data/rank_history_summary.json for longitudinal race/trajectory charts on /lab/.
Idempotent within the same ISO week (updates latest snapshot).
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
AT_PATH = BASE_DIR / "public" / "data" / "collections" / "all_time_top100.json"
HIST_DIR = BASE_DIR / "data" / "history"
OUT_SUMMARY = BASE_DIR / "public" / "data" / "rank_history_summary.json"


def main() -> None:
    if not AT_PATH.exists():
        print("all_time_top100.json missing; skipping history archive.")
        return
    HIST_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today()
    iso_y, iso_w, _ = today.isocalendar()
    week_id = f"{iso_y}-W{iso_w:02d}"
    items = json.loads(AT_PATH.read_text(encoding="utf-8"))
    snap = {
        "week": week_id,
        "date": today.isoformat(),
        "ranks": [
            {
                "mal_id": str(it.get("mal_id") or it.get("id")),
                "en": str(it.get("en") or ""),
                "rank": int(it.get("rank") or idx),
                "cqi_rank": round(float(it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi") or 0.0), 3),
            }
            for idx, it in enumerate(items, 1)
        ],
    }
    snap_path = HIST_DIR / f"{week_id}.json"
    snap_path.write_text(json.dumps(snap, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Build compact multi-week summary of Top-15 trajectories
    files = sorted(HIST_DIR.glob("20??-W??.json"))
    weeks: List[str] = []
    series_map: Dict[str, Dict[str, Any]] = {}
    for fp in files[-24:]:
        d = json.loads(fp.read_text(encoding="utf-8"))
        w = d.get("week") or fp.stem
        weeks.append(w)
        r_by_id = {str(r["mal_id"]): r for r in d.get("ranks") or []}
        for r in (d.get("ranks") or [])[:15]:
            mid = str(r["mal_id"])
            if mid not in series_map:
                series_map[mid] = {"mal_id": mid, "en": r.get("en", ""), "points": {}}
        for mid, entry in series_map.items():
            hit = r_by_id.get(mid)
            if hit:
                entry["points"][w] = {"rank": hit["rank"], "cqi_rank": hit["cqi_rank"]}

    summary = {
        "updated_at": today.isoformat(),
        "weeks_count": len(files),
        "weeks": weeks,
        "top_series": [
            {"mal_id": v["mal_id"], "en": v["en"], "points": v["points"]}
            for v in sorted(series_map.values(), key=lambda x: x["points"].get(weeks[-1], {}).get("rank", 999))[:15]
        ],
    }
    OUT_SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Archived {snap_path.name} ({len(snap['ranks'])} items); summary tracks {len(files)} week(s).")


if __name__ == "__main__":
    main()
