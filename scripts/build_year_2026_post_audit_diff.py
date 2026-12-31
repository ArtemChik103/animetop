"""
Read-only comparison of the immutable frozen `public/data/retro_2026_final_snapshot.json`
against the current audited `public/data/collections/year_2026.json`.

NEVER modifies `retro_2026_final_snapshot.json` or any `*_t0.json`.
Emits `public/data/year_2026_post_audit_diff.json` documenting every Top-10 shift,
entry, exit, and CQI change caused by v1.63-v1.67 East-platform dedup & backfills.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
DATA = ROOT / "data"
SNAP_PATH = PUB / "retro_2026_final_snapshot.json"
Y26_PATH = PUB / "collections" / "year_2026.json"
DEDUP_PATH = DATA / "anime_bangumi_dedup_report.json"
FM_REP_165 = DATA / "filmarks_obs4_recovery_report.json"
FM_REP_167 = DATA / "filmarks_v167_2020_2026_report.json"
OUT_PATH = PUB / "year_2026_post_audit_diff.json"


def _load_opt(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    snap = json.loads(SNAP_PATH.read_text(encoding="utf-8"))
    y26: List[Dict[str, Any]] = json.loads(Y26_PATH.read_text(encoding="utf-8"))
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    ver = str(pkg.get("version") or "unknown")

    dedup_rep = _load_opt(DEDUP_PATH, {})
    dropped_bgm = {str(x) for x in (dedup_rep.get("dropped_mal_ids") or [])}
    fm_165 = {str(x.get("mal_id")) for x in (_load_opt(FM_REP_165, {}).get("items") or []) if x.get("mal_id")}
    fm_167 = {str(x.get("mal_id")) for x in (_load_opt(FM_REP_167, {}).get("items") or []) if x.get("mal_id")}

    frozen_top10 = snap.get("year_2026_top10") or []
    frozen_rank_by_id = {str(r["mal_id"]): int(r["rank"]) for r in frozen_top10}
    frozen_row_by_id = {str(r["mal_id"]): r for r in frozen_top10}

    cur_rank_by_id = {str(r.get("mal_id") or r.get("id")): i + 1 for i, r in enumerate(y26)}
    cur_row_by_id = {str(r.get("mal_id") or r.get("id")): r for r in y26}

    cur_top10_rows: List[Dict[str, Any]] = []
    moved_positions = 0
    for idx, cur in enumerate(y26[:10], 1):
        mid = str(cur.get("mal_id") or cur.get("id"))
        f_rank = frozen_rank_by_id.get(mid)
        f_row = frozen_row_by_id.get(mid)
        cur_cqi = round(float(cur.get("cqi_rank") or cur.get("cqi") or 0.0), 3)
        f_cqi = round(float(f_row.get("cqi_rank") or f_row.get("cqi") or 0.0), 3) if f_row else None
        if f_rank != idx:
            moved_positions += 1
        flags: List[str] = []
        if mid in dropped_bgm:
            flags.append("bangumi_dedup_unlinked")
        if mid in fm_165:
            flags.append("filmarks_v165_backfill")
        if mid in fm_167:
            flags.append("filmarks_v167_backfill")
        cur_top10_rows.append(
            {
                "current_rank": idx,
                "frozen_rank": f_rank,
                "rank_delta": (f_rank - idx) if f_rank is not None else None,
                "status": "new_entry" if f_rank is None else ("unchanged" if f_rank == idx else "shifted"),
                "mal_id": int(mid) if mid.isdigit() else mid,
                "en": cur.get("en"),
                "current_cqi_rank": cur_cqi,
                "frozen_cqi_rank": f_cqi,
                "cqi_delta": round(cur_cqi - f_cqi, 3) if f_cqi is not None else None,
                "mal_score": round(float(cur.get("mal_score") or 0.0), 2),
                "confidence_tier": cur.get("confidence_tier"),
                "observed_platforms": (cur.get("cultural") or {}).get("observed_platforms") or [],
                "audit_flags": flags,
            }
        )

    exited: List[Dict[str, Any]] = []
    for f_row in frozen_top10:
        mid = str(f_row["mal_id"])
        new_rank = cur_rank_by_id.get(mid)
        if new_rank is not None and new_rank <= 10:
            continue
        cur = cur_row_by_id.get(mid) or {}
        cur_cqi = round(float(cur.get("cqi_rank") or cur.get("cqi") or 0.0), 3) if cur else None
        f_cqi = round(float(f_row.get("cqi_rank") or f_row.get("cqi") or 0.0), 3)
        flags = []
        if mid in dropped_bgm:
            flags.append("bangumi_dedup_unlinked")
        if mid in fm_165:
            flags.append("filmarks_v165_backfill")
        if mid in fm_167:
            flags.append("filmarks_v167_backfill")
        exited.append(
            {
                "frozen_rank": int(f_row["rank"]),
                "current_rank": new_rank,
                "rank_delta": (int(f_row["rank"]) - new_rank) if new_rank is not None else None,
                "mal_id": int(mid) if mid.isdigit() else mid,
                "en": f_row.get("en"),
                "frozen_cqi_rank": f_cqi,
                "current_cqi_rank": cur_cqi,
                "cqi_delta": round(cur_cqi - f_cqi, 3) if cur_cqi is not None else None,
                "observed_platforms": (cur.get("cultural") or {}).get("observed_platforms") or [],
                "audit_flags": flags,
            }
        )

    payload = {
        "schema": "year_2026_post_audit_diff_v1",
        "compared_at": datetime.date.today().isoformat(),
        "current_version": ver,
        "frozen_snapshot_file": "public/data/retro_2026_final_snapshot.json",
        "frozen_at": snap.get("frozen_at"),
        "frozen_snapshot_sha256": snap.get("snapshot_sha256"),
        "frozen_year_2026_count": int(snap.get("year_2026_count") or 0),
        "current_year_2026_count": len(y26),
        "top1_unchanged": bool(frozen_top10 and y26 and str(frozen_top10[0]["mal_id"]) == str(y26[0].get("mal_id") or y26[0].get("id"))),
        "top10_positions_changed": moved_positions,
        "top10_entries_count": sum(1 for r in cur_top10_rows if r["status"] == "new_entry"),
        "top10_exits_count": len(exited),
        "summary_note": (
            "Immutable retro_2026_final_snapshot.json is preserved unmodified. "
            "Shifts reflect v1.63-v1.67 East-platform deduplication (182 shared bangumi_id links removed), "
            "new unique Bangumi/Filmarks/AniDB observations, and refreshed blind 2-model ABSA."
        ),
        "current_top10_vs_frozen": cur_top10_rows,
        "exited_from_top10": exited,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[OK] Wrote {OUT_PATH.relative_to(ROOT)}: "
        f"top1_unchanged={payload['top1_unchanged']}, shifted={moved_positions}/10, "
        f"entries={payload['top10_entries_count']}, exits={payload['top10_exits_count']}"
    )


if __name__ == "__main__":
    main()
