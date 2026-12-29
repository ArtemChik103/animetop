"""Export compact lookup & enriched list of all 3-model arbitrated disputes for modals, extension & /lab/."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
QWEN_PATH = os.path.join(BASE_DIR, "data", "absa_llm_cache.json")
GEMINI_PATH = os.path.join(BASE_DIR, "data", "absa_gemini_audit_cache.json")
ARB_CACHE_PATH = os.path.join(BASE_DIR, "data", "absa_arbitration_cache.json")
LOOKUP_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_lookup.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_list.json")
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _mean_asp(d: Dict[str, Any]) -> Optional[float]:
    vals = [float(d[k]) for k in AXES if isinstance(d.get(k), (int, float))]
    return (sum(vals) / len(vals)) if vals else None


def main() -> None:
    cat = json.load(open(CATALOG_PATH, encoding="utf-8"))
    by_id = {str(x.get("mal_id") or x.get("id") or ""): x for x in cat}
    qwen_cache: Dict[str, Any] = json.load(open(QWEN_PATH, encoding="utf-8"))
    gem_cache: Dict[str, Any] = json.load(open(GEMINI_PATH, encoding="utf-8"))
    arb_anime: Dict[str, Any] = json.load(open(ARB_CACHE_PATH, encoding="utf-8")).get("anime") or {}

    lookup: Dict[str, Dict[str, Any]] = {}
    for mid, arb in arb_anime.items():
        if not isinstance(arb, dict):
            continue
        qm = _mean_asp((qwen_cache.get(str(mid)) or {}).get("aspects") or {})
        gm = _mean_asp(gem_cache.get(str(mid)) or {})
        am = _mean_asp(arb.get("aspects") or {})
        if qm is None or gm is None or am is None:
            continue
        dq = abs(am - qm)
        dg = abs(am - gm)
        verdict = "gemini" if dg < dq - 1e-9 else ("qwen" if dq < dg - 1e-9 else "tie")
        lookup[str(mid)] = {
            "q": round(qm, 2),
            "g": round(gm, 2),
            "a": round(am, 2),
            "m": str(arb.get("model") or ""),
            "v": verdict,
        }

    tmp_lk = LOOKUP_PATH + ".tmp"
    with open(tmp_lk, "w", encoding="utf-8") as f:
        json.dump(lookup, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp_lk, LOOKUP_PATH)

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
    print(f"[OK] Arbitration lookup ({len(lookup)}) & list ({len(rows)}, {os.path.getsize(OUT_PATH)/1024:.1f} KB) updated.")


if __name__ == "__main__":
    main()
