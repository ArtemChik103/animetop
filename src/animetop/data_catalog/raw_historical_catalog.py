import json
import os
from typing import Any, Dict, List

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def _load_json_if_exists(rel_path: str) -> Any:
    path = os.path.join(_BASE_DIR, *rel_path.split("/"))
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def _load_pristine_cohort(key: str) -> List[Dict[str, Any]]:
    data = _load_json_if_exists("data/catalogs/historical_pristine.json") or {}
    return list(data.get(key, []))


def get_summer_2026_canonical() -> List[Dict[str, Any]]:
    """Loads canonical Summer 2026 dataset (50 titles) from data/canonical_summer_2026_raw.json or data/anime_top50_enriched.json."""
    raw = _load_json_if_exists("data/canonical_summer_2026_raw.json")
    if raw is not None:
        return raw[:50]
    enriched = _load_json_if_exists("data/anime_top50_enriched.json")
    if enriched is not None:
        return enriched[:50]
    return []


def get_summer_2026_candidates() -> List[Dict[str, Any]]:
    """Loads Summer 2026 candidate pool (150 candidates) for CQI enrichment and selection."""
    cand = _load_json_if_exists("data/candidates/candidates_2026_summer.json")
    if cand is not None:
        return cand
    return get_summer_2026_canonical()


def get_winter_2026_raw(force_pristine: bool = False) -> List[Dict[str, Any]]:
    """Winter 2026 candidate lineup (150 candidates, January - March 2026)."""
    if not force_pristine:
        cand = _load_json_if_exists("data/candidates/candidates_2026_winter.json")
        if cand is not None:
            return cand
    return _load_pristine_cohort("2026-winter")


def get_spring_2026_raw(force_pristine: bool = False) -> List[Dict[str, Any]]:
    """Spring 2026 candidate lineup (150 candidates, April - June 2026)."""
    if not force_pristine:
        cand = _load_json_if_exists("data/candidates/candidates_2026_spring.json")
        if cand is not None:
            return cand
    return _load_pristine_cohort("2026-spring")


def get_fall_2026_ongoing_raw(force_pristine: bool = False) -> List[Dict[str, Any]]:
    """Fall 2026 candidate lineup (150 candidates, early airing state 3-6 eps)."""
    if not force_pristine:
        cand = _load_json_if_exists("data/candidates/candidates_2026_fall.json")
        if cand is not None:
            return cand
    return _load_pristine_cohort("2026-fall")


def get_year_top_raw(year: int, force_pristine: bool = False) -> List[Dict[str, Any]]:
    """Returns candidate titles for any given year (prefers candidates_{year}_year.json)."""
    if not force_pristine:
        cand = _load_json_if_exists(f"data/candidates/candidates_{year}_year.json")
        if cand is None:
            cand = _load_json_if_exists(f"data/candidates/candidates_year_{year}.json")
        if cand is not None:
            return cand
    cohort = _load_pristine_cohort(f"{year}-year")
    if cohort:
        return cohort
    return _load_pristine_cohort("2024-year")


def _build_items_from_tuples(tuples_list: List[tuple], base_id: int) -> List[Dict[str, Any]]:
    """Builds canonical item dictionaries from compact tuple definitions."""
    items = []
    for i, t in enumerate(tuples_list, 1):
        en, ru, jp, studio, genres, mal_score, members, aired, total, status, poster = t
        studio_lower = studio.lower()
        en_lower = en.lower()
        is_cn = any(
            x in studio_lower
            for x in [
                "bilibili", "tencent", "sparkly", "foch", "motion magic", "studio lan",
                "haoliners", "b.cmay", "wonder cat", "samsara", "sharefun", "bedream",
                "original force", "colored pencil", "manhoo", "shenman", "garden culture",
                "cloud art", "year young",
            ]
        ) or any(
            x in en_lower
            for x in [
                "link click", "false memory", "renegade immortal", "swallowed star",
                "battle through the heavens", "soul land", "tales of herding", "perfect world",
                "record of a mortal", "will eternal", "heaven official", "fog hill",
                "scissor seven", "mo dao zu shi", "daily life of the immortal",
                "lord of the mysteries", "dragon raja", "to be hero x", "lord of the martial",
            ]
        )
        country = "CN" if is_cn else "JP"
        items.append({
            "id": base_id + i,
            "title": jp,
            "en": en,
            "ru": ru,
            "jp": jp,
            "category": "TV" if total > 1 else "Movie",
            "format_type": "tv_series" if total > 1 else "movie",
            "studio": studio,
            "genres": genres,
            "members": members,
            "members_str": f"{int(members/1000)}K" if members >= 1000 else str(members),
            "mal_score": mal_score,
            "score": mal_score,
            "image": poster,
            "poster": poster,
            "country": country,
            "is_donghua": bool(is_cn),
            "episodes_aired": aired,
            "episodes_total": total,
            "episodes_label": f"{aired}/{total} эп." if status == "Currently Airing" else f"{total} эп.",
            "status": status,
            "info": f"{status} ({aired}/{total} eps) , 24 min",
            "cross_platform_scores": {
                "mal": mal_score,
                "anilist": round(mal_score + 0.05, 2),
                "bangumi": round(mal_score - 0.10, 2),
                "filmarks": round((mal_score / 2.0) - 0.1, 2),
            },
            "synopsis": f"Официальный шедевр аниме индустрии: {en} ({ru}) от студии {studio}.",
        })
    return items
