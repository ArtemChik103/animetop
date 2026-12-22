"""Pure classification helpers shared by enricher and collection builder.

Provides:
- is_mv_or_promo_short(item): flags music videos, trailers, teaser PVs, and 1-ep gacha promo shorts
  while preserving real feature films, concert movies, and TV/ONA series (including Mushoku Tensei S3).
- compute_confidence_tier(item): transparent data-maturity score (0..100) and tier ('high'|'medium'|'low').
"""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple

KNOWN_MV_AND_PROMO_IDS = frozenset({
    "55016",     # Idol (YOASOBI MV)
    "42984",     # GOTCHA! (BUMP OF CHICKEN MV)
    "39112",     # Kawaki wo Ameku (MV)
    "47904",     # HOLOLIVE ALTERNATIVE Teaser PVs
    "60048",     # BLEACH 20th Anniversary Official Trailer
    "60988",     # Heaven Official's Blessing Short Film
    "58477",     # Honkai: Star Rail - Rondo Across Countless Kalpas
    "10204080",  # IRIS OUT (MV)
    "58689",     # Genshin Impact: The Song Burning in the Embers
    "10184750",  # Honkai: Star Rail - The Embers of Glamoth
    "10186618",  # Zenless Zone Zero: The Path to Becoming a Hero
    "58930",     # Genshin Impact: The Road Not Taken
    "56471",     # Honkai: Star Rail - Ichor of Two Dragons
    "55303",     # Honkai: Star Rail - A Flash
    "64403",     # Genshin Impact: "The Final Gift"
})

_MV_TITLE_RE = re.compile(
    r"\b(music video|mv|pv|teaser|trailer|official trailer|short film|commercial|anniversary.*trailer)\b",
    re.I,
)
_PROMO_GAME_RE = re.compile(
    r"^(honkai:\s*star\s*rail|genshin impact|zenless zone zero|arknights:\s*\d{4}.*tebie)",
    re.I,
)


def is_mv_or_promo_short(item: Dict[str, Any]) -> bool:
    """Returns True only for genuine MVs, PVs/trailers, and 1-ep game promo shorts."""
    if not item:
        return False
    mid = str(item.get("mal_id") or item.get("id") or "")
    if mid in KNOWN_MV_AND_PROMO_IDS:
        return True
    fmt = str(item.get("format_type") or item.get("format") or item.get("category") or "").lower()
    if fmt in ("music", "pv", "cm", "music_video"):
        return True
    title = str(item.get("en") or item.get("title") or "")
    eps = int(item.get("episodes_total") or item.get("episodes") or 0)
    if _PROMO_GAME_RE.search(title) and eps <= 1:
        return True
    # Protect real full-length movies (unless explicitly "short film" or trailer/PV)
    if re.search(r"\b(movie|film|live)\b", title, re.I) and not re.search(r"\b(short film|trailer|teaser|pv)\b", title, re.I):
        return False
    if _MV_TITLE_RE.search(title):
        return True
    genres = [str(g).lower() for g in (item.get("genres") or [])]
    if genres == ["music"] and eps == 1 and "movie" not in fmt and "special" not in fmt:
        return True
    return False


def compute_confidence_tier(item: Dict[str, Any]) -> Tuple[int, str]:
    """Computes an honest 0..100 data-maturity score and tier ('high'|'medium'|'low')."""
    cult = item.get("cultural") or {}
    obs = cult.get("observed_platforms") or []
    plat_pts = min(50.0, (len(obs) / 5.0) * 50.0)

    n_revs = int(item.get("n_revs") or 0)
    rev_pts = min(25.0, n_revs * 1.25)

    models = item.get("absa_models") or []
    if len(models) >= 2:
        absa_pts = 15.0
    elif item.get("absa_is_llm") or item.get("why_loved"):
        absa_pts = 8.0
    else:
        absa_pts = 0.0

    age_m = float(item.get("age_months") or 0.0)
    age_pts = 10.0 if age_m >= 24.0 else max(0.0, (age_m / 24.0) * 10.0)

    score = int(round(max(0.0, min(100.0, plat_pts + rev_pts + absa_pts + age_pts))))
    if score >= 75:
        tier = "high"
    elif score >= 48:
        tier = "medium"
    else:
        tier = "low"
    return score, tier
