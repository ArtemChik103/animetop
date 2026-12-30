"""
Clean Helper Utilities for AnimeTop Enrichment Pipeline:
- Cached loading of AniList metadata (stats, histograms, relations, dates)
- Cached loading of aggregated & historical MAL reviews
- Real age_months calculation & observed-only cross-platform extraction
- Episode & local poster resolution without synthetic score fabrication
"""

import gzip
import json
import os
from collections import Counter
from datetime import datetime
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

try:
    import orjson as _orjson
except ImportError:
    _orjson = None  # type: ignore[assignment]

from .cultural import exact_anilist_score_from_cache
from .enricher_media import (
    _CN_STUDIOS,
    _CN_TITLES,
    classify_origin,
    compute_age_months,
    parse_members,
    resolve_anime_episodes,
)
from .enricher_media import (
    resolve_local_poster as _resolve_local_poster_impl,
)

__all__ = [
    "_CN_STUDIOS",
    "_CN_TITLES",
    "classify_origin",
    "compute_age_months",
    "parse_members",
    "resolve_anime_episodes",
    "resolve_local_poster",
]

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

_DEFAULT_REF_DATE = datetime.now()
_REF_YEAR = _DEFAULT_REF_DATE.year
_REF_MONTH = _DEFAULT_REF_DATE.month


def _load_first_existing_json(rel_path: str) -> Any:
    candidates = [
        os.path.join(_BASE_DIR, rel_path),
        os.path.join(os.getcwd(), rel_path),
        rel_path.replace(os.sep, "/"),
    ]
    if not rel_path.endswith(".gz"):
        candidates += [f"{c}.gz" for c in list(candidates)]
    for path in candidates:
        if os.path.exists(path):
            try:
                if path.endswith(".gz"):
                    with gzip.open(path, "rb") as gf:
                        raw_bytes = gf.read()
                    return _orjson.loads(raw_bytes) if _orjson is not None else json.loads(raw_bytes.decode("utf-8"))
                if _orjson is not None:
                    with open(path, "rb") as bf:
                        return _orjson.loads(bf.read())
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return None


@lru_cache(maxsize=1)
def _load_raw_anime_map_cached() -> Dict[Any, Dict[str, Any]]:
    raw_data = _load_first_existing_json(os.path.join("data", "summer_2026_raw.json"))
    if not isinstance(raw_data, dict):
        return {}
    raw_map: Dict[Any, Dict[str, Any]] = {}
    for a in raw_data.get("top_scored", []):
        if "id" in a:
            raw_map[a["id"]] = a
            raw_map[str(a["id"])] = a
        if "title" in a:
            raw_map[a["title"].lower().strip()] = a
    return raw_map


def load_raw_anime_map() -> Dict[Any, Dict[str, Any]]:
    return dict(_load_raw_anime_map_cached())


@lru_cache(maxsize=1)
def _load_aggregated_reviews_raw_cached() -> List[Dict[str, Any]]:
    rev_data = _load_first_existing_json(os.path.join("data", "full_aggregated_reviews.json"))
    if rev_data is None:
        rev_data = _load_first_existing_json(os.path.join("data", "full_aggregated_reviews.json.gz"))
    return rev_data if isinstance(rev_data, list) else []


@lru_cache(maxsize=1)
def _load_aggregated_reviews_map_cached() -> Dict[Any, Dict[str, Any]]:
    rev_data = _load_aggregated_reviews_raw_cached()
    if not rev_data:
        return {}
    rev_map: Dict[Any, Dict[str, Any]] = {}
    for entry in rev_data:
        if "id" in entry:
            rev_map[entry["id"]] = entry
            rev_map[str(entry["id"])] = entry
        if "mal_id" in entry:
            rev_map[entry["mal_id"]] = entry
            rev_map[str(entry["mal_id"])] = entry
        if "title" in entry:
            rev_map[entry["title"].lower().strip()] = entry
    return rev_map


def load_aggregated_reviews_map() -> Dict[Any, Dict[str, Any]]:
    return dict(_load_aggregated_reviews_map_cached())


@lru_cache(maxsize=1)
def _load_historical_reviews_map_cached() -> Dict[str, Dict[str, Any]]:
    data = _load_first_existing_json(os.path.join("data", "historical_reviews_cache.json"))
    return data if isinstance(data, dict) else {}


def load_historical_reviews_map() -> Dict[str, Dict[str, Any]]:
    return _load_historical_reviews_map_cached()


@lru_cache(maxsize=1)
def _load_anilist_metadata_cache_cached() -> Dict[str, Any]:
    data = _load_first_existing_json(os.path.join("data", "anilist_metadata_cache.json"))
    return data if isinstance(data, dict) else {}


def load_anilist_metadata_cache() -> Dict[str, Any]:
    return _load_anilist_metadata_cache_cached()


@lru_cache(maxsize=1)
def _load_mal_statistics_cache_cached() -> Dict[str, Dict[str, int]]:
    data = _load_first_existing_json(os.path.join("data", "mal_statistics_cache.json"))
    return data if isinstance(data, dict) else {}


def load_mal_statistics_cache() -> Dict[str, Dict[str, int]]:
    return _load_mal_statistics_cache_cached()


@lru_cache(maxsize=1)
def _load_bangumi_cache_cached() -> Dict[str, Dict[str, Any]]:
    data = _load_first_existing_json(os.path.join("data", "bangumi_cache.json"))
    return data if isinstance(data, dict) else {}


def load_bangumi_cache() -> Dict[str, Dict[str, Any]]:
    return _load_bangumi_cache_cached()


@lru_cache(maxsize=1)
def _load_anidb_cache_cached() -> Dict[str, Dict[str, Any]]:
    data = _load_first_existing_json(os.path.join("data", "anidb_cache.json"))
    return data if isinstance(data, dict) else {}


def load_anidb_cache() -> Dict[str, Dict[str, Any]]:
    return _load_anidb_cache_cached()


@lru_cache(maxsize=1)
def _load_filmarks_cache_cached() -> Dict[str, Dict[str, Any]]:
    data = _load_first_existing_json(os.path.join("data", "filmarks_cache.json"))
    return data if isinstance(data, dict) else {}


def load_filmarks_cache() -> Dict[str, Dict[str, Any]]:
    return _load_filmarks_cache_cached()


@lru_cache(maxsize=1)
def _load_absa_llm_cache_cached() -> Dict[str, Dict[str, Any]]:
    data = _load_first_existing_json(os.path.join("data", "absa_llm_cache.json"))
    return data if isinstance(data, dict) else {}


def load_absa_llm_cache() -> Dict[str, Dict[str, Any]]:
    return _load_absa_llm_cache_cached()


@lru_cache(maxsize=1)
def _load_absa_ensemble_cache_cached() -> Dict[str, Dict[str, Any]]:
    data = _load_first_existing_json(os.path.join("data", "absa_ensemble_cache.json"))
    if isinstance(data, dict) and isinstance(data.get("titles"), dict):
        return data["titles"]
    return {}


def load_absa_ensemble_cache() -> Dict[str, Dict[str, Any]]:
    return _load_absa_ensemble_cache_cached()


@lru_cache(maxsize=1)
def _load_rating_timeline_cache_cached() -> Dict[str, List[Dict[str, Any]]]:
    data = _load_first_existing_json(os.path.join("data", "rating_timeline_cache.json"))
    return data if isinstance(data, dict) else {}


def load_rating_timeline_cache() -> Dict[str, List[Dict[str, Any]]]:
    return _load_rating_timeline_cache_cached()


@lru_cache(maxsize=1)
def _load_jikan_supplement_map_cached() -> Dict[str, List[Dict[str, Any]]]:
    data = _load_first_existing_json(os.path.join("data", "jikan_reviews_supplement.json"))
    if data is None:
        data = _load_first_existing_json(os.path.join("data", "jikan_reviews_supplement.json.gz"))
    if isinstance(data, dict):
        return {
            str(k): v
            for k, v in data.items()
            if str(k).isdigit() and isinstance(v, list)
        }
    if isinstance(data, list):
        return {
            str(ent["mal_id"]): ent["reviews"]
            for ent in data
            if isinstance(ent, dict) and str(ent.get("mal_id") or "").isdigit() and isinstance(ent.get("reviews"), list)
        }
    return {}


@lru_cache(maxsize=1)
def _load_jikan_supplement_cached() -> List[Dict[str, Any]]:
    return [
        {"mal_id": int(k), "reviews": v}
        for k, v in _load_jikan_supplement_map_cached().items()
    ]


@lru_cache(maxsize=1)
def _load_mal_newest_map_cached() -> Dict[str, List[Dict[str, Any]]]:
    data = _load_first_existing_json(os.path.join("data", "mal_reviews_newest_cache.json"))
    if data is None:
        data = _load_first_existing_json(os.path.join("data", "mal_reviews_newest_cache.json.gz"))
    if isinstance(data, dict):
        return {
            str(k): v
            for k, v in data.items()
            if str(k).isdigit() and isinstance(v, list)
        }
    return {}


def is_quantitative_review_sample(review: Dict[str, Any], *, complete_population: bool = False) -> bool:
    """
    Returns True if a review comes from a sampling mode suitable for numeric rev_adj scoring.

    MAL's page-1 `sort=suggested` feed intentionally surfaces polarizing / high-engagement
    contrarian reviews on popular anime (e.g., FLCL -2.34, Toradora! -2.23, Frieren -2.84 vs
    mal_score), which is ideal for balanced qualitative ABSA prose but severely biases numeric
    mean scores and 5-year survival audits. A `mal_direct` sample is valid for numeric scoring
    when either (a) it came from chronological `sort=newest`, or (b) the title has <20 total
    MAL reviews (`complete_population=True`), so page 1 contains every review on MAL.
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


@lru_cache(maxsize=1)
def _load_anilist_reviews_supplement_cached() -> Dict[str, Any]:
    data = _load_first_existing_json(os.path.join("data", "anilist_reviews_supplement.json"))
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=1)
def _load_reviewer_baselines_cached() -> Dict[str, Any]:
    """
    Computes Empirical-Bayes-shrunk per-reviewer mean ratings from full_aggregated_reviews.json
    (real author histories across 8,700+ reviewers, 5,100+ with >=2 reviews).
    """
    rev_data = _load_aggregated_reviews_raw_cached()
    jikan_sup_map = _load_jikan_supplement_map_cached()
    mal_newest_map = _load_mal_newest_map_cached()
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
    # Merge verified AniList author baselines (al:<name> -> real statistics.anime.meanScore / 10)
    al_sup = _load_anilist_reviews_supplement_cached()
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


def load_reviewer_baselines() -> Dict[str, Any]:
    return _load_reviewer_baselines_cached()


def resolve_observed_cross_platform_scores(
    item: Dict[str, Any],
    mal_score: float,
    al_entry: Optional[Dict[str, Any]] = None,
    bgm_entry: Optional[Dict[str, Any]] = None,
    anidb_entry: Optional[Dict[str, Any]] = None,
    filmarks_entry: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Optional[float]], List[str], List[str]]:
    """
    Returns strictly observed platform scores without synthetic imputation:
    - mal: mal_score
    - anilist: exact histogram mean from AniList cache, or meanScore, or cross_platform_scores['anilist']
    - bangumi: real Bangumi API cache entry (votes >= 20) or explicit item field
    - anidb: real AniDB HTTP API cache entry (votes >= 50) or explicit item field
    - filmarks: real Filmarks cache entry (1.0..5.0) or explicit item field
    """
    raw_cp = item.get("cross_platform_scores")
    cp_scores: Dict[str, Any] = raw_cp if isinstance(raw_cp, dict) else {}

    mal_val: Optional[float] = float(cp_scores.get("mal") or mal_score) if (cp_scores.get("mal") or mal_score) else None
    al_val = exact_anilist_score_from_cache(al_entry)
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
        # Gate noisy low-vote entries once real vote counts have been parsed (votes > 0)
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


def _pick_nonempty_review_entry(
    reviews_map: Dict[Any, Any],
    item: Dict[str, Any],
    mal_id: Any,
    en_title: str,
) -> Optional[Dict[str, Any]]:
    """Returns the first review entry with actual reviews/count, skipping empty placeholder dicts."""
    keys = (
        item.get("id"),
        str(item.get("id")) if item.get("id") is not None else None,
        mal_id,
        str(mal_id) if mal_id is not None else None,
        en_title.lower().strip() if en_title else None,
    )
    fallback: Optional[Dict[str, Any]] = None
    for k in keys:
        if k is None or k == "":
            continue
        ent = reviews_map.get(k)
        if not isinstance(ent, dict):
            continue
        if ent.get("reviews") or int(ent.get("review_count") or 0) > 0:
            return ent
        if fallback is None:
            fallback = ent
    return fallback


def attach_combined_reviews_detailed(
    new_it: Dict[str, Any],
    reviews_map: Dict[Any, Any],
    hist_reviews_map: Dict[str, Any],
    en_title: str,
) -> Tuple[List[Dict[str, Any]], List[float], List[float], int]:
    """
    Combines reviews from full_aggregated_reviews.json and historical_reviews_cache.json
    (from real_mal_reviews.parquet), deduplicating by prefix while keeping
    (combined_reviews, combined_scores) strictly 1-to-1 so Reviewer Mean-Centering and
    credibility weights apply to EVERY authored review.
    Unauthored extra ratings from historical_reviews_cache.json['all_ratings'] are
    returned separately in extra_scores (deduplicated against included review scores).
    """
    mal_id = new_it.get("mal_id") or new_it.get("id")
    rev_entry = _pick_nonempty_review_entry(reviews_map, new_it, mal_id, en_title)
    hist_entry = hist_reviews_map.get(str(mal_id)) if mal_id else None
    jikan_sup_map = _load_jikan_supplement_map_cached()
    mal_newest_map = _load_mal_newest_map_cached()
    mid_key = str(mal_id) if mal_id else ""
    mal_sup_complete = False
    if mid_key and mid_key in mal_newest_map:
        mal_sup_revs: Optional[List[Dict[str, Any]]] = mal_newest_map[mid_key]
    elif mid_key and mid_key in jikan_sup_map:
        mal_sup_revs = jikan_sup_map[mid_key]
        mal_sup_complete = 0 < len(mal_sup_revs) < 20
    else:
        mal_sup_revs = None
    al_sup = _load_anilist_reviews_supplement_cached()
    al_sup_revs = (al_sup.get("reviews_by_mal") or {}).get(str(mal_id)) if mal_id else None

    combined: List[Dict[str, Any]] = []
    combined_scores: List[float] = []
    seen_snippets = set()
    hist_included_rating_counts: Counter[int] = Counter()

    def _extract_score(r: Dict[str, Any]) -> Optional[float]:
        sc = r.get("score") if r.get("score") is not None else r.get("rating")
        if sc is None:
            return None
        try:
            fv = float(sc)
        except (TypeError, ValueError):
            return None
        return fv if 1.0 <= fv <= 10.0 else None

    for src_tag, src_list in (
        ("item", new_it.get("reviews") or []),
        ("agg", (rev_entry.get("reviews") or []) if isinstance(rev_entry, dict) else []),
        ("hist", (hist_entry.get("reviews") or []) if isinstance(hist_entry, dict) else []),
        ("mal_supp", mal_sup_revs if isinstance(mal_sup_revs, list) else []),
        ("anilist", al_sup_revs if isinstance(al_sup_revs, list) else []),
    ):
        for r in src_list:
            if not isinstance(r, dict):
                continue
            if src_tag == "mal_supp" and not is_quantitative_review_sample(r, complete_population=mal_sup_complete):
                continue
            txt = str(r.get("text") or "")
            sig = txt[:60].lower().strip()
            if sig and sig in seen_snippets:
                continue
            sc = _extract_score(r)
            if sc is None:
                continue
            if sig:
                seen_snippets.add(sig)
            if not r.get("is_funny_dominated") and is_review_funny_dominated(r):
                r = {**r, "is_funny_dominated": True}
            combined.append(r)
            combined_scores.append(sc)
            if src_tag == "hist":
                hist_included_rating_counts[int(round(sc))] += 1

    extra_scores: List[float] = []
    if isinstance(hist_entry, dict) and hist_entry.get("all_ratings"):
        remaining_to_subtract = Counter(hist_included_rating_counts)
        for raw_sc in hist_entry["all_ratings"]:
            try:
                fv = float(raw_sc)
            except (TypeError, ValueError):
                continue
            if not (1.0 <= fv <= 10.0):
                continue
            bucket = int(round(fv))
            if remaining_to_subtract[bucket] > 0:
                remaining_to_subtract[bucket] -= 1
                continue
            extra_scores.append(fv)

    total_count = max(
        len(combined) + len(extra_scores),
        int((rev_entry or {}).get("review_count") or 0),
        int((hist_entry or {}).get("total_parquet_reviews") or 0),
    )
    new_it["reviews"] = combined
    new_it["n_revs"] = total_count
    return combined, combined_scores, extra_scores, total_count


def attach_combined_reviews(
    new_it: Dict[str, Any],
    reviews_map: Dict[Any, Any],
    hist_reviews_map: Dict[str, Any],
    en_title: str,
) -> Tuple[List[Dict[str, Any]], List[float], int]:
    """Backwards-compatible wrapper returning strictly aligned (combined, combined_scores, total_count)."""
    combined, combined_scores, _extra_scores, total_count = attach_combined_reviews_detailed(
        new_it, reviews_map, hist_reviews_map, en_title
    )
    return combined, combined_scores, total_count


def summarize_mal_reactions(mal_id: Any) -> Optional[Dict[str, Any]]:
    """
    Aggregates authentic 7-bucket MAL reaction counts across cached direct-MAL reviews
    for display on title pages (anti-meme transparency widget).
    """
    mid_s = str(mal_id or "")
    if not mid_s.isdigit():
        return None
    j_map = _load_jikan_supplement_map_cached()
    revs = j_map.get(mid_s)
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


def resolve_local_poster(new_it: Dict[str, Any], *, copy_from_archive: bool = False) -> None:
    """Thin re-export preserving monkeypatching of `enricher_helpers._BASE_DIR`."""
    _resolve_local_poster_impl(new_it, copy_from_archive=copy_from_archive, base_dir=_BASE_DIR)
