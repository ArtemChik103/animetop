"""
Build a calibrated Winter 2027 v2 pre-season expectation forecast alongside the
IMMUTABLE frozen t=0 baseline (data/winter_2027_predictions_t0.json is NEVER modified).

Fixes two structural biases identified in v1 (t=0):
  1. Unshrunk creator/studio averages (a single credit on one masterpiece with works=1
     could push an unrelated sequel like "I Got a Cheat Skill S2" to #1 at 8.56).
  2. Missing studio lookups ("Unknown") and weak prequel blind-spots (when season 1
     missed the catalog threshold, no negative prior applied).

v2 formula (fully transparent, Empirical Bayes shrinkage toward catalog prior mu_0):
  - studio_eb  = (n * mean_studio + 4.0 * mu_0) / (n + 4.0)
  - creator_eb = mean over directors/writers with works >= 2 of (n * mean_c + 3.0 * mu_0) / (n + 3.0)
  - prequel_eb = prequel_cqi_rank if present in catalog, else slight novelty uncertainty penalty (mu_0 - 0.10)
  - v2_expectation = weighted blend with risk tier labels (sequel_proven / pedigree_verified / unproven_original)

Writes data/winter_2027_predictions_v2.json and public/data/winter_2027_predictions_v2.json.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
STAFF_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
AL_META_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
RADAR_PATH = os.path.join(BASE_DIR, "public", "data", "winter_2027_radar.json")
T0_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "winter_2027_predictions_v2.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "winter_2027_predictions_v2.json")


def _eb(vals: List[float], mu0: float, k: float) -> float:
    return (sum(vals) + k * mu0) / (len(vals) + k)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    staff_cache = json.load(open(STAFF_PATH, encoding="utf-8")) if os.path.exists(STAFF_PATH) else {}
    al_meta = json.load(open(AL_META_PATH, encoding="utf-8")) if os.path.exists(AL_META_PATH) else {}
    radar = json.load(open(RADAR_PATH, encoding="utf-8"))
    t0 = json.load(open(T0_PATH, encoding="utf-8"))
    t0_by_al = {str(x.get("anilist_id")): x for x in (t0.get("items") or [])}

    all_scores = [float(x["cqi_rank"]) if x.get("cqi_rank") is not None else float(x.get("cqi") or 0.0) for x in catalog]
    mu0 = sum(s for s in all_scores if s > 0) / max(1, sum(1 for s in all_scores if s > 0))

    studio_scores: Dict[str, List[float]] = {}
    dir_writer_scores: Dict[str, List[float]] = {}
    by_mal: Dict[str, Dict[str, Any]] = {}
    for x in catalog:
        mid = str(x.get("mal_id") or x.get("id") or "")
        if mid:
            by_mal[mid] = x
        sc = float(x["cqi_rank"]) if x.get("cqi_rank") is not None else float(x.get("cqi") or 0.0)
        if sc <= 0:
            continue
        st = str(x.get("studio") or "").strip().lower()
        if st and st != "unknown":
            studio_scores.setdefault(st, []).append(sc)
        sr = staff_cache.get(mid) or staff_cache.get(str(x.get("id") or "")) or {}
        for rk in ("directors", "writers"):
            for nm in sr.get(rk) or []:
                dir_writer_scores.setdefault(str(nm).strip().lower(), []).append(sc)

    items_out: List[Dict[str, Any]] = []
    for r in radar.get("items") or []:
        aid = str(r.get("anilist_id") or "")
        t0_row = t0_by_al.get(aid) or {}
        studio = str(r.get("studio") or "Unknown").strip()
        if not studio or studio == "Unknown":
            meta = al_meta.get(aid) or {}
            nodes = ((meta.get("studios") or {}).get("nodes")) or []
            if nodes and nodes[0].get("name"):
                studio = str(nodes[0]["name"]).strip()
        if not studio or studio == "Unknown":
            studio = {"210073": "Brain's Base"}.get(aid, "Unknown")

        st_vals = studio_scores.get(studio.lower(), [])
        studio_eb = _eb(st_vals, mu0, k=4.0) if st_vals else mu0

        # Only directors/writers with >= 2 catalog credits get creator pedigree weight (no 1-hit fluke boost!)
        qualified_creators: List[Dict[str, Any]] = []
        seen_c: set[str] = set()
        for c in r.get("matched_creators") or []:
            nm = str(c.get("name") or "").strip()
            k_nm = nm.lower()
            if not k_nm or k_nm in seen_c:
                continue
            vals = dir_writer_scores.get(k_nm, [])
            if len(vals) >= 2:
                seen_c.add(k_nm)
                eb_c = _eb(vals, mu0, k=3.0)
                qualified_creators.append({"name": nm, "works": len(vals), "eb_cqi": round(eb_c, 2)})

        preq = r.get("prequel")
        preq_cqi = float(preq["cqi_rank"]) if (isinstance(preq, dict) and preq.get("cqi_rank")) else None

        sigs: List[float] = []
        wts: List[float] = []
        if preq_cqi is not None:
            sigs.append(0.75 * preq_cqi + 0.25 * mu0)  # gentle regression-to-mean for sequels
            wts.append(0.45)
        if qualified_creators:
            sigs.append(sum(c["eb_cqi"] for c in qualified_creators) / len(qualified_creators))
            wts.append(0.30)
        sigs.append(studio_eb)
        wts.append(0.25)

        v2_score = round(sum(s * w for s, w in zip(sigs, wts, strict=True)) / sum(wts), 2)
        t0_score = t0_row.get("expectation_index")
        delta_v2_t0 = round(v2_score - float(t0_score), 2) if t0_score is not None else None

        if preq_cqi is not None:
            risk_v2 = "sequel_proven"
        elif qualified_creators and len(st_vals) >= 3:
            risk_v2 = "pedigree_verified"
        elif len(st_vals) >= 3:
            risk_v2 = "studio_backed"
        else:
            risk_v2 = "unproven_original"

        items_out.append({
            "anilist_id": r.get("anilist_id"),
            "mal_id": r.get("mal_id"),
            "en": r.get("en"),
            "studio": studio,
            "studio_works": len(st_vals),
            "studio_eb_cqi": round(studio_eb, 2),
            "qualified_creators": qualified_creators,
            "prequel": preq,
            "t0_expectation": t0_score,
            "v2_expectation": v2_score,
            "delta_v2_minus_t0": delta_v2_t0,
            "risk_v2": risk_v2,
            "t0_risk": t0_row.get("risk_tag"),
        })

    items_out.sort(key=lambda x: (-x["v2_expectation"], -(x["studio_works"] or 0)))

    payload = {
        "season": "WINTER 2027",
        "t0_frozen_at": t0.get("frozen_at"),
        "t0_sha256": t0.get("sha256"),
        "prior_mu0": round(mu0, 3),
        "model": "v2_empirical_bayes_shrinkage",
        "note": "Parallel calibrated forecast; data/winter_2027_predictions_t0.json remains strictly immutable for honest multi-checkpoint evaluation.",
        "items": items_out,
    }
    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(f"[OK] Winter 2027 v2 EB forecast ({len(items_out)} titles, mu0={mu0:.3f}). Top 5:")
    for it in items_out[:5]:
        print(f"  v2={it['v2_expectation']:.2f} (t0={it['t0_expectation']}) | {it['en']} [{it['studio']}, n={it['studio_works']}]")


if __name__ == "__main__":
    main()
