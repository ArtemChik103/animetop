"""Taxonomy of all 496 missing Bangumi scores (merged subjects vs specials/OVAs vs true gaps)."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Dict, List

from .common import ROOT, era_bucket

# Verified Bangumi parent-merged / split-cour entries (never duplicate bangumi_id)
KNOWN_MERGED_IDS = {"11741", "10863", "37095", "50360"}


def build_bangumi_missingness_taxonomy(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    bgm_cache_path = ROOT / "data" / "bangumi_cache.json"
    bgm_cache = json.loads(bgm_cache_path.read_text(encoding="utf-8")) if bgm_cache_path.exists() else {}

    # Track which franchises already have at least one active Bangumi score
    fr_with_bgm = set()
    for it in catalog:
        obs = (it.get("cultural") or {}).get("observed_platforms") or []
        fid = str((it.get("sequel_info") or {}).get("franchise_id") or "")
        if fid and "bangumi" in obs:
            fr_with_bgm.add(fid)

    missing = []
    buckets: Counter[str] = Counter()
    by_era: Counter[str] = Counter()
    by_fmt: Counter[str] = Counter()

    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        cult = it.get("cultural") or {}
        obs = list(cult.get("observed_platforms") or [])
        if "bangumi" in obs:
            continue
        yr = int(it.get("year") or 0)
        era = era_bucket(yr) if yr > 0 else "unknown"
        fmt = str(it.get("format_type") or "unknown")
        seq = it.get("sequel_info") or {}
        fid = str(seq.get("franchise_id") or "")
        en = str(it.get("en") or "")
        en_low = en.lower()
        mem = int(it.get("members") or 0)
        is_special_kw = any(w in en_low for w in ("special", "ova", "oad", "recap", "extra", "picture drama", "prologue", "stage"))

        cached_entry = bgm_cache.get(mid)
        if mid in KNOWN_MERGED_IDS:
            reason = "verified_merged_on_bangumi"
        elif cached_entry and int(cached_entry.get("votes") or 0) < 10:
            reason = "cached_below_vote_threshold"
        elif cached_entry is not None:
            reason = "cached_other_filtered"
        elif seq.get("is_sequel") and fid in fr_with_bgm and (is_special_kw or fmt == "movie_special" or mem >= 50000):
            reason = "likely_merged_sequel_or_special"
        elif fmt == "movie_special" or is_special_kw:
            reason = "standalone_special_or_ova_gap"
        elif len(obs) <= 2:
            reason = "western_only_archive_tail"
        else:
            reason = "true_unmatched_series"

        buckets[reason] += 1
        by_era[era] += 1
        by_fmt[fmt] += 1
        missing.append({
            "mal_id": mid,
            "en": en,
            "year": yr,
            "era": era,
            "format_type": fmt,
            "members": mem,
            "obs_count": len(obs),
            "eastern_combo": "+".join(
                tag for k, tag in (("filmarks", "FM"), ("anidb", "ADB")) if k in obs
            ) or "WEST_ONLY",
            "reason": reason,
            "parent_has_bangumi": bool(fid and fid in fr_with_bgm),
            "cqi_rank": round(float(it.get("cqi_rank") or 0.0), 3),
            "mal_score": round(float(it.get("mal_score") or 0.0), 2),
        })

    missing.sort(key=lambda r: -r["members"])
    structural = (
        buckets["verified_merged_on_bangumi"]
        + buckets["likely_merged_sequel_or_special"]
        + buckets["cached_below_vote_threshold"]
        + buckets["cached_other_filtered"]
    )
    return {
        "schema": "bangumi_missingness_taxonomy_v1",
        "generated_at": "2027-01-02",
        "total_catalog": len(catalog),
        "missing_bangumi_total": len(missing),
        "structural_or_merged_count": structural,
        "structural_share_pct": round(100.0 * structural / max(1, len(missing)), 1),
        "high_members_ge_50k": sum(1 for m in missing if m["members"] >= 50000),
        "by_reason": dict(buckets.most_common()),
        "by_era": dict(sorted(by_era.items())),
        "by_format": dict(by_fmt.most_common()),
        "top_missing_high_members": missing[:20],
        "verified_merged_ids": sorted(KNOWN_MERGED_IDS),
        "verdict": (
            f"Of {len(missing)} titles missing Bangumi scores, {structural} ({round(100.0 * structural / max(1, len(missing)), 1)}%) "
            f"are structural/merged cases (split-cours, OVAs, specials sharing a parent Bangumi subject, or below-threshold cached hits). "
            f"Missing IDs stay un-imputed to prevent double-counting."
        ),
    }
