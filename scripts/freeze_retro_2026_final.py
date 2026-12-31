"""
Freeze the official End-of-Year 2026 Final Snapshot (`public/data/retro_2026_final_snapshot.json`)
with a canonical SHA-256 integrity hash over `public/data/retro_2026_report.json` +
summary stats from `season_2026_*` and `year_2026.json`.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "retro_2026_final_snapshot.json"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if OUT.exists() and "--force" not in sys.argv:
        print(f"[SKIP] {OUT.relative_to(ROOT)} is already frozen (pass --force only to recreate baseline).")
        return
    retro = json.loads((PUB / "retro_2026_report.json").read_text(encoding="utf-8"))
    yr26 = json.loads((PUB / "collections" / "year_2026.json").read_text(encoding="utf-8"))
    payload = {
        "schema": "retro_2026_final_snapshot_v1",
        "frozen_at": datetime.date.today().isoformat(),
        "year_2026_count": len(yr26),
        "year_2026_top10": [
            {
                "rank": i + 1,
                "mal_id": x.get("mal_id") or x.get("id"),
                "en": x.get("en"),
                "cqi_rank": round(float(x.get("cqi_rank") or x.get("cqi") or 0.0), 3),
                "mal_score": round(float(x.get("mal_score") or 0.0), 2),
                "delta": round(float(x.get("delta") or 0.0), 3),
                "confidence_tier": x.get("confidence_tier"),
            }
            for i, x in enumerate(yr26[:10])
        ],
        "retro_report_sha256": hashlib.sha256(
            json.dumps(retro, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "seasons_summary": [
            {
                "season": s.get("label") or s.get("id") or s.get("season"),
                "top1_overall": (s.get("top_title") or {}).get("en"),
                "top1_newcomer": (s.get("top_new_title") or {}).get("en"),
            }
            for s in (retro.get("seasons") or [])
        ],
    }
    canon = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload["snapshot_sha256"] = hashlib.sha256(canon).hexdigest()
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Froze 2026 Final Snapshot -> {OUT.relative_to(ROOT)} (sha256={payload['snapshot_sha256'][:12]}..., top1={payload['year_2026_top10'][0]['en']})")


if __name__ == "__main__":
    main()
