"""
Media, origin, episode, age, and local poster resolution helpers
extracted from `enricher_helpers.py` (v1.50.0).
"""

import os
import re
import shutil
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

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


def classify_origin(
    item: Dict[str, Any],
    studio: str,
    en_title: str,
    al_entry: Optional[Dict[str, Any]] = None,
) -> Tuple[str, bool]:
    al_country = str((al_entry or {}).get("countryOfOrigin") or "").upper().strip()
    if al_country == "CN":
        return "CN", True
    if al_country == "JP" and not item.get("is_donghua") and item.get("country") != "CN":
        return "JP", False
    studio_lower = (studio or "").lower()
    en_lower = (en_title or "").lower()
    is_cn = bool(
        item.get("is_donghua")
        or item.get("country") == "CN"
        or any(x in studio_lower for x in _CN_STUDIOS)
        or any(x in en_lower for x in _CN_TITLES)
    )
    return ("CN" if is_cn else "JP"), is_cn


def resolve_anime_episodes(
    item: Dict[str, Any],
    raw_map: Dict[Any, Any],
    al_entry: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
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
    ref_year: Optional[int] = None,
    ref_month: Optional[int] = None,
) -> Tuple[float, bool]:
    """
    Computes months elapsed since finale (or since startDate when ongoing) relative to reference date.
    Long-running RELEASING series (e.g. One Piece 1999, Detective Conan 1996) accurately report their
    true age in months instead of being misclassified as 0.5-month fresh releases.
    Returns (age_months, is_ongoing).
    """
    if ref_year is None or ref_month is None:
        now = datetime.now()
        ref_year = now.year if ref_year is None else ref_year
        ref_month = now.month if ref_month is None else ref_month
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


def resolve_local_poster(
    new_it: Dict[str, Any],
    *,
    copy_from_archive: bool = False,
    base_dir: Optional[str] = None,
) -> None:
    root = base_dir if base_dir is not None else _BASE_DIR
    item_id = new_it.get("id")
    existing_poster = new_it.get("poster") or ""
    if item_id and (not existing_poster or existing_poster.startswith("/posters/")):
        for ext in ("webp", "jpg"):
            poster_path = os.path.join(root, "public", "posters", f"{item_id}.{ext}")
            if os.path.exists(poster_path) and os.path.getsize(poster_path) > 500:
                new_it["poster"] = f"/posters/{item_id}.{ext}"
                return
        # Prefer archived poster extension without polluting public/posters/ for unselected candidates
        for ext in ("webp", "jpg"):
            arch_path = os.path.join(root, "data", "posters_archive", f"{item_id}.{ext}")
            if os.path.exists(arch_path) and os.path.getsize(arch_path) > 500:
                if copy_from_archive:
                    dst_path = os.path.join(root, "public", "posters", f"{item_id}.{ext}")
                    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                    shutil.copy2(arch_path, dst_path)
                new_it["poster"] = f"/posters/{item_id}.{ext}"
                return
