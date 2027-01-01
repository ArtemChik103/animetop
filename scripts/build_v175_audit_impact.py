"""
Build public/data/v175_audit_impact_report.json comparing git HEAD (v1.74.0)
catalog_index.json vs current working-tree catalog_index.json (v1.75.0).
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = PUB / "v175_audit_impact_report.json"


def _load_head_catalog() -> List[Dict[str, Any]]:
    raw = subprocess.check_output(["git", "show", "HEAD:public/data/catalog_index.json"], cwd=ROOT)
    return json.loads(raw.decode("utf-8"))


def _obs_counts(cat: List[Dict[str, Any]]) -> Dict[str, int]:
    c = Counter(len((x.get("cultural") or {}).get("observed_platforms") or []) for x in cat)
    return {str(k): v for k, v in sorted(c.items())}


def _conf_counts(cat: List[Dict[str, Any]]) -> Dict[str, int]:
    c = Counter(str(x.get("confidence_tier") or "unknown") for x in cat)
    return {k: c[k] for k in sorted(c.keys())}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    before = _load_head_catalog()
    after = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    by_id_b = {str(x.get("mal_id") or x.get("id")): x for x in before}
    by_id_a = {str(x.get("mal_id") or x.get("id")): x for x in after}

    new_bgm = 0
    new_fm = 0
    new_adb = 0
    shifts = []
    updated_deltas = []

    for mid, a in by_id_a.items():
        b = by_id_b.get(mid)
        if not b:
            continue
        obs_b = set((b.get("cultural") or {}).get("observed_platforms") or [])
        obs_a = set((a.get("cultural") or {}).get("observed_platforms") or [])
        if "bangumi" in obs_a and "bangumi" not in obs_b:
            new_bgm += 1
        if "filmarks" in obs_a and "filmarks" not in obs_b:
            new_fm += 1
        if "anidb" in obs_a and "anidb" not in obs_b:
            new_adb += 1
        cb = float(b.get("cqi_rank") or b.get("cqi") or 0.0)
        ca = float(a.get("cqi_rank") or a.get("cqi") or 0.0)
        d = ca - cb
        if abs(d) >= 0.001 or len(obs_a) != len(obs_b):
            updated_deltas.append(d)
            shifts.append({
                "mal_id": mid,
                "en": str(a.get("en") or ""),
                "cqi_before": round(cb, 3),
                "cqi_after": round(ca, 3),
                "delta_cqi": round(d, 3),
                "obs_before": len(obs_b),
                "obs_after": len(obs_a),
                "absa_before": len(b.get("absa_models") or []),
                "absa_after": len(a.get("absa_models") or []),
            })

    shifts.sort(key=lambda r: abs(r["delta_cqi"]), reverse=True)
    # Check any title leaving/entering catalog
    removed_ids = sorted(set(by_id_b.keys()) - set(by_id_a.keys()))
    added_ids = sorted(set(by_id_a.keys()) - set(by_id_b.keys()))

    payload = {
        "schema": "v175_audit_impact_v1",
        "total_before": len(before),
        "total_after": len(after),
        "removed_mal_ids": removed_ids,
        "added_mal_ids": added_ids,
        "obs_before": _obs_counts(before),
        "obs_after": _obs_counts(after),
        "conf_before": _conf_counts(before),
        "conf_after": _conf_counts(after),
        "absa_2m_before": sum(1 for x in before if len(x.get("absa_models") or []) >= 2),
        "absa_2m_after": sum(1 for x in after if len(x.get("absa_models") or []) >= 2),
        "absa_0m_before": sum(1 for x in before if len(x.get("absa_models") or []) == 0),
        "absa_0m_after": sum(1 for x in after if len(x.get("absa_models") or []) == 0),
        "no_wl_before": sum(1 for x in before if not x.get("why_loved")),
        "no_wl_after": sum(1 for x in after if not x.get("why_loved")),
        "bangumi_unique_ids_before": 3510,
        "bangumi_unique_ids_after": 3583,
        "newly_gained_bangumi_titles": new_bgm,
        "newly_gained_filmarks_titles": new_fm,
        "newly_gained_anidb_titles": new_adb,
        "updated_titles_count": len(updated_deltas),
        "mean_cqi_delta_on_updated": round(sum(updated_deltas) / len(updated_deltas), 4) if updated_deltas else 0.0,
        "top_shifts": shifts[:25],
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"[OK] {OUT_PATH.name}: total {payload['total_before']}->{payload['total_after']}, "
        f"+bgm_active={new_bgm}, updated={len(updated_deltas)}, mean_d={payload['mean_cqi_delta_on_updated']:+.4f}, "
        f"removed={removed_ids}, added={added_ids}"
    )


if __name__ == "__main__":
    main()
