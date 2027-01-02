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
from .enricher_review_metrics import (
    aggregate_mal_reactions,
    compute_reviewer_baselines,
    is_quantitative_review_sample,
    is_review_funny_dominated,
    resolve_observed_cross_platform_scores_impl,
)

__all__ = [
    "_CN_STUDIOS",
    "_CN_TITLES",
    "classify_origin",
    "compute_age_months",
    "is_quantitative_review_sample",
    "is_review_funny_dominated",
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


@lru_cache(maxsize=1)
def _load_anilist_reviews_supplement_cached() -> Dict[str, Any]:
    data = _load_first_existing_json(os.path.join("data", "anilist_reviews_supplement.json"))
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=1)
def _load_reviewer_baselines_cached() -> Dict[str, Any]:
    """Empirical-Bayes-shrunk per-reviewer mean ratings from real authored review caches."""
    return compute_reviewer_baselines(
        _load_aggregated_reviews_raw_cached(),
        _load_jikan_supplement_map_cached(),
        _load_mal_newest_map_cached(),
        _load_anilist_reviews_supplement_cached(),
    )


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
    """Return strictly observed platform scores without synthetic imputation."""
    return resolve_observed_cross_platform_scores_impl(
        item,
        mal_score,
        exact_anilist_score_fn=exact_anilist_score_from_cache,
        al_entry=al_entry,
        bgm_entry=bgm_entry,
        anidb_entry=anidb_entry,
        filmarks_entry=filmarks_entry,
    )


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
    """Aggregate authentic 7-bucket MAL reaction counts for title pages."""
    mid_s = str(mal_id or "")
    if not mid_s.isdigit():
        return None
    j_map = _load_jikan_supplement_map_cached()
    return aggregate_mal_reactions(j_map.get(mid_s))


def resolve_local_poster(new_it: Dict[str, Any], *, copy_from_archive: bool = False) -> None:
    """Thin re-export preserving monkeypatching of `enricher_helpers._BASE_DIR`."""
    _resolve_local_poster_impl(new_it, copy_from_archive=copy_from_archive, base_dir=_BASE_DIR)
