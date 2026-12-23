"""
Generates a per-collection Data Health & Coverage Matrix across all collections.
Writes data/data_health_matrix.json and public/data/data_health_matrix.json.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "collections_manifest.json")
COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
OUT_DATA = os.path.join(BASE_DIR, "data", "data_health_matrix.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "data_health_matrix.json")


def _has_cyrillic(s: str) -> bool:
    return any("\u0400" <= ch <= "\u04ff" for ch in (s or ""))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    manifest: List[Dict[str, Any]] = json.load(open(MANIFEST_PATH, encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for m in manifest:
        fp = os.path.join(COLL_DIR, m["file_name"])
        if not os.path.exists(fp):
            continue
        items: List[Dict[str, Any]] = json.load(open(fp, encoding="utf-8"))
        n = max(1, len(items))
        obs5 = sum(1 for x in items if len(((x.get("cultural") or {}).get("observed_platforms")) or []) >= 5)
        bgm = sum(1 for x in items if int(((x.get("cultural") or {}).get("platform_votes") or {}).get("bangumi") or 0) > 0)
        adb = sum(1 for x in items if int(((x.get("cultural") or {}).get("platform_votes") or {}).get("anidb") or 0) > 0)
        fm = sum(1 for x in items if int(((x.get("cultural") or {}).get("platform_votes") or {}).get("filmarks") or 0) > 0)
        absa_2m = sum(1 for x in items if len(x.get("absa_models") or []) >= 2)
        why = sum(1 for x in items if str(x.get("why_loved") or "").strip())
        ru = sum(1 for x in items if _has_cyrillic(str(x.get("ru") or "")))
        tags = sum(1 for x in items if len(x.get("tags_top") or []) > 0)
        hi = sum(1 for x in items if str(x.get("confidence_tier") or "") == "high")
        lo = sum(1 for x in items if str(x.get("confidence_tier") or "") == "low")
        rows.append({
            "id": m["id"],
            "label": m.get("label") or m["id"],
            "label_en": m.get("label_en") or m.get("label") or m["id"],
            "group": m.get("group") or "",
            "n": len(items),
            "avg_cqi": round(float(m.get("avg_cqi") or 0.0), 3),
            "obs5_pct": round(100.0 * obs5 / n, 1),
            "bgm_pct": round(100.0 * bgm / n, 1),
            "adb_pct": round(100.0 * adb / n, 1),
            "fm_pct": round(100.0 * fm / n, 1),
            "absa_2m_pct": round(100.0 * absa_2m / n, 1),
            "why_loved_pct": round(100.0 * why / n, 1),
            "ru_pct": round(100.0 * ru / n, 1),
            "tags_pct": round(100.0 * tags / n, 1),
            "high_pct": round(100.0 * hi / n, 1),
            "low_count": lo,
        })

    payload = {"collections_count": len(rows), "rows": rows}
    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(f"[OK] Data health matrix written for {len(rows)} collections -> {OUT_PUB}")


if __name__ == "__main__":
    main()
