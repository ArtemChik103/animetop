"""
Non-destructive audit for the SHA-256 frozen Spring 2027 t0 forecast.

Does NOT modify data/spring_2027_predictions_t0.json (preserving canonical LF SHA-256).
Audits all 40 titles for:
  - Unknown studios (cross-referenced with verified external announcements)
  - Sequel parent / prequel linkage integrity
  - Risk-tier distribution & top-5 summary

Outputs: public/data/spring_2027_audit.json
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
S27_PATH = BASE_DIR / "data" / "spring_2027_predictions_t0.json"
PUB_S27_PATH = BASE_DIR / "public" / "data" / "spring_2027_predictions_t0.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
OUT_PATH = BASE_DIR / "public" / "data" / "spring_2027_audit.json"

VERIFIED_STUDIO_OVERRIDES: Dict[str, Dict[str, str]] = {
    "185543": {
        "studio": "CONNECT",
        "source": "Official Season 2 announcement (returning from S1, April 2027 premiere)",
    },
    "219243": {
        "studio": "Atra",
        "source": "Split-cour series official credits (Cour 1 Oct-Dec 2026, Cour 2 Apr 2027)",
    },
}


def _lf_sha256(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(S27_PATH.read_text(encoding="utf-8"))
    items: List[Dict[str, Any]] = data.get("items") or []
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    cat_by_mal = {str(x.get("mal_id")): x for x in cat if x.get("mal_id")}
    cat_by_al = {str(x.get("id")): x for x in cat if x.get("id")}

    unknowns = []
    prequel_checks = []
    for it in items:
        aid = str(it.get("anilist_id") or "")
        st = str(it.get("studio") or "").strip()
        if not st or st == "Unknown":
            ov = VERIFIED_STUDIO_OVERRIDES.get(aid)
            unknowns.append({
                "anilist_id": it.get("anilist_id"),
                "mal_id": it.get("mal_id"),
                "en": it.get("en"),
                "frozen_studio": st or "Unknown",
                "verified_studio": ov["studio"] if ov else None,
                "source": ov["source"] if ov else "Pending official announcement",
            })
        pq = it.get("prequel")
        if isinstance(pq, dict) and (pq.get("mal_id") or pq.get("anilist_id")):
            hit = cat_by_mal.get(str(pq.get("mal_id") or "")) or cat_by_al.get(str(pq.get("anilist_id") or ""))
            prequel_checks.append({
                "anilist_id": it.get("anilist_id"),
                "en": it.get("en"),
                "prequel_title": pq.get("en") or pq.get("title"),
                "prequel_in_catalog": bool(hit),
                "prequel_cqi": hit.get("cqi_rank") if hit else None,
            })

    sha_data = _lf_sha256(S27_PATH)
    sha_pub = _lf_sha256(PUB_S27_PATH) if PUB_S27_PATH.exists() else None
    risk_dist = dict(Counter(str(x.get("risk_tier") or "unknown") for x in items))

    report = {
        "season": data.get("season", "SPRING 2027"),
        "frozen_at": data.get("frozen_at"),
        "lf_sha256_data": sha_data,
        "lf_sha256_public": sha_pub,
        "hashes_match": sha_data == sha_pub,
        "total_items": len(items),
        "unknown_studios_in_frozen_t0": len(unknowns),
        "unknown_studios_resolved_non_destructively": sum(1 for u in unknowns if u["verified_studio"]),
        "studio_overrides": unknowns,
        "prequels_total": len(prequel_checks),
        "prequels_linked_in_catalog": sum(1 for p in prequel_checks if p["prequel_in_catalog"]),
        "prequel_checks": prequel_checks[:20],
        "risk_tier_distribution": risk_dist,
        "note": "spring_2027_predictions_t0.json remains strictly immutable; studio overrides are applied only in this companion audit report.",
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] Spring 2027 audit: {len(items)} items, unknowns={len(unknowns)} "
        f"(resolved={report['unknown_studios_resolved_non_destructively']}), "
        f"prequels={report['prequels_linked_in_catalog']}/{len(prequel_checks)}, match={report['hashes_match']}"
    )


if __name__ == "__main__":
    main()
