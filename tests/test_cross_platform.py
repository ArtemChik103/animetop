"""
Unit tests for Native Cross-Platform Integration:
- AniList GraphQL Client & Review Parser
- Bangumi API Client & Chinese Review Localizer
- Filmarks Japanese Review Parser & Tag Extractor
- CrossPlatformAggregator Multi-Cultural Consensus
- Top 50 Dataset Cross-Platform Data Integrity
"""

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from animetop.scraper import AniListClient, BangumiClient, CrossPlatformAggregator, FilmarksParser


def test_anilist_client_parser():
    """Verify AniList GraphQL Media payload is parsed accurately."""
    mock_payload = {
        "id": 160000,
        "averageScore": 88,
        "popularity": 75000,
        "favourites": 4500,
        "reviews": {
            "pageInfo": {"total": 12},
            "nodes": [
                {
                    "id": 101,
                    "summary": "Masterclass in cinematography and sound",
                    "body": "From the first sequence to the finale, direction and pacing are immaculate.",
                    "rating": 95,
                    "score": 90,
                    "user": {"name": "AeroCritic"}
                }
            ]
        }
    }

    res = AniListClient.parse_media_reviews(mock_payload)
    assert res["platform"] == "AniList"
    assert res["score"] == 8.8
    assert res["reviews_count"] == 12
    assert len(res["reviews"]) == 1

    rev = res["reviews"][0]
    assert rev["user"] == "AeroCritic"
    assert rev["score"] == 9.0
    assert "Masterclass" in rev["summary"]
    assert rev["helpfulness"] == 95


def test_bangumi_client_parser():
    """Verify Bangumi comments parsing and bilingual Chinese-to-Russian localization."""
    mock_comments = {
        "total": 45,
        "data": [
            {
                "user": {"nickname": "科幻迷", "username": "sf_fan"},
                "rate": 9,
                "comment": "制作精良，剧本紧凑，伏笔回收非常巧妙，绝对是年度神作！"
            },
            {
                "user": {"nickname": "路过网友", "username": "passerby"},
                "rate": 7,
                "comment": "前半段节奏起飞，后半段打斗精彩但略有仓促。"
            }
        ]
    }

    res = BangumiClient.parse_comments(mock_comments, subject_id=12345)
    assert res["platform"] == "Bangumi"
    assert len(res["reviews"]) == 2

    rev1 = res["reviews"][0]
    assert rev1["user"] == "科幻迷"
    assert rev1["score"] == 9.0
    assert "Шедевр" in rev1["tags"] or "Первоклассный продакшн" in rev1["tags"]
    assert "Критика сообщества" in rev1["text_ru"]


def test_filmarks_parser():
    """Verify Filmarks HTML parsing and Japanese sentiment tag extraction."""
    mock_html = """
    <div class="c-rating-card">
      <a class="c-user-name">アニメオタク</a>
      <span class="c-rating__score">4.5</span>
      <p class="p-mark__review">作画神回でした！演出も最高でエモい。泣ける名作です。</p>
    </div>
    <div class="c-rating-card">
      <a class="c-user-name">映画ファン</a>
      <span class="c-rating__score">4.0</span>
      <p class="p-mark__review">テンポが良いし声優が豪華。原作超えのクオリティ。</p>
    </div>
    """

    reviews = FilmarksParser.parse_reviews_html(mock_html)
    assert len(reviews) == 2

    rev1 = reviews[0]
    assert rev1["user"] == "アニメオタク"
    assert rev1["score_5"] == 4.5
    assert rev1["score"] == 9.0
    assert "Божественная сакуга" in rev1["tags"] or "Трогательно до слез" in rev1["tags"]
    assert "Мнение японских зрителей" in rev1["text_ru"]


def test_cross_platform_aggregator():
    """Verify cross-platform aggregator merges MAL, AniList, Bangumi, and Filmarks."""
    profile = CrossPlatformAggregator.build_cross_platform_profile(
        mal_id=61280,
        title_en="Draw This, Then Die!",
        title_jp="Kore Kaite Shine",
        mal_score=7.99,
        mal_reviews=[
            {"user": "MangaLover", "score": 9.5, "text": "Brilliant depiction of creating manga.", "helpful_count": 80}
        ],
        cultural_meta={"anilist": 8.10, "bangumi": 8.30, "filmarks": 4.60}
    )

    platforms = profile["platforms"]
    assert "mal" in platforms
    assert "anilist" in platforms
    assert "bangumi" in platforms
    assert "filmarks" in platforms

    quotes = profile["quotes"]
    assert "mal" in quotes
    assert "western" in quotes
    assert quotes["anilist_score"] == 8.1
    assert quotes["chinese_score"] == 8.3
    assert quotes["japanese_score_5"] == 4.6
    assert len(quotes["mal"]) > 0

    consensus = CrossPlatformAggregator.calculate_cross_platform_consensus(platforms)
    assert "composite_rev_score" in consensus
    assert consensus["composite_rev_score"] > 8.0
    assert consensus["total_reviews"] == 1
    assert "calibrated_scores" in consensus
    assert "weights" in consensus
    assert consensus["weights"]["mal"] > 0


def test_top50_dataset_observed_cross_platform_integrity():
    """Verify all 50 titles in the enriched dataset carry honest observed-only cross-platform metadata."""
    data_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "anime_top50_enriched.json")
    )
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)

    assert len(data) == 50, f"Expected 50 items, found {len(data)}"

    for item in data:
        assert "cross_platform_scores" in item, f"Missing cross_platform_scores in {item['en']}"
        assert "cultural" in item, f"Missing cultural in {item['en']}"
        obs = item["cultural"].get("observed_platforms", [])
        assert "mal" in obs, f"MAL missing in observed_platforms for {item['en']}"
        assert item["cultural"].get("is_estimated") is False
        assert "multicultural_quotes" in item, f"Missing multicultural_quotes in {item['en']}"
        assert "mal" in item["multicultural_quotes"]
