"""Build paired before-vs-after audit impact report for v1.68.0."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
DATA = ROOT / "data"
OUT = PUB / "v168_audit_impact_report.json"


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        print("Usage: python scripts/build_v168_impact_report.py <before_catalog.json> <before_reading.json>", file=sys.stderr)
        sys.exit(1)

    b_cat: List[Dict[str, Any]] = _load(Path(sys.argv[1]))
    a_cat: List[Dict[str, Any]] = _load(PUB / "catalog_index.json")
    b_rd: List[Dict[str, Any]] = _load(Path(sys.argv[2]))
    a_rd: List[Dict[str, Any]] = _load(PUB / "reading_catalog.json")
    fm_rep = _load(DATA / "filmarks_v168_2020_2026_tail_report.json") if (DATA / "filmarks_v168_2020_2026_tail_report.json").exists() else {}
    ens = _load(DATA / "absa_ensemble_cache.json")

    def _stats(cat: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "total": len(cat),
            "obs": dict(sorted(Counter(str(len((x.get("cultural") or {}).get("observed_platforms") or [])) for x in cat).items())),
            "conf": dict(sorted(Counter(str(x.get("confidence_tier") or "none") for x in cat).items())),
            "absa_2m": sum(1 for x in cat if len(x.get("absa_models") or []) >= 2),
            "absa_0m": sum(1 for x in cat if len(x.get("absa_models") or []) == 0),
            "no_wl": sum(1 for x in cat if not x.get("why_loved") and not x.get("why_loved_en")),
        }

    def _rstats(rd: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "total": len(rd),
            "with_bgm": sum(1 for x in rd if (x.get("platforms") or {}).get("bangumi")),
            "with_md": sum(1 for x in rd if (x.get("platforms") or {}).get("mangadex")),
            "with_ru": sum(1 for x in rd if x.get("ru") and x.get("ru") != x.get("en")),
            "with_absa": sum(1 for x in rd if x.get("absa_models")),
            "low_conf": sum(1 for x in rd if x.get("confidence_tier") == "low"),
        }

    sb = _stats(b_cat)
    sa = _stats(a_cat)
    rb = _rstats(b_rd)
    ra = _rstats(a_rd)
    b_map = {str(x["mal_id"]): x for x in b_cat}

    gained_fm = 0
    gained_2m = 0
    shifts: List[Dict[str, Any]] = []
    for x in a_cat:
        mid = str(x["mal_id"])
        bx = b_map.get(mid)
        if not bx:
            continue
        obs_b = set((bx.get("cultural") or {}).get("observed_platforms") or [])
        obs_a = set((x.get("cultural") or {}).get("observed_platforms") or [])
        if "filmarks" in obs_a and "filmarks" not in obs_b:
            gained_fm += 1
        am_b = len(bx.get("absa_models") or [])
        am_a = len(x.get("absa_models") or [])
        if am_a >= 2 and am_b < 2:
            gained_2m += 1
        cb = round(float(bx.get("cqi_rank") or bx.get("cqi") or 0.0), 3)
        ca = round(float(x.get("cqi_rank") or x.get("cqi") or 0.0), 3)
        if abs(ca - cb) >= 0.005 or obs_a != obs_b or am_a != am_b:
            shifts.append(
                {
                    "mal_id": mid,
                    "en": x.get("en"),
                    "cqi_before": cb,
                    "cqi_after": ca,
                    "delta_cqi": round(ca - cb, 3),
                    "obs_before": len(obs_b),
                    "obs_after": len(obs_a),
                    "absa_before": am_b,
                    "absa_after": am_a,
                }
            )
    shifts.sort(key=lambda r: abs(r["delta_cqi"]), reverse=True)
    deltas = [r["delta_cqi"] for r in shifts]

    payload = {
        "schema": "v168_audit_impact_v1",
        "total_before": sb["total"],
        "total_after": sa["total"],
        "obs_before": sb["obs"],
        "obs_after": sa["obs"],
        "conf_before": sb["conf"],
        "conf_after": sa["conf"],
        "absa_2m_before": sb["absa_2m"],
        "absa_2m_after": sa["absa_2m"],
        "absa_0m_before": sb["absa_0m"],
        "absa_0m_after": sa["absa_0m"],
        "no_wl_before": sb["no_wl"],
        "no_wl_after": sa["no_wl"],
        "ensemble_dual_model_titles": int(ens.get("dual_model_titles") or 0),
        "ensemble_mean_aligned_mae": float(ens.get("mean_aligned_disagreement_mae") or 0.0),
        "newly_gained_2m_absa_titles": gained_2m,
        "newly_gained_filmarks_titles": gained_fm or int(fm_rep.get("matched") or 0),
        "newly_gained_anidb_titles": 0,
        "anidb_cooldown_note": "AniDB kept in cool-down in v1.68.0 after upstream HTTP 500 banned in v1.66.0.",
        "reading_before": rb,
        "reading_after": ra,
        "updated_titles_count": len(shifts),
        "mean_cqi_delta_on_updated": round(sum(deltas) / len(deltas), 4) if deltas else 0.0,
        "top_shifts": shifts[:25],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: "
        f"2M {sb['absa_2m']}->{sa['absa_2m']} (+{gained_2m}), "
        f"fm=+{payload['newly_gained_filmarks_titles']}, "
        f"reading bgm {rb['with_bgm']}->{ra['with_bgm']}, md {rb['with_md']}->{ra['with_md']}, "
        f"ru {rb['with_ru']}->{ra['with_ru']}, updated={len(shifts)}"
    )


if __name__ == "__main__":
    main()
