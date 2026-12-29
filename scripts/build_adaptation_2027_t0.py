"""
Pre-registered t0 Forecast for Winter & Spring 2027 Anime Adaptations
linked to Reading Edition source works (`data/adaptation_2027_predictions_t0.json` +
`public/data/adaptation_2027_predictions_t0.json`).

Uses ONLY pre-airing data:
  - Source CQI from `public/data/reading_catalog.json`
  - Studio Empirical Bayes adaptation uplift from `public/data/studio_adaptation_index.json`
  - Immutable once frozen (refuses to overwrite existing t0 unless --force).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
ADAPT_IDX_PATH = BASE_DIR / "public" / "data" / "studio_adaptation_index.json"
WINTER_RADAR = BASE_DIR / "public" / "data" / "winter_2027_radar.json"
SPRING_RADAR = BASE_DIR / "public" / "data" / "spring_2027_radar.json"
OUT_DATA = BASE_DIR / "data" / "adaptation_2027_predictions_t0.json"
OUT_PUB = BASE_DIR / "public" / "data" / "adaptation_2027_predictions_t0.json"

_SEASON_RE = re.compile(r"\b(season\s*\d+|part\s*\d+|cour\s*\d+|final\s+season|2nd\s+season|3rd\s+season|4th\s+season|\d+(st|nd|rd|th)\s+season|movie|ii|iii|iv)\b", re.I)


def _norm(s: str) -> str:
    s = _SEASON_RE.sub(" ", s or "")
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def _norm_strict(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def _match_source(en: str, jp: str, by_strict: Dict[str, Dict[str, Any]], by_core: Dict[str, Dict[str, Any]]) -> Tuple[Optional[Dict[str, Any]], str]:
    for raw in (en, jp):
        ns = _norm_strict(raw)
        if len(ns) >= 5 and ns in by_strict:
            return by_strict[ns], "exact"
    for raw in (en, jp):
        nc = _norm(raw)
        if len(nc) >= 6 and nc in by_core:
            return by_core[nc], "core"
    # Controlled prefix match for long canonical franchises (>=10 chars)
    nc_en = _norm(en)
    if len(nc_en) >= 10:
        for k, v in by_core.items():
            if len(k) >= 10 and (nc_en.startswith(k) or k.startswith(nc_en)):
                ratio = min(len(nc_en), len(k)) / max(len(nc_en), len(k))
                if ratio >= 0.72:
                    return v, "prefix"
    return None, ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Allow overwriting frozen t0 file")
    args = ap.parse_args()

    if OUT_DATA.exists() and not args.force:
        print(f"[OK] Frozen {OUT_DATA.relative_to(BASE_DIR)} already exists (pass --force to overwrite).")
        return

    reading: List[Dict[str, Any]] = json.loads(READING_PATH.read_text(encoding="utf-8"))
    adapt_idx: Dict[str, Any] = json.loads(ADAPT_IDX_PATH.read_text(encoding="utf-8")) if ADAPT_IDX_PATH.exists() else {}
    global_delta = float(adapt_idx.get("global_mean_delta_cqi") or -0.17)
    studio_uplift = {s["name"].lower(): float(s["eb_uplift_vs_avg"]) for s in (adapt_idx.get("studios") or [])}

    by_strict: Dict[str, Dict[str, Any]] = {}
    by_core: Dict[str, Dict[str, Any]] = {}
    for r in reading:
        for raw in (r.get("en"), r.get("romaji")):
            if not raw:
                continue
            ns = _norm_strict(str(raw))
            nc = _norm(str(raw))
            if len(ns) >= 5 and ns not in by_strict:
                by_strict[ns] = r
            if len(nc) >= 6 and nc not in by_core:
                by_core[nc] = r

    rows: List[Dict[str, Any]] = []
    seen_al: set[str] = set()
    for season_label, rpath in (("winter_2027", WINTER_RADAR), ("spring_2027", SPRING_RADAR)):
        if not rpath.exists():
            continue
        radar = json.loads(rpath.read_text(encoding="utf-8"))
        for it in radar.get("items") or []:
            aid = str(it.get("anilist_id") or "")
            if aid in seen_al:
                continue
            src, mtype = _match_source(str(it.get("en") or ""), str(it.get("jp") or ""), by_strict, by_core)
            if not src:
                continue
            seen_al.add(aid)
            studio = str(it.get("studio") or "").strip()
            st_u = studio_uplift.get(studio.lower(), 0.0)
            src_cqi = float(src.get("cqi_rank") if src.get("cqi_rank") is not None else (src.get("cqi") or 0.0))
            pred_cqi = round(max(4.5, min(9.5, src_cqi + global_delta + st_u)), 3)
            pred_delta = round(pred_cqi - src_cqi, 3)
            rows.append({
                "season": season_label,
                "anilist_id": it.get("anilist_id"),
                "mal_id": it.get("mal_id"),
                "anime_en": str(it.get("en") or ""),
                "studio": studio,
                "match_type": mtype,
                "reading_id": str(src.get("id")),
                "reading_en": str(src.get("en") or ""),
                "reading_ru": str(src.get("ru") or ""),
                "reading_category": str(src.get("reading_category") or ""),
                "source_cqi": round(src_cqi, 3),
                "studio_eb_uplift": round(st_u, 3),
                "predicted_delta_vs_source": pred_delta,
                "predicted_anime_cqi": pred_cqi,
            })

    rows.sort(key=lambda r: -r["predicted_anime_cqi"])
    canonical_bytes = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical_bytes).hexdigest()
    payload = {
        "schema": "adaptation_2027_t0_v1",
        "frozen_at": datetime.date.today().isoformat(),
        "sha256": digest,
        "global_delta_prior": round(global_delta, 3),
        "matched_count": len(rows),
        "status": "pending_airing",
        "items": rows,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    for target in (OUT_DATA, OUT_PUB):
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, target)
    print(f"[OK] Frozen adaptation_2027_predictions_t0.json: matched={len(rows)}, sha256={digest[:12]}...")
    for r in rows[:8]:
        print(f"  [{r['season']}] {r['anime_en']} ({r['studio'] or '—'}) <- {r['reading_en']} ({r['source_cqi']:.2f}) => pred {r['predicted_anime_cqi']:.2f} (Δ={r['predicted_delta_vs_source']:+.2f})")


if __name__ == "__main__":
    main()
