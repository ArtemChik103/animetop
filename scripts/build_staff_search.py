"""
Builds a compact public/data/staff_search.json index for the global Ctrl+K Command Palette
(directors, composers, writers, and studios linked directly to /creators/ and /catalog/).
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAFF_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "staff_search.json")


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    staff: Dict[str, Dict[str, List[str]]] = json.load(open(STAFF_PATH, encoding="utf-8")) if os.path.exists(STAFF_PATH) else {}
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))

    creator_scores: Dict[tuple[str, str], List[float]] = {}
    studio_scores: Dict[str, List[float]] = {}

    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        sc = float(it["cqi_rank"]) if it.get("cqi_rank") is not None else float(it.get("cqi") or 0.0)
        st = str(it.get("studio") or "").strip()
        if st and st != "Unknown" and sc > 0:
            studio_scores.setdefault(st, []).append(sc)
        sr = staff.get(mid) or {}
        for role_key, role_lbl in (("directors", "Director"), ("composers", "Music"), ("writers", "Writer")):
            for nm in sr.get(role_key) or []:
                nm_s = str(nm).strip()
                if nm_s and sc > 0:
                    creator_scores.setdefault((nm_s, role_lbl), []).append(sc)

    out: List[Dict[str, Any]] = []
    for (nm, role_lbl), vals in creator_scores.items():
        if len(vals) >= 2:
            out.append({
                "n": nm,
                "k": role_lbl,
                "s": _slug(nm),
                "c": len(vals),
                "a": round(sum(vals) / len(vals), 2),
                "u": f"/creators/#{_slug(nm)}",
            })
    for st, vals in studio_scores.items():
        if len(vals) >= 2:
            out.append({
                "n": st,
                "k": "Studio",
                "s": _slug(st),
                "c": len(vals),
                "a": round(sum(vals) / len(vals), 2),
                "u": f"/catalog/?studio={st}",
            })
    out.sort(key=lambda x: (-x["c"], -x["a"], x["n"]))
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Wrote {len(out)} staff & studio entries -> {OUT_PATH} ({os.path.getsize(OUT_PATH) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
