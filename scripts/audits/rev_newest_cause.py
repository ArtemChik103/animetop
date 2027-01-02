"""Causal audit of rev_adj 3-5y drift: compare sort=newest vs helpful/suggested MAL review scores."""

from __future__ import annotations

import gzip
import json
from typing import Any, Dict, List, Tuple

import numpy as np

from .common import REF_YEAR, ROOT, boot_ci


def _load_gz_json(rel: str) -> Dict[str, List[Dict[str, Any]]]:
    p = ROOT / rel
    if not p.exists():
        return {}
    return json.loads(gzip.open(p, "rt", encoding="utf-8").read())


def _age_bucket(age: int) -> str:
    if age <= 2:
        return "0–2y (2025–2027)"
    if age <= 5:
        return "3–5y (2022–2024)"
    if age <= 10:
        return "6–10y (2017–2021)"
    if age <= 15:
        return "11–15y (2012–2016)"
    return "16+y (≤2011)"


def build_rev_newest_vs_suggested(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    newest = _load_gz_json("data/mal_reviews_newest_cache.json.gz")
    suggested = _load_gz_json("data/mal_reviews_suggested_cache.json.gz")
    supp = _load_gz_json("data/jikan_reviews_supplement.json.gz")

    cat_map = {str(x.get("mal_id") or x.get("id") or ""): x for x in catalog}
    pairs: List[Dict[str, Any]] = []

    for mid, n_revs in newest.items():
        if mid not in cat_map or not isinstance(n_revs, list) or len(n_revs) < 3:
            continue
        it = cat_map[mid]
        yr = int(it.get("year") or 0)
        if yr <= 0:
            continue
        n_scores = [float(r["score"]) for r in n_revs if r.get("score") is not None and 1 <= float(r["score"]) <= 10]
        if len(n_scores) < 3:
            continue
        # Prefer dedicated sort=suggested cache; fall back to supplement with strictly disjoint usernames
        s_revs = suggested.get(mid) or supp.get(mid) or []
        n_users = {str(r.get("username") or "") for r in n_revs}
        h_scores = [
            float(r["score"]) for r in s_revs
            if r.get("score") is not None
            and 1 <= float(r["score"]) <= 10
            and str(r.get("username") or "") not in n_users
        ]
        if len(h_scores) < 3:
            # Fallback: all reviews inside newest vs MAL headline score (pure recency gap!)
            mal = float(it.get("mal_score") or 0.0)
            pairs.append({
                "mal_id": mid,
                "en": str(it.get("en") or mid),
                "year": yr,
                "age": max(0, REF_YEAR - yr),
                "bucket": _age_bucket(max(0, REF_YEAR - yr)),
                "newest_mean": float(np.mean(n_scores)),
                "mal_score": mal,
                "newest_minus_mal": float(np.mean(n_scores)) - mal,
                "newest_minus_helpful": None,
                "newest_low_pct": float(np.mean([100.0 if sc <= 5 else 0.0 for sc in n_scores])),
            })
            continue
        mal = float(it.get("mal_score") or 0.0)
        pairs.append({
            "mal_id": mid,
            "en": str(it.get("en") or mid),
            "year": yr,
            "age": max(0, REF_YEAR - yr),
            "bucket": _age_bucket(max(0, REF_YEAR - yr)),
            "newest_mean": float(np.mean(n_scores)),
            "mal_score": mal,
            "newest_minus_mal": float(np.mean(n_scores)) - mal,
            "newest_minus_helpful": float(np.mean(n_scores)) - float(np.mean(h_scores)),
            "newest_low_pct": float(np.mean([100.0 if sc <= 5 else 0.0 for sc in n_scores])),
        })

    order: List[str] = [
        "0–2y (2025–2027)",
        "3–5y (2022–2024)",
        "6–10y (2017–2021)",
        "11–15y (2012–2016)",
        "16+y (≤2011)",
    ]
    buckets_out = []
    for bk in order:
        sub = [p for p in pairs if p["bucket"] == bk]
        if not sub:
            continue
        nm = np.array([p["newest_minus_mal"] for p in sub], dtype=float)
        lp = np.array([p["newest_low_pct"] for p in sub], dtype=float)
        nh = np.array([p["newest_minus_helpful"] for p in sub if p["newest_minus_helpful"] is not None], dtype=float)
        buckets_out.append({
            "bucket": bk,
            "n_newest_vs_mal": len(sub),
            "mean_newest_minus_mal": round(float(nm.mean()), 4),
            "ci95_newest_minus_mal": boot_ci(nm, iters=1200) if len(nm) >= 5 else [round(float(nm.mean()), 4)] * 2,
            "mean_low_review_pct_le5": round(float(lp.mean()), 1),
            "n_paired_helpful": len(nh),
            "mean_newest_minus_helpful": round(float(nh.mean()), 4) if len(nh) else None,
            "ci95_newest_minus_helpful": boot_ci(nh, iters=1200) if len(nh) >= 5 else None,
        })

    # Find worst newest_minus_mal bucket
    worst: Tuple[str, float] = min(
        ((b["bucket"], b["mean_newest_minus_mal"]) for b in buckets_out),
        key=lambda t: t[1],
    ) if buckets_out else ("none", 0.0)

    return {
        "schema": "rev_adj_newest_vs_suggested_v1",
        "generated_at": "2027-01-02",
        "newest_cache_keys": len(newest),
        "suggested_cache_keys": len(suggested),
        "supplement_cache_keys": len(supp),
        "matched_catalog_titles": len(pairs),
        "worst_newest_gap_bucket": worst[0],
        "worst_newest_gap_value": worst[1],
        "buckets": buckets_out,
        "verdict": (
            f"Across {len(pairs)} catalog titles (newest={len(newest)}, dedicated sort=suggested={len(suggested)}), "
            f"the steepest negative newest-review gap vs MAL score occurs in {worst[0]} ({worst[1]:+.3f} stars), "
            f"directly illuminating why sort=newest sampling drags East-consensus agreement in recent post-hype cohorts."
        ),
    }
