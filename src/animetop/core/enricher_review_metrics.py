"""Pure review sampling, anti-meme reaction filtering, reviewer baseline, and platform resolution helpers."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple


def is_quantitative_review_sample(review: Dict[str, Any], *, complete_population: bool = False) -> bool:
    """
    Returns True if a review comes from a sampling mode suitable for numeric rev_adj scoring.

    MAL's page-1 `sort=suggested` feed intentionally surfaces polarizing / high-engagement
    contrarian reviews on popular anime (ideal for qualitative ABSA prose, biased for numeric
    means). A `mal_direct` sample is valid for numeric scoring when either (a) it came from
    chronological `sort=newest`, or (b) the title has <20 total MAL reviews (`complete_population=True`).
    """
    if review.get("source") == "mal_direct" and review.get("sort") != "newest" and not complete_population:
        return False
    return True


def is_review_funny_dominated(review: Dict[str, Any]) -> bool:
    """
    Detect reaction-bait / meme-dominated reviews strictly from exogenous reaction counts
    (never inspecting the review score). Uses a >=10 reaction floor to avoid penalizing tiny samples.
    """
    if bool(review.get("is_funny_dominated")):
        return True
    rx = review.get("reactions")
    if not isinstance(rx, dict):
        return False
    meme = max(0, int(rx.get("funny") or 0)) + max(0, int(rx.get("confusing") or 0))
    substantive = (
        max(0, int(rx.get("nice") or 0))
        + max(0, int(rx.get("love_it") or 0))
        + max(0, int(rx.get("informative") or 0))
        + max(0, int(rx.get("well_written") or 0))
        + max(0, int(rx.get("creative") or 0))
    )
    total = meme + substantive
    return total >= 10 and meme > substantive


def compute_reviewer_baselines(
    rev_data: List[Any],
    jikan_sup_map: Dict[str, List[Dict[str, Any]]],
    mal_newest_map: Dict[str, List[Dict[str, Any]]],
    al_sup: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute Empirical-Bayes-shrunk per-reviewer mean ratings from real authored review caches."""
    quant_sup_entries: List[Dict[str, Any]] = []
    for mid_s, revs in jikan_sup_map.items():
        if mid_s in mal_newest_map:
            quant_sup_entries.append({"mal_id": int(mid_s), "reviews": mal_newest_map[mid_s], "_complete_pop": False})
        elif 0 < len(revs) < 20:
            quant_sup_entries.append({"mal_id": int(mid_s), "reviews": revs, "_complete_pop": True})
    for mid_s, revs in mal_newest_map.items():
        if mid_s not in jikan_sup_map:
            quant_sup_entries.append({"mal_id": int(mid_s), "reviews": revs, "_complete_pop": False})
    combined_sources = list(rev_data) + quant_sup_entries
    if not combined_sources:
        return {"global_mean": 7.50, "user_means": {}, "user_counts": {}, "source_summary": "none"}
    user_sums: Dict[str, float] = {}
    user_cnts: Dict[str, int] = {}
    tot_sum = 0.0
    tot_cnt = 0
    for ent in combined_sources:
        is_complete = bool(ent.get("_complete_pop", False))
        for rev in (ent.get("reviews") or []):
            if not isinstance(rev, dict) or not is_quantitative_review_sample(rev, complete_population=is_complete):
                continue
            u = rev.get("username") or rev.get("user") or rev.get("author")
            sc = rev.get("score") if rev.get("score") is not None else rev.get("rating")
            if sc is None:
                continue
            try:
                sf = float(sc)
            except (TypeError, ValueError):
                continue
            if sf < 1.0 or sf > 10.0:
                continue
            tot_sum += sf
            tot_cnt += 1
            if u:
                uk = str(u).strip().lower()
                if uk:
                    user_sums[uk] = user_sums.get(uk, 0.0) + sf
                    user_cnts[uk] = user_cnts.get(uk, 0) + 1
    global_mean = (tot_sum / float(tot_cnt)) if tot_cnt > 0 else 7.50
    k_u = 4.0
    user_means = {
        uk: round((user_sums[uk] + k_u * global_mean) / (float(user_cnts[uk]) + k_u), 4)
        for uk in user_sums
        if user_cnts[uk] >= 2
    }
    user_counts_out: Dict[str, int] = {uk: user_cnts[uk] for uk in user_means}
    al_user_means = al_sup.get("user_means") or {}
    al_user_counts = al_sup.get("user_counts") or {}
    al_merged = 0
    for uk, val in al_user_means.items():
        try:
            fv = float(val)
        except (TypeError, ValueError):
            continue
        if 1.0 <= fv <= 10.0:
            user_means[str(uk)] = round(fv, 4)
            user_counts_out[str(uk)] = int(al_user_counts.get(uk) or 10)
            al_merged += 1
    src_parts = ["full_aggregated_reviews"]
    if quant_sup_entries:
        src_parts.append("jikan_supplement")
    if al_merged > 0:
        src_parts.append(f"anilist_authors({al_merged})")
    return {
        "global_mean": round(global_mean, 4),
        "user_means": user_means,
        "user_counts": user_counts_out,
        "source_summary": "+".join(src_parts),
    }


def resolve_observed_cross_platform_scores_impl(
    item: Dict[str, Any],
    mal_score: float,
    *,
    exact_anilist_score_fn: Callable[[Optional[Dict[str, Any]]], Optional[float]],
    al_entry: Optional[Dict[str, Any]] = None,
    bgm_entry: Optional[Dict[str, Any]] = None,
    anidb_entry: Optional[Dict[str, Any]] = None,
    filmarks_entry: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Optional[float]], List[str], List[str]]:
    """Return strictly observed platform scores without synthetic imputation."""
    raw_cp = item.get("cross_platform_scores")
    cp_scores: Dict[str, Any] = raw_cp if isinstance(raw_cp, dict) else {}

    mal_val: Optional[float] = float(cp_scores.get("mal") or mal_score) if (cp_scores.get("mal") or mal_score) else None
    al_val = exact_anilist_score_fn(al_entry)
    if al_val is None and cp_scores.get("anilist") is not None:
        al_val = float(cp_scores["anilist"])

    bgm_val: Optional[float] = None
    if isinstance(bgm_entry, dict) and float(bgm_entry.get("score") or 0) > 0 and int(bgm_entry.get("votes") or 0) >= 20:
        bgm_val = float(bgm_entry["score"])
    elif cp_scores.get("bangumi") is not None:
        bgm_val = float(cp_scores["bangumi"])

    anidb_val: Optional[float] = None
    if isinstance(anidb_entry, dict) and float(anidb_entry.get("score") or 0) > 0 and int(anidb_entry.get("votes") or 0) >= 50:
        anidb_val = float(anidb_entry["score"])
    elif cp_scores.get("anidb") is not None:
        anidb_val = float(cp_scores["anidb"])

    film_val: Optional[float] = None
    if isinstance(filmarks_entry, dict) and 0.5 < float(filmarks_entry.get("score") or 0) <= 5.0:
        fm_votes = int(filmarks_entry.get("votes") or 0)
        if fm_votes == 0 or fm_votes >= 20:
            film_val = float(filmarks_entry["score"])
    elif cp_scores.get("filmarks") is not None:
        film_val = float(cp_scores["filmarks"])

    scores: Dict[str, Optional[float]] = {
        "mal": mal_val,
        "anilist": al_val,
        "bangumi": bgm_val,
        "anidb": anidb_val,
        "filmarks": film_val,
    }
    observed = [k for k, v in scores.items() if v is not None and v > 0]
    missing = [k for k in ("mal", "anilist", "bangumi", "anidb", "filmarks") if k not in observed]
    return scores, observed, missing


def aggregate_mal_reactions(revs: Optional[List[Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
    """Aggregate authentic 7-bucket MAL reaction counts for anti-meme transparency widgets."""
    if not isinstance(revs, list) or not revs:
        return None
    buckets = ("nice", "love_it", "funny", "confusing", "informative", "well_written", "creative")
    totals = {b: 0 for b in buckets}
    overall = 0
    meme_filtered = 0
    with_rx = 0
    for r in revs:
        if not isinstance(r, dict):
            continue
        if is_review_funny_dominated(r):
            meme_filtered += 1
        rx = r.get("reactions")
        if isinstance(rx, dict) and rx:
            with_rx += 1
            for b in buckets:
                totals[b] += max(0, int(rx.get(b) or 0))
            overall += max(0, int(rx.get("overall") or 0))
    if with_rx == 0 or overall == 0:
        return None
    substantive = totals["nice"] + totals["love_it"] + totals["informative"] + totals["well_written"] + totals["creative"]
    return {
        "reviews_with_rx": with_rx,
        "overall": overall,
        "substantive": substantive,
        "meme_filtered": meme_filtered,
        "buckets": totals,
    }
