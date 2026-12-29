"""Build compact JSON payload for lazy-loaded DisagreementExplorer.svelte (cuts ~1.29 MB inline HTML from /lab/)."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "disagreement_explorer_data.json")


def main() -> None:
    cat: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for x in cat:
        if x.get("absa_disagreement") is None:
            continue
        mid = str(x.get("mal_id") or x.get("id") or "")
        rows.append({
            "id": mid,
            "c": "a",
            "en": str(x.get("en") or mid),
            "sub": str((x.get("genres") or [""])[0] or ""),
            "y": x.get("year"),
            "mae": round(float(x["absa_disagreement"]), 2),
            "cqi": round(float(x.get("cqi_rank") or x.get("cqi") or 0.0), 2),
        })
    for r in reading:
        if r.get("absa_disagreement") is None:
            continue
        rid = str(r.get("id") or "")
        rows.append({
            "id": rid,
            "c": "r",
            "en": str(r.get("en") or rid),
            "sub": str(r.get("reading_category") or ""),
            "y": r.get("year"),
            "mae": round(float(r["absa_disagreement"]), 2),
            "cqi": round(float(r.get("cqi_rank") or r.get("cqi") or 0.0), 2),
        })
    rows.sort(key=lambda z: -z["mae"])
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Compact disagreement explorer JSON ({len(rows)} rows, {os.path.getsize(OUT_PATH)/1024:.1f} KB) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
