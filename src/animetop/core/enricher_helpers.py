"""
Clean Helper Utilities for AnimeTop Enrichment Pipeline:
- Cached loading of AniList metadata (stats, histograms, relations, dates)
- Cached loading of aggregated & historical MAL reviews
- Real age_months calculation & observed-only cross-platform extraction
- Episode & local poster resolution without synthetic score fabrication
"""

import json
import os
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

try:
    import orjson as _orjson
except ImportError:
    _orjson = None  # type: ignore[assignment]

from .cultural import exact_anilist_score_from_cache

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

_REF_YEAR = 2026
_REF_MONTH = 12

_CN_STUDIOS = (
    "bilibili", "tencent", "sparkly", "foch", "motion magic", "studio lan",
    "haoliners", "b.cmay", "wonder cat", "samsara", "sharefun", "bedream",
    "original force", "colored pencil", "manhoo", "shenman", "garden culture",
    "cloud art", "year young",
)

_CN_TITLES = (
    "link click", "false memory", "renegade immortal", "swallowed star",
    "battle through the heavens", "soul land", "tales of herding", "perfect world",
    "record of a mortal", "will eternal", "heaven official", "fog hill",
    "scissor seven", "mo dao zu shi", "daily life of the immortal",
    "lord of the mysteries", "dragon raja", "to be hero x", "lord of the martial",
    "mu shen ji", "wanmei shijie", "shixiong a shixiong", "beyond time's gaze",
)


def _load_first_existing_json(rel_path: str) -> Any:
    candidates = [
        os.path.join(_BASE_DIR, rel_path),
        os.path.join(os.getcwd(), rel_path),
        rel_path.replace(os.sep, "/"),
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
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
def _load_aggregated_reviews_map_cached() -> Dict[Any, Dict[str, Any]]:
    rev_data = _load_first_existing_json(os.path.join("data", "full_aggregated_reviews.json"))
    if not isinstance(rev_data, list):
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
def _load_reviewer_baselines_cached() -> Dict[str, Any]:
    """
    Computes Empirical-Bayes-shrunk per-reviewer mean ratings from full_aggregated_reviews.json
    (real author histories across 8,700+ reviewers, 5,100+ with >=2 reviews).
    """
    rev_data = _load_first_existing_json(os.path.join("data", "full_aggregated_reviews.json"))
    if not isinstance(rev_data, list):
        return {"global_mean": 7.50, "user_means": {}, "user_counts": {}}
    user_sums: Dict[str, float] = {}
    user_cnts: Dict[str, int] = {}
    tot_sum = 0.0
    tot_cnt = 0
    for ent in rev_data:
        for rev in (ent.get("reviews") or []):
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
    return {
        "global_mean": round(global_mean, 4),
        "user_means": user_means,
        "user_counts": {uk: user_cnts[uk] for uk in user_means},
    }


def load_reviewer_baselines() -> Dict[str, Any]:
    return _load_reviewer_baselines_cached()


def parse_members(val: Any) -> int:
    if isinstance(val, (int, float)):
        return int(val)
    if isinstance(val, str):
        val_clean = val.strip().lower()
        if val_clean.endswith("k"):
            try:
                return int(float(val_clean[:-1]) * 1000)
            except ValueError:
                return 50000
        if val_clean.endswith("m"):
            try:
                return int(float(val_clean[:-1]) * 1000000)
            except ValueError:
                return 50000
        try:
            return int(val_clean)
        except ValueError:
            return 50000
    return 50000


def classify_origin(item: Dict[str, Any], studio: str, en_title: str) -> Tuple[str, bool]:
    studio_lower = (studio or "").lower()
    en_lower = (en_title or "").lower()
    is_cn = bool(
        item.get("is_donghua")
        or item.get("country") == "CN"
        or any(x in studio_lower for x in _CN_STUDIOS)
        or any(x in en_lower for x in _CN_TITLES)
    )
    return ("CN" if is_cn else "JP"), is_cn


def resolve_anime_episodes(item: Dict[str, Any], raw_map: Dict[Any, Any], al_entry: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    raw_item = raw_map.get(item.get("id")) or raw_map.get(str(item.get("id"))) or {}
    info = (raw_item.get("info", "") or item.get("info", "") or "").strip()
    cat = (raw_item.get("category", "") or item.get("category", "") or item.get("format", "") or "").strip()
    cat_lower = cat.lower()

    episodes_aired = item.get("episodes_aired") if item.get("episodes_aired") is not None else raw_item.get("episodes_aired")
    episodes_total = item.get("episodes_total") if item.get("episodes_total") is not None else raw_item.get("episodes_total")
    if episodes_total is None and isinstance(al_entry, dict) and al_entry.get("episodes"):
        episodes_total = int(al_entry["episodes"])

    al_status = (al_entry.get("status") if isinstance(al_entry, dict) else None) or ""
    item_status = (item.get("status") or "").lower()
    is_releasing = (al_status == "RELEASING") or ("currently airing" in item_status)

    if ("movie" in cat_lower or "special" in cat_lower) and (episodes_total is None or int(episodes_total) <= 1) and (episodes_aired is None or int(episodes_aired) <= 1):
        label_kind = "Фильм" if "movie" in cat_lower else "Спешл"
        return {
            "episodes_aired": 1,
            "episodes_total": 1,
            "episodes_label": f"1 эп. ({label_kind} / Завершён)",
            "format_type": "movie_special",
            "airing_status": "finished_airing",
        }

    if episodes_aired is not None:
        aired = int(episodes_aired)
        total = int(episodes_total) if episodes_total is not None else None
        if total and aired >= total and not is_releasing:
            return {
                "episodes_aired": total,
                "episodes_total": total,
                "episodes_label": f"{total} эп. (Завершён)",
                "format_type": "ona_series" if "ona" in cat_lower else "tv_series",
                "airing_status": "finished_airing",
            }
        if total and aired < total:
            return {
                "episodes_aired": aired,
                "episodes_total": total,
                "episodes_label": f"Вышло {aired} из {total} эп. (онгоинг)",
                "format_type": "ona_ongoing" if "ona" in cat_lower else "tv_ongoing",
                "airing_status": "currently_airing",
            }
        if is_releasing:
            return {
                "episodes_aired": aired,
                "episodes_total": total,
                "episodes_label": f"Онгоинг: {aired} эп.",
                "format_type": "long_running",
                "airing_status": "currently_airing",
            }
        return {
            "episodes_aired": aired,
            "episodes_total": aired,
            "episodes_label": f"{aired} эп. (Завершён)",
            "format_type": "ona_series" if "ona" in cat_lower else "tv_series",
            "airing_status": "finished_airing",
        }

    match_eps = re.search(r"(\d+)\s*eps?", info, re.I)
    if match_eps:
        total_eps = int(match_eps.group(1))
        return {
            "episodes_aired": total_eps,
            "episodes_total": total_eps,
            "episodes_label": f"{total_eps} эп. (Завершён)",
            "format_type": "tv_series",
            "airing_status": "currently_airing" if is_releasing else "finished_airing",
        }

    eps_fallback = int(episodes_total or 12)
    return {
        "episodes_aired": eps_fallback,
        "episodes_total": eps_fallback,
        "episodes_label": f"{eps_fallback} эп.",
        "format_type": "tv_series",
        "airing_status": "currently_airing" if is_releasing else "finished_airing",
    }


def compute_age_months(
    item: Dict[str, Any],
    al_entry: Optional[Dict[str, Any]] = None,
    ref_year: int = _REF_YEAR,
    ref_month: int = _REF_MONTH,
) -> Tuple[float, bool]:
    """
    Computes months elapsed since finale (or since startDate when ongoing) relative to reference date.
    Long-running RELEASING series (e.g. One Piece 1999, Detective Conan 1996) accurately report their
    true age in months instead of being misclassified as 0.5-month fresh releases.
    Returns (age_months, is_ongoing).
    """
    status_str = str(item.get("status") or "").lower()
    al_status = str((al_entry or {}).get("status") or "").upper()
    is_ongoing = (al_status == "RELEASING") or ("currently airing" in status_str)

    if is_ongoing:
        start_d = (al_entry or {}).get("startDate") or {}
        sy = start_d.get("year")
        sm = start_d.get("month") or 6
        if not sy:
            ry = item.get("release_year") or item.get("year")
            if ry and str(ry).isdigit():
                sy = int(ry)
                season = str(item.get("release_season") or item.get("season") or "").lower()
                sm = {"winter": 1, "spring": 4, "summer": 7, "fall": 10}.get(season, 6)
        if not sy:
            return 0.5, True
        months_s = (int(ref_year) - int(sy)) * 12 + (int(ref_month) - int(sm))
        return max(0.5, float(months_s)), True

    end_d = (al_entry or {}).get("endDate") or (al_entry or {}).get("startDate") or {}
    y = end_d.get("year")
    m = end_d.get("month") or 6
    if not y:
        ry = item.get("release_year") or item.get("year")
        if ry and str(ry).isdigit():
            y = int(ry)
            season = str(item.get("release_season") or item.get("season") or "").lower()
            m = {"winter": 3, "spring": 6, "summer": 9, "fall": 12}.get(season, 7)

    if not y:
        return 24.0, False

    months = (int(ref_year) - int(y)) * 12 + (int(ref_month) - int(m))
    return max(0.5, float(months)), False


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
    - anidb: real AniDB HTTP API cache entry (votes >= 20) or explicit item field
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


def attach_combined_reviews(
    new_it: Dict[str, Any],
    reviews_map: Dict[Any, Any],
    hist_reviews_map: Dict[str, Any],
    en_title: str,
) -> Tuple[List[Dict[str, Any]], List[float], int]:
    """
    Combines reviews from full_aggregated_reviews.json and historical_reviews_cache.json
    (from real_mal_reviews.parquet), deduplicating by prefix/date.
    Returns (combined_reviews, all_numeric_ratings, total_review_count).
    """
    mal_id = new_it.get("mal_id") or new_it.get("id")
    rev_entry = (
        reviews_map.get(new_it.get("id"))
        or reviews_map.get(str(new_it.get("id")))
        or reviews_map.get(mal_id)
        or reviews_map.get(str(mal_id))
        or reviews_map.get(en_title.lower().strip())
    )
    hist_entry = hist_reviews_map.get(str(mal_id)) if mal_id else None

    combined: List[Dict[str, Any]] = []
    seen_snippets = set()

    for r in (new_it.get("reviews") or []):
        txt = str(r.get("text") or "")
        sig = txt[:60].lower().strip()
        if sig:
            seen_snippets.add(sig)
        combined.append(r)

    if isinstance(rev_entry, dict):
        for r in (rev_entry.get("reviews") or []):
            txt = str(r.get("text") or "")
            sig = txt[:60].lower().strip()
            if sig and sig in seen_snippets:
                continue
            if sig:
                seen_snippets.add(sig)
            combined.append(r)

    if isinstance(hist_entry, dict):
        for r in (hist_entry.get("reviews") or []):
            txt = str(r.get("text") or "")
            sig = txt[:60].lower().strip()
            if sig and sig in seen_snippets:
                continue
            if sig:
                seen_snippets.add(sig)
            combined.append(r)

    all_scores: List[float] = []
    if isinstance(hist_entry, dict) and hist_entry.get("all_ratings"):
        all_scores.extend(float(x) for x in hist_entry["all_ratings"])
        # Also append non-overlapping agg scores
        if isinstance(rev_entry, dict):
            for r in (rev_entry.get("reviews") or []):
                sc = r.get("score") if r.get("score") is not None else r.get("rating")
                if sc is not None and str(r.get("date", ""))[:4] >= "2020":
                    all_scores.append(float(sc))
    else:
        for r in combined:
            sc = r.get("score") if r.get("score") is not None else r.get("rating")
            if sc is not None:
                all_scores.append(float(sc))

    total_count = max(
        len(combined),
        int((rev_entry or {}).get("review_count") or 0),
        int((hist_entry or {}).get("total_parquet_reviews") or 0),
    )
    new_it["reviews"] = combined
    new_it["n_revs"] = total_count
    return combined, all_scores, total_count


def resolve_local_poster(new_it: Dict[str, Any]) -> None:
    item_id = new_it.get("id")
    existing_poster = new_it.get("poster") or ""
    if item_id and (not existing_poster or existing_poster.startswith("/posters/")):
        poster_path = os.path.join(_BASE_DIR, "public", "posters", f"{item_id}.jpg")
        if os.path.exists(poster_path) and os.path.getsize(poster_path) > 1000:
            new_it["poster"] = f"/posters/{item_id}.jpg"
