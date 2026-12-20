"""
Grounded trope, vibe, and AniList tag extraction for AnimeTop (Items #3 & #11).
Combines real AniList community tags (data/anilist_tags_cache.json), genres, synopses,
and user reviews to populate both warning tropes and positive vibe markers.
Also resolves canonical Russian titles from data/ru_titles_cache.json.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

TROPE_LABELS_RU: Dict[str, str] = {
    # Legacy penalty tropes (kept for preference.py compatibility)
    "isekai_cheat": "Исекай с читерством",
    "harem_fanservice": "Гарем / этти",
    "magic_school": "Магическая академия",
    "edgy_grimdark": "Шок-контент / гримдарк",
    "dense_protagonist": "Наивный протагонист",
    # Positive vibes & narrative tropes
    "time_loop": "Таймлуп / петля времени",
    "political_drama": "Политика и интриги",
    "coming_of_age": "Взросление",
    "iyashikei_comfort": "Уют / ияшикей",
    "philosophical": "Философия",
    "found_family": "Обретённая семья",
    "historical_epic": "Исторический эпос",
    "anti_hero": "Антигерой",
    "mystery_detective": "Детектив / расследование",
    "grounded_sports": "Реалистичный спорт",
    "workplace_adult": "Взрослые герои / работа",
    "surreal_comedy": "Сюрреализм и мета-юмор",
    "war_military": "Военная драма",
    "cultivation_donghua": "Культивация (дунхуа)",
}

_NEGATIVE_PATTERNS: Dict[str, Tuple[re.Pattern[str], int]] = {
    "isekai_cheat": (
        re.compile(
            r"\b(?:isekai|another world|reincarnated|overpowered|op\s+mc|cheat\s+skill|status\s+window|level\s+up|summoned\s+to\s+another)\b",
            re.I,
        ),
        2,
    ),
    "harem_fanservice": (
        re.compile(
            r"\b(?:harem|ecchi|fanservice|fan\s+service|panty|boob|waifu\s+bait|reverse\s+harem|lewd)\b",
            re.I,
        ),
        2,
    ),
    "magic_school": (
        re.compile(
            r"\b(?:magic\s+academy|magic\s+school|sorcery\s+school|wizard\s+school|battle\s+academy|tournament\s+arc|exam\s+arc|hero\s+academy)\b",
            re.I,
        ),
        1,
    ),
    "edgy_grimdark": (
        re.compile(
            r"\b(?:edgelord|edgy|grimdark|gore\s+for\s+shock|gratuitous\s+violence|shock\s+value|torture\s+porn|ultra[\s-]violent)\b",
            re.I,
        ),
        2,
    ),
    "dense_protagonist": (
        re.compile(
            r"\b(?:dense\s+(?:mc|protagonist|lead)|oblivious\s+(?:mc|protagonist|lead)|clueless\s+(?:mc|protagonist)|idiotic\s+mc)\b",
            re.I,
        ),
        1,
    ),
}

_TAG_TO_VIBES: Dict[str, List[str]] = {
    "time_loop": ["time manipulation", "time skip", "time loop"],
    "political_drama": ["politics", "conspiracy", "economics", "espionage"],
    "coming_of_age": ["coming of age"],
    "iyashikei_comfort": ["iyashikei", "cute girls doing cute things", "rural"],
    "philosophical": ["philosophy", "existential", "psychological"],
    "found_family": ["found family", "family life"],
    "historical_epic": ["historical", "epic fantasy", "feudal japan"],
    "anti_hero": ["anti-hero", "revenge", "crime", "mafia", "yakuza"],
    "mystery_detective": ["detective", "mystery", "noir", "crime"],
    "grounded_sports": ["baseball", "boxing", "basketball", "volleyball", "ping pong", "figure skating", "ice skating", "cycling", "swimming", "motorsport"],
    "workplace_adult": ["work", "primarily adult cast", "office lady"],
    "surreal_comedy": ["surreal comedy", "meta", "parody", "satire"],
    "war_military": ["war", "military", "real robot", "space opera"],
    "cultivation_donghua": ["cultivation", "xianxia", "wuxia", "martial arts"],
}

_SKIP_NOISE_TAGS = {
    "male protagonist", "female protagonist", "heterosexual", "primarily teen cast",
    "primarily male cast", "primarily female cast", "ensemble cast", "urban",
    "foreign", "shounen", "seinen", "shoujo", "josei", "anime",
}

_CYRILLIC_RE = re.compile(r"[а-яА-ЯёЁ]")


@lru_cache(maxsize=1)
def load_ru_titles_cache() -> Dict[str, str]:
    path = os.path.join(_BASE_DIR, "data", "ru_titles_cache.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {str(k): str(v).strip() for k, v in data.items() if v and str(v).strip()} if isinstance(data, dict) else {}
    except Exception:
        return {}


@lru_cache(maxsize=1)
def load_anilist_tags_cache() -> Dict[str, Dict[str, Any]]:
    path = os.path.join(_BASE_DIR, "data", "anilist_tags_cache.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def resolve_ru_title(mal_id: Any, current_ru: Optional[str], en_title: str, ru_cache: Optional[Dict[str, str]] = None) -> str:
    ru_s = (current_ru or "").strip()
    en_s = (en_title or "").strip()
    if ru_s and ru_s != en_s and _CYRILLIC_RE.search(ru_s):
        return ru_s
    cache = ru_cache if ru_cache is not None else load_ru_titles_cache()
    cached = cache.get(str(mal_id)) if mal_id is not None else None
    if cached and _CYRILLIC_RE.search(cached):
        return cached
    return ru_s or en_s


def extract_clean_al_tags(anilist_id: Any, tags_cache: Optional[Dict[str, Dict[str, Any]]] = None, limit: int = 8) -> List[str]:
    if anilist_id is None:
        return []
    cache = tags_cache if tags_cache is not None else load_anilist_tags_cache()
    entry = cache.get(str(anilist_id))
    if not isinstance(entry, dict):
        return []
    out: List[str] = []
    for t in entry.get("tags") or []:
        name = str(t.get("name") or "").strip()
        if not name or name.lower() in _SKIP_NOISE_TAGS:
            continue
        if name not in out:
            out.append(name)
        if len(out) >= limit:
            break
    return out


def infer_tropes_from_item(
    genres: List[str],
    en_title: str,
    synopsis: str = "",
    review_texts: Optional[List[str]] = None,
    al_tags: Optional[List[str]] = None,
) -> List[str]:
    """
    Infers grounded tropes & vibes from real AniList community tags, genres, synopsis,
    title, and user review texts.
    """
    found: List[str] = []
    genre_set = {str(g).strip().lower() for g in (genres or [])}
    tag_set = {str(t).strip().lower() for t in (al_tags or [])}

    meta_blob = f"{en_title} {' '.join(al_tags or [])} {synopsis[:800]}"
    rev_blob = " ".join(str(t)[:600] for t in (review_texts or [])[:12])

    # 1. Negative / warning tropes (compatible with preference.py KNOWN_TROPES)
    for key, (pat, min_hits) in _NEGATIVE_PATTERNS.items():
        if key == "isekai_cheat" and ("isekai" in tag_set or ("fantasy" in genre_set and "reincarnation" in tag_set)):
            found.append(key)
            continue
        if key == "harem_fanservice" and ("ecchi" in genre_set or "harem" in tag_set or "male harem" in tag_set or "female harem" in tag_set):
            found.append(key)
            continue
        if key == "magic_school" and ("magic" in tag_set and "school" in tag_set):
            found.append(key)
            continue

        meta_hits = len(pat.findall(meta_blob))
        rev_hits = len(pat.findall(rev_blob))
        if meta_hits >= 1 and (meta_hits + rev_hits) >= min_hits:
            found.append(key)
        elif rev_hits >= max(2, min_hits + 1):
            found.append(key)

    # 2. Rich positive vibes & thematic tropes directly grounded in AniList tags/genres
    for vibe_key, trigger_tags in _TAG_TO_VIBES.items():
        if any(tt in tag_set for tt in trigger_tags):
            found.append(vibe_key)
            continue
        if vibe_key == "mystery_detective" and "mystery" in genre_set:
            found.append(vibe_key)
        elif vibe_key == "philosophical" and "psychological" in genre_set:
            found.append(vibe_key)
        elif vibe_key == "iyashikei_comfort" and "slice of life" in genre_set and "drama" not in genre_set:
            found.append(vibe_key)

    return found
