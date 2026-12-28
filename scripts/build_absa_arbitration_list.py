"""Export enriched compact list of all 3-model arbitrated disputes for the interactive /lab/ browser."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
LOOKUP_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_lookup.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_list.json")


def main() -> None:
    cat = json.load(open(CATALOG_PATH, encoding="utf-8"))
    by_id = {str(x.get("mal_id") or x.get("id") or ""): x for x in cat}
    lookup: Dict[str, Dict[str, Any]] = json.load(open(LOOKUP_PATH, encoding="utf-8"))

    rows: List[Dict[str, Any]] = []
    for mid, entry in lookup.items():
        it = by_id.get(str(mid)) or {}
        q = float(entry.get("q") or 0.0)
        g = float(entry.get("g") or 0.0)
        a = float(entry.get("a") or 0.0)
        rows.append({
            "id": str(mid),
            "en": it.get("en") or str(mid),
            "ru": it.get("ru") or "",
            "year": it.get("year"),
            "conf": it.get("confidence_tier") or "medium",
            "q": round(q, 2),
            "g": round(g, 2),
            "a": round(a, 2),
            "gap": round(abs(g - q), 2),
            "m": str(entry.get("m") or ""),
            "v": str(entry.get("v") or "tie"),
            "genres": list((it.get("genres") or [])[:3]),
            "cqi": round(float(it.get("cqi_rank") or it.get("cqi") or 0.0), 2) if it else None,
        })
    rows.sort(key=lambda r: (-r["gap"], r["id"]))
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Arbitration list written ({len(rows)} titles, {os.path.getsize(OUT_PATH)/1024:.1f} KB) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
