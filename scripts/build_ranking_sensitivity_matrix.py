"""Build Ranking Sensitivity Matrix across Honest CQI lenses (Curator, EB-Shrink, LCB -90%, Critics, Hall of Fame)."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from scipy.stats import spearmanr

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
CONFORMAL_PATH = os.path.join(BASE_DIR, "public", "data", "conformal_calibration_report.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "ranking_sensitivity_matrix.json")


def _lcb_band(tier: str, tiers_map: Dict[str, Any]) -> float:
    t = str(tier or "medium").lower()
    if t in tiers_map and isinstance(tiers_map[t], dict):
        v = tiers_map[t].get("q90_halfwidth")
        if v is not None:
            return float(v)
    return 0.4344 if t == "high" else (0.4558 if t == "low" else 0.5218)


def _preset_score(it: Dict[str, Any], lens: str, tiers_map: Dict[str, Any]) -> float:
    ps = it.get("preset_scores") or {}
    cqi = float(it.get("cqi_rank") if it.get("cqi_rank") is not None else (it.get("cqi") or 0.0))
    if lens == "curator":
        return cqi
    if lens == "critics":
        v = (ps.get("critics") or {}).get("cqi_rank") if isinstance(ps.get("critics"), dict) else ps.get("critics")
        return float(v) if v is not None else cqi
    if lens == "hall_of_fame":
        v = (ps.get("hall_of_fame") or {}).get("cqi_rank") if isinstance(ps.get("hall_of_fame"), dict) else ps.get("hall_of_fame")
        return float(v) if v is not None else cqi
    if lens == "reviews_first":
        v = (ps.get("reviews_first") or {}).get("cqi_rank") if isinstance(ps.get("reviews_first"), dict) else ps.get("reviews_first")
        return float(v) if v is not None else cqi
    if lens == "safe_lcb":
        return max(1.0, cqi - _lcb_band(str(it.get("confidence_tier") or "medium"), tiers_map))
    if lens == "mal_raw":
        return float(it.get("mal_score") or 0.0)
    return cqi


def main() -> None:
    cat: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    conf_rep = json.load(open(CONFORMAL_PATH, encoding="utf-8")) if os.path.exists(CONFORMAL_PATH) else {}
    tiers_map = ((conf_rep.get("mondrian_by_confidence") or {}).get("tiers")) or {}

    lenses = [
        ("curator", "Curator"),
        ("reviews_first", "Reviews-First"),
        ("safe_lcb", "LCB −90%"),
        ("critics", "Critics"),
        ("hall_of_fame", "Hall of Fame"),
        ("mal_raw", "MAL Raw"),
    ]
    scores_by_lens: Dict[str, List[float]] = {}
    top100_by_lens: Dict[str, set[str]] = {}
    rank_by_lens: Dict[str, Dict[str, int]] = {}
    ids = [str(it.get("mal_id") or it.get("id") or "") for it in cat]

    for key, _lbl in lenses:
        vals = [_preset_score(it, key, tiers_map) for it in cat]
        scores_by_lens[key] = vals
        order = sorted(range(len(cat)), key=lambda i: (-vals[i], ids[i]))
        top100_by_lens[key] = {ids[i] for i in order[:100]}
        rank_by_lens[key] = {ids[idx]: rk + 1 for rk, idx in enumerate(order)}

    matrix: List[Dict[str, Any]] = []
    for k1, l1 in lenses:
        row_cells = []
        for k2, _l2 in lenses:
            s1, s2 = top100_by_lens[k1], top100_by_lens[k2]
            inter = len(s1 & s2)
            union = len(s1 | s2)
            jacc = round(inter / union, 3) if union else 1.0
            rho_val = 1.0 if k1 == k2 else round(float(spearmanr(scores_by_lens[k1], scores_by_lens[k2]).statistic), 4)
            row_cells.append({"key": k2, "overlap_100": inter, "jaccard_100": jacc, "spearman_rho": rho_val})
        matrix.append({"key": k1, "label": l1, "cells": row_cells})

    # Biggest rank drops & rises from Curator -> LCB -90% inside Curator Top-200
    cur_r = rank_by_lens["curator"]
    lcb_r = rank_by_lens["safe_lcb"]
    shifts = []
    for it in cat:
        mid = str(it.get("mal_id") or it.get("id") or "")
        rc = cur_r.get(mid, 9999)
        if rc > 200:
            continue
        rl = lcb_r.get(mid, 9999)
        shifts.append({
            "mal_id": mid,
            "en": it.get("en") or mid,
            "conf": it.get("confidence_tier") or "medium",
            "curator_rank": rc,
            "lcb_rank": rl,
            "rank_delta": rc - rl,  # positive = promoted, negative = penalized
            "cqi": round(float(it.get("cqi_rank") or it.get("cqi") or 0.0), 3),
            "lcb_90": round(_preset_score(it, "safe_lcb", tiers_map), 3),
        })
    most_penalized = sorted(shifts, key=lambda x: x["rank_delta"])[:6]
    most_promoted = sorted(shifts, key=lambda x: -x["rank_delta"])[:6]

    out = {
        "n_titles": len(cat),
        "top_k": 100,
        "lenses": [{"key": k, "label": lbl} for k, lbl in lenses],
        "matrix": matrix,
        "lcb_most_penalized": most_penalized,
        "lcb_most_promoted": most_promoted,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Ranking sensitivity matrix written ({len(cat)} titles, {len(lenses)} lenses) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
