"""Unit tests for v1.13 shared MV/promo classifier, confidence tiers, and shelf purity."""

from __future__ import annotations

from animetop.core.classification import compute_confidence_tier, is_mv_or_promo_short


def test_mv_classifier_protects_mushoku_s3_and_movies():
    assert is_mv_or_promo_short({"mal_id": 59193, "en": "Mushoku Tensei: Jobless Reincarnation Season 3", "format_type": "tv_series", "episodes": 14}) is False
    assert is_mv_or_promo_short({"mal_id": 199, "en": "Spirited Away", "format_type": "movie", "episodes": 1}) is False
    assert is_mv_or_promo_short({"mal_id": 53499, "en": "Aikatsu! 10th STORY: Mirai e no STARWAY", "format_type": "movie_special", "episodes": 1, "genres": ["Music"]}) is False
    assert is_mv_or_promo_short({"mal_id": 41782, "en": "BanG Dream! Poppin'Dream!", "format_type": "movie_special", "episodes": 1, "genres": ["Music"]}) is False

    # Genuine MVs, trailers, PVs, and 1-ep game promo shorts MUST be flagged
    assert is_mv_or_promo_short({"mal_id": 60988, "en": "Heaven Official's Blessing Short Film", "format_type": "long_running", "episodes": 0}) is True
    assert is_mv_or_promo_short({"mal_id": 10204080, "en": "IRIS OUT", "format_type": "ona_series", "episodes": 1}) is True
    assert is_mv_or_promo_short({"mal_id": 58477, "en": "Honkai: Star Rail - Rondo Across Countless Kalpas", "format_type": "ona_series", "episodes": 1}) is True
    assert is_mv_or_promo_short({"mal_id": 55016, "en": "Idol", "format_type": "tv_series", "episodes": 1}) is True
    assert is_mv_or_promo_short({"mal_id": 42984, "en": "GOTCHA!", "format_type": "tv_series", "episodes": 1}) is True
    assert is_mv_or_promo_short({"mal_id": 60048, "en": "BLEACH 20th Anime Anniversary Official Trailer", "format_type": "movie_special", "episodes": 1}) is True
    assert is_mv_or_promo_short({"mal_id": 999999, "en": "Genshin Impact: New Special", "format_type": "ona_series", "episodes": 1}) is True


def test_confidence_tier_scoring():
    hi_sc, hi_t = compute_confidence_tier({
        "cultural": {"observed_platforms": ["mal", "anilist", "bangumi", "anidb", "filmarks"]},
        "n_revs": 25,
        "absa_models": ["qwen", "gemini"],
        "age_months": 60,
    })
    assert hi_sc == 100 and hi_t == "high"

    med_sc, med_t = compute_confidence_tier({
        "cultural": {"observed_platforms": ["mal", "anilist", "bangumi"]},
        "n_revs": 10,
        "absa_is_llm": True,
        "age_months": 12,
    })
    assert 48 <= med_sc < 75 and med_t == "medium"

    low_sc, low_t = compute_confidence_tier({
        "cultural": {"observed_platforms": ["mal", "anilist"]},
        "n_revs": 0,
        "age_months": 2,
    })
    assert low_sc < 48 and low_t == "low"
