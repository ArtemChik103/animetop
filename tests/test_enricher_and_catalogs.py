"""Unit tests for JSON catalog loaders, modular enricher helpers, and payload deduplication."""

from animetop.core.enricher import strip_heavy_frontend_fields
from animetop.core.enricher_helpers import (
    classify_origin,
    parse_members,
    resolve_anime_episodes,
    resolve_observed_cross_platform_scores,
)
from animetop.data_catalog.all_time_catalog import get_all_time_top100_raw, get_all_time_top300_raw
from animetop.data_catalog.raw_historical_catalog import (
    _build_items_from_tuples,
    get_fall_2026_ongoing_raw,
    get_spring_2026_raw,
    get_summer_2026_canonical,
    get_winter_2026_raw,
    get_year_top_raw,
)


def test_pristine_json_catalog_loaders():
    pristine_all_time = get_all_time_top100_raw(force_pristine=True)
    assert len(pristine_all_time) == 137
    assert pristine_all_time == get_all_time_top300_raw(force_pristine=True)

    assert len(get_summer_2026_canonical()) == 50
    assert len(get_winter_2026_raw(force_pristine=True)) == 50
    assert len(get_spring_2026_raw(force_pristine=True)) == 50
    assert len(get_fall_2026_ongoing_raw(force_pristine=True)) == 50

    for year in range(2020, 2027):
        cohort = get_year_top_raw(year, force_pristine=True)
        assert len(cohort) == 50, f"Unexpected pristine count for year {year}"


def test_build_items_from_tuples_detects_donghua():
    sample = [
        ("Link Click: Bridon Arc", "Агент времени", "時光代理人", "Studio LAN", ["Mystery", "Drama"], 8.75, 180000, 6, 6, "Finished Airing", "/posters/1.jpg"),
        ("Original JP Show", "Японский тайтл", "日本語", "Madhouse", ["Action"], 8.40, 250000, 12, 12, "Finished Airing", "/posters/2.jpg"),
    ]
    built = _build_items_from_tuples(sample, base_id=900000)
    assert built[0]["id"] == 900001
    assert built[0]["country"] == "CN"
    assert built[0]["is_donghua"] is True
    assert built[1]["country"] == "JP"
    assert built[1]["is_donghua"] is False


def test_enricher_helpers_parsing_and_imputation_flags():
    assert parse_members("125.5K") == 125500
    assert parse_members("1.2M") == 1200000
    assert parse_members("bad-input") == 50000

    assert classify_origin({}, "Tencent Penguin Pictures", "Some Show") == ("CN", True)
    assert classify_origin({}, "Bones", "Some Show") == ("JP", False)

    observed_item = {
        "cross_platform_scores": {"mal": 8.9, "anilist": 8.8, "bangumi": 8.6, "anidb": 8.7, "filmarks": 4.4},
    }
    scores_obs, obs_plats, miss_plats = resolve_observed_cross_platform_scores(observed_item, 8.9)
    assert scores_obs["bangumi"] == 8.6
    assert scores_obs["anidb"] == 8.7
    assert set(obs_plats) == {"mal", "anilist", "bangumi", "anidb", "filmarks"}
    assert miss_plats == []

    partial_item = {"cross_platform_scores": {"mal": 8.5, "anilist": 8.4}}
    scores_part, obs_part, miss_part = resolve_observed_cross_platform_scores(partial_item, 8.5)
    assert scores_part["mal"] == 8.5
    assert scores_part["bangumi"] is None
    assert scores_part["filmarks"] is None
    assert obs_part == ["mal", "anilist"]
    assert miss_part == ["bangumi", "anidb", "filmarks"]


def test_enricher_helpers_episodes():
    ep_cfg = resolve_anime_episodes({"category": "Movie", "episodes_aired": 1, "episodes_total": 1}, {})
    assert ep_cfg["format_type"] == "movie_special"
    assert ep_cfg["episodes_aired"] == 1


def test_strip_heavy_frontend_fields_removes_raw_reviews_and_core():
    raw_items = [
        {
            "id": 1,
            "reviews": [{"text": "r1"}],
            "bayesian_core": {"mu": 8.5},
            "cqi": 8.9,
        },
        {
            "id": 2,
            "reviews": [{"text": "r2"}],
            "cqi": 8.4,
        },
    ]
    lean = strip_heavy_frontend_fields(raw_items)
    assert "reviews" not in lean[0] and "reviews" not in lean[1]
    assert "bayesian_core" not in lean[0]
    assert lean[0]["cqi"] == 8.9
