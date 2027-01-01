"""
Generate weekly Monday cron drift & Winter 2027 pre-flight health digest.
Verifies frozen SHA-256 baselines, checks coverage/rank deltas, and evaluates
Winter 2027 t0 vs v2_t0 once >=5 rated titles appear.
Writes public/data/cron_health_digest.json (compact summary) and optionally prints Markdown.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
DATA = ROOT / "data"
OUT = PUB / "cron_health_digest.json"


def _load(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    sys.path.insert(0, str(ROOT / "scripts"))
    import verify_winter_2027_readiness as wr

    hashes = wr.verify_frozen_baselines()
    today = datetime.date.today()
    days_to_switch = (datetime.date(2027, 1, 8) - today).days
    days_to_start = (datetime.date(2027, 1, 15) - today).days

    rank_diff = _load(PUB / "rank_diff.json", {})
    winter_eval = _load(DATA / "winter_2027_eval_report.json", {})
    winter_radar = _load(PUB / "winter_2027_radar.json", {})
    reading_mf = _load(PUB / "reading_manifest.json", {})
    pkg = _load(ROOT / "package.json", {})

    risers = [r for r in (rank_diff.get("risers") or []) if int(r.get("rank_delta") or 0) > 0]
    fallers = [r for r in (rank_diff.get("fallers") or []) if int(r.get("rank_delta") or 0) < 0]

    radar_items = winter_radar.get("items") or []
    rated_n = sum(1 for x in radar_items if (x.get("mal_score") or 0) > 0 or (x.get("anilist_score") or 0) > 0)
    h2h = winter_eval.get("head_to_head") or {}

    digest: Dict[str, Any] = {
        "schema": "cron_health_digest_v1",
        "generated_at": today.isoformat(),
        "version": str(pkg.get("version") or "unknown"),
        "countdown": {
            "winter_2027_auto_switch_date": "2027-01-08",
            "days_to_auto_switch": max(0, days_to_switch),
            "winter_2027_season_start_date": "2027-01-15",
            "days_to_season_start": max(0, days_to_start),
        },
        "baselines_ok": all(v.get("matched") for v in hashes.values()),
        "baselines": {k: {"sha256_prefix": v["sha256"][:12], "matched": v["matched"]} for k, v in hashes.items()},
        "catalog": {
            "tracked_titles": int(rank_diff.get("tracked_titles") or 0),
            "risers_count": len(risers),
            "fallers_count": len(fallers),
            "reading_total": int(reading_mf.get("total_titles") or reading_mf.get("total") or 0),
            "reading_multi_platform": int(
                reading_mf.get("multi_platform_titles") or reading_mf.get("multi_platform_count") or 0
            ),
        },
        "winter_2027": {
            "status": winter_eval.get("status", "pending_airing"),
            "radar_tracked": len(radar_items),
            "rated_titles": rated_n,
            "ready_for_eval": rated_n >= 5,
            "head_to_head_leader": h2h.get("leader"),
            "t0_rmse": (h2h.get("t0") or {}).get("rmse"),
            "v2_t0_rmse": (h2h.get("v2_t0") or {}).get("rmse"),
        },
    }
    OUT.write_text(json.dumps(digest, ensure_ascii=False, indent=2), encoding="utf-8")

    md = (
        f"## Monday Cron Health Digest ({today.isoformat()}, v{digest['version']})\n"
        f"- **Frozen baselines SHA-256:** `{'OK' if digest['baselines_ok'] else 'MISMATCH'}` "
        f"(t0 `{digest['baselines']['winter_t0']['sha256_prefix']}…`, "
        f"v2 `{digest['baselines']['winter_v2_t0']['sha256_prefix']}…`, "
        f"spring `{digest['baselines']['spring_t0']['sha256_prefix']}…`)\n"
        f"- **Winter 2027 countdown:** auto-switch `T-{digest['countdown']['days_to_auto_switch']}d` (2027-01-08), "
        f"season start `T-{digest['countdown']['days_to_season_start']}d` (2027-01-15), "
        f"radar `{len(radar_items)}` tracked / `{rated_n}` rated\n"
        f"- **Movers:** `{len(risers)}` risers, `{len(fallers)}` fallers "
        f"across `{digest['catalog']['tracked_titles']}` tracked anime\n"
    )
    if "--markdown" in sys.argv:
        print(md)
    else:
        print(
            f"[OK] Cron digest saved: baselines_ok={digest['baselines_ok']}, "
            f"auto_switch=T-{digest['countdown']['days_to_auto_switch']}d, "
            f"rated={rated_n}/{len(radar_items)}, movers=+{len(risers)}/-{len(fallers)}"
        )


if __name__ == "__main__":
    main()
