"""
Maintains data/rank_snapshot.json and emits public/data/rank_diff.json
showing weekly rank movers (↑/↓) across All-Time Top-250.
Run after build_all_collections.py (also wired into refresh-data.yml).
"""

from __future__ import annotations

import datetime
import json
import os
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AT_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")
SNAP_PATH = os.path.join(BASE_DIR, "data", "rank_snapshot.json")
DIFF_PATH = os.path.join(BASE_DIR, "public", "data", "rank_diff.json")


def main() -> None:
    if not os.path.exists(AT_PATH):
        print("all_time_top100.json missing; skipping rank snapshot.")
        return

    items = json.load(open(AT_PATH, encoding="utf-8"))
    cur_map: Dict[str, Dict[str, Any]] = {}
    for idx, it in enumerate(items, 1):
        mid = str(it.get("mal_id") or it.get("id") or "")
        if not mid:
            continue
        cur_map[mid] = {
            "rank": int(it.get("rank") or idx),
            "cqi_rank": round(float(it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi") or 0.0), 3),
            "en": str(it.get("en") or ""),
            "ru": str(it.get("ru") or ""),
        }

    prev_snap: Dict[str, Any] = {}
    if os.path.exists(SNAP_PATH):
        try:
            prev_snap = json.load(open(SNAP_PATH, encoding="utf-8"))
        except Exception:
            prev_snap = {}

    prev_map: Dict[str, Dict[str, Any]] = prev_snap.get("ranks") or {}
    movers_up: List[Dict[str, Any]] = []
    movers_down: List[Dict[str, Any]] = []
    tie_shuffles = 0
    if prev_map:
        for mid, cur in cur_map.items():
            old = prev_map.get(mid)
            if not old:
                continue
            r_delta = int(old["rank"]) - int(cur["rank"])
            s_delta = round(float(cur["cqi_rank"]) - float(old.get("cqi_rank") or 0.0), 3)
            # Filter out pure tie-break rank reshuffles where score barely moved
            if abs(s_delta) < 0.005:
                if r_delta != 0:
                    tie_shuffles += 1
                continue
            entry = {
                "mal_id": mid,
                "en": cur["en"],
                "ru": cur["ru"],
                "rank": cur["rank"],
                "prev_rank": old["rank"],
                "rank_delta": r_delta,
                "score_delta": s_delta,
            }
            if s_delta > 0:
                movers_up.append(entry)
            else:
                movers_down.append(entry)

    movers_up.sort(key=lambda x: (-x["score_delta"], -x["rank_delta"]))
    movers_down.sort(key=lambda x: (x["score_delta"], x["rank_delta"]))

    today = datetime.date.today().isoformat()
    diff_payload = {
        "updated_at": today,
        "previous_snapshot_at": prev_snap.get("snapshot_at"),
        "tracked_titles": len(cur_map),
        "tie_shuffles_filtered": tie_shuffles,
        "risers": movers_up[:6],
        "fallers": movers_down[:6],
    }

    with open(DIFF_PATH, "w", encoding="utf-8") as f:
        json.dump(diff_payload, f, ensure_ascii=False, indent=2)

    # Save baseline snapshot only when absent, when --force-snapshot is passed,
    # or when --update is passed AND the previous baseline is at least 6 days old
    # (prevents same-day manual rebuilds from overwriting weekly movers).
    import sys

    prev_date_raw = str(prev_snap.get("snapshot_at") or "")
    days_since_prev = 999
    if prev_date_raw:
        try:
            days_since_prev = (datetime.date.today() - datetime.date.fromisoformat(prev_date_raw[:10])).days
        except ValueError:
            days_since_prev = 999

    should_rotate = (
        not prev_map
        or "--force-snapshot" in sys.argv
        or ("--update" in sys.argv and days_since_prev >= 6)
    )
    if should_rotate:
        snap_payload = {"snapshot_at": today, "ranks": cur_map}
        with open(SNAP_PATH, "w", encoding="utf-8") as f:
            json.dump(snap_payload, f, ensure_ascii=False, separators=(",", ":"))
        print(f"Updated rank_snapshot.json ({len(cur_map)} titles) & rank_diff.json (up={len(movers_up)}, down={len(movers_down)}, prev_age={days_since_prev}d)")
    else:
        print(f"Emitted rank_diff.json (up={len(movers_up)}, down={len(movers_down)}) keeping baseline snapshot from {prev_snap.get('snapshot_at')} (age={days_since_prev}d < 6d)")


if __name__ == "__main__":
    main()
