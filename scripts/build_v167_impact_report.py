"""Build paired before-vs-after audit impact report for v1.67.0."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
DATA = ROOT / "data"
OUT = PUB / "v167_audit_impact_report.json"


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    before_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not before_path or not before_path.exists():
        print("Usage: python scripts/build_v167_impact_report.py <before_catalog_index.json>", file=sys.stderr)
        sys.exit(1)

    before_cat: List[Dict[str, Any]] = _load(before_path)
    after_cat: List[Dict[str, Any]] = _load(PUB / "catalog_index.json")
    fm_rep = _load(DATA / "filmarks_v167_2020_2026_report.json") if (DATA / "filmarks_v167_2020_2026_report.json").exists() else {}
    ens = _load(DATA / "absa_ensemble_cache.json")

    def _stats(cat: List[Dict[str, Any]]) -> Dict[str, Any]:
        obs = Counter(str(len((x.get("cultural") or {}).get("observed_platforms") or [])) for x in cat)
        conf = Counter(str(x.get("confidence_tier") or "none") for x in cat)
        m2 = sum(1 for x in cat if len(x.get("absa_models") or []) >= 2)
        m0 = sum(1 for x in cat if len(x.get("absa_models") or []) == 0)
        no_wl = sum(1 for x in cat if not x.get("why_loved") and not x.get("why_loved_en"))
        no_wl_en = sum(1 for x in cat if not x.get("why_loved_en"))
        return {
            "total": len(cat),
            "obs": dict(sorted(obs.items())),
            "conf": dict(sorted(conf.items())),
            "absa_2m": m2,
            "absa_0m": m0,
            "no_wl": no_wl,
            "no_wl_en": no_wl_en,
        }

    st_b = _stats(before_cat)
    st_a = _stats(after_cat)
    b_map = {str(x["mal_id"]): x for x in before_cat}
    shifts: List[Dict[str, Any]] = []
    gained_fm = 0
    gained_2m = 0
    for x in after_cat:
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
        c_b = round(float(bx.get("cqi_rank") or bx.get("cqi") or 0.0), 3)
        c_a = round(float(x.get("cqi_rank") or x.get("cqi") or 0.0), 3)
        if abs(c_a - c_b) >= 0.005 or obs_a != obs_b or am_a != am_b:
            shifts.append(
                {
                    "mal_id": mid,
                    "en": x.get("en"),
                    "cqi_before": c_b,
                    "cqi_after": c_a,
                    "delta_cqi": round(c_a - c_b, 3),
                    "obs_before": len(obs_b),
                    "obs_after": len(obs_a),
                    "absa_before": am_b,
                    "absa_after": am_a,
                }
            )

    shifts.sort(key=lambda r: abs(r["delta_cqi"]), reverse=True)
    updated_deltas = [r["delta_cqi"] for r in shifts]
    payload = {
        "schema": "v167_audit_impact_v1",
        "total_before": st_b["total"],
        "total_after": st_a["total"],
        "obs_before": st_b["obs"],
        "obs_after": st_a["obs"],
        "conf_before": st_b["conf"],
        "conf_after": st_a["conf"],
        "absa_2m_before": st_b["absa_2m"],
        "absa_2m_after": st_a["absa_2m"],
        "absa_0m_before": st_b["absa_0m"],
        "absa_0m_after": st_a["absa_0m"],
        "absa_1m_after": st_a["total"] - st_a["absa_2m"] - st_a["absa_0m"],
        "no_wl_before": st_b["no_wl"],
        "no_wl_after": st_a["no_wl"],
        "no_wl_en_before": st_b["no_wl_en"],
        "no_wl_en_after": st_a["no_wl_en"],
        "ensemble_dual_model_titles": int(ens.get("dual_model_titles") or 0),
        "ensemble_mean_aligned_mae": float(ens.get("mean_aligned_disagreement_mae") or 0.0),
        "newly_gained_2m_absa_titles": gained_2m,
        "newly_gained_filmarks_titles": gained_fm or int(fm_rep.get("matched") or 0),
        "newly_gained_anidb_titles": 0,
        "anidb_cooldown_note": "Skipped live AniDB calls in v1.67.0 (cool-down after upstream HTTP 500 banned in v1.66.0).",
        "updated_titles_count": len(shifts),
        "mean_cqi_delta_on_updated": round(sum(updated_deltas) / len(updated_deltas), 4) if updated_deltas else 0.0,
        "top_shifts": shifts[:25],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: "
        f"2M {st_b['absa_2m']}->{st_a['absa_2m']} (+{gained_2m}), "
        f"0M {st_b['absa_0m']}->{st_a['absa_0m']}, "
        f"no_wl {st_b['no_wl']}->{st_a['no_wl']}, "
        f"fm=+{payload['newly_gained_filmarks_titles']}, updated={len(shifts)}"
    )


if __name__ == "__main__":
    main()
