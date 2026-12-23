"""Unit tests for Reading Edition Honest CQI (manga, light novels, manhwa, manhua, web novels)."""

from __future__ import annotations

from animetop.core.reading_cqi import classify_reading_category, score_reading_catalog


def test_classify_reading_category_handles_all_five_formats():
    assert classify_reading_category({"country": "JP", "format": "MANGA"}) == "manga"
    assert classify_reading_category({"country": "JP", "format": "NOVEL", "source": "ORIGINAL"}) == "light_novel"
    assert classify_reading_category({"country": "KR", "format": "MANGA"}) == "manhwa"
    assert classify_reading_category({"country": "CN", "format": "MANGA"}) == "manhua"
    assert classify_reading_category({"country": "JP", "format": "NOVEL", "source": "WEB_NOVEL"}) == "web_novel"
    assert classify_reading_category({"country": "KR", "format": "NOVEL", "tags_top": ["Web Novel"]}) == "web_novel"


def test_score_reading_catalog_calibrates_and_ranks_without_synthetic_platforms():
    items = [
        {
            "id": 1,
            "en": "Classic Finished Manga",
            "country": "JP",
            "format": "MANGA",
            "status": "FINISHED",
            "chapters": 120,
            "volumes": 14,
            "popularity": 200_000,
            "status_dist": {"COMPLETED": 60_000, "CURRENT": 20_000, "DROPPED": 2_000},
            "platforms": {
                "anilist": {"score": 9.1, "votes": 100_000},
                "shikimori": {"score": 9.2, "votes": 50_000},
                "bangumi": {"score": 9.0, "votes": 12_000},
            },
            "anime_adaptation": {"mal_id": "100", "en": "Classic Anime", "cqi_rank": 8.65},
        },
        {
            "id": 2,
            "en": "Axed Low-Retention Manga",
            "country": "JP",
            "format": "MANGA",
            "status": "CANCELLED",
            "chapters": 18,
            "popularity": 30_000,
            "status_dist": {"COMPLETED": 2_000, "CURRENT": 1_000, "DROPPED": 1_500},
            "platforms": {"anilist": {"score": 7.4, "votes": 10_000}},
        },
        {
            "id": 3,
            "en": "Top Korean Manhwa",
            "country": "KR",
            "format": "MANGA",
            "status": "RELEASING",
            "chapters": 95,
            "popularity": 150_000,
            "status_dist": {"COMPLETED": 10_000, "CURRENT": 90_000, "DROPPED": 4_000},
            "platforms": {
                "anilist": {"score": 8.6, "votes": 60_000},
                "mangadex": {"score": 8.8, "votes": 15_000},
            },
        },
    ]
    out = score_reading_catalog(items)
    assert len(out) == 3
    assert out[0]["en"] == "Classic Finished Manga"
    assert out[0]["global_rank"] == 1
    assert out[0]["observed_platforms"] == ["anilist", "shikimori", "bangumi"]
    assert out[0]["confidence_tier"] == "high"
    assert out[0]["adaptation_delta"] is not None
    assert out[0]["status_adj"] > 0
    assert out[1]["en"] == "Top Korean Manhwa"
    assert out[1]["reading_category"] == "manhwa"
    assert out[2]["en"] == "Axed Low-Retention Manga"
    assert out[2]["status_adj"] < 0
    assert out[2]["ret_adj"] < 0
    assert out[2]["east_z"] is None  # zero fabricated eastern ratings
