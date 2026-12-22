"""Unit tests for the franchise DAG ALTERNATIVE relation fallback rule."""

from __future__ import annotations

from animetop.core.franchise_dag import resolve_franchise_dag_discount


def test_alternative_movie_links_to_more_popular_tv_series():
    cache = {
        "7472": {
            "id": 7472,
            "title": "Gintama: The Movie",
            "format": "MOVIE",
            "popularity": 120_000,
            "relations": [
                {
                    "relationType": "ALTERNATIVE",
                    "id": 918,
                    "title": "Gintama",
                    "popularity": 500_000,
                }
            ],
        },
        "918": {
            "id": 918,
            "title": "Gintama",
            "format": "TV",
            "popularity": 500_000,
            "relations": [],
        },
    }
    res = resolve_franchise_dag_discount("Gintama: The Movie", members=120_000, anilist_id=7472, al_cache=cache)
    assert res["is_sequel"] is True
    assert res["node_type"] == "side_story"
    assert str(res["franchise_id"]) == "918"
    assert res["root_members"] == 500_000
    assert res["discount"] > 0.0


def test_alternative_does_not_link_tv_to_tv_or_lower_pop():
    cache = {
        "100": {
            "id": 100,
            "title": "Series A Remake",
            "format": "TV",
            "popularity": 90_000,
            "relations": [
                {"relationType": "ALTERNATIVE", "id": 101, "title": "Series A", "popularity": 400_000}
            ],
        },
        "101": {"id": 101, "title": "Series A", "format": "TV", "popularity": 400_000, "relations": []},
        "200": {
            "id": 200,
            "title": "Popular Movie",
            "format": "MOVIE",
            "popularity": 600_000,
            "relations": [
                {"relationType": "ALTERNATIVE", "id": 201, "title": "Smaller TV", "popularity": 150_000}
            ],
        },
        "201": {"id": 201, "title": "Smaller TV", "format": "TV", "popularity": 150_000, "relations": []},
    }
    r_tv = resolve_franchise_dag_discount("Series A Remake", members=90_000, anilist_id=100, al_cache=cache)
    assert r_tv["is_sequel"] is False
    assert r_tv["node_type"] == "standalone"
    assert r_tv["discount"] == 0.0

    r_pop = resolve_franchise_dag_discount("Popular Movie", members=600_000, anilist_id=200, al_cache=cache)
    assert r_pop["is_sequel"] is False
    assert r_pop["node_type"] == "standalone"
    assert r_pop["discount"] == 0.0


def test_prequel_takes_precedence_over_alternative():
    cache = {
        "300": {
            "id": 300,
            "title": "Movie Part 2",
            "format": "MOVIE",
            "popularity": 100_000,
            "relations": [
                {"relationType": "PREQUEL", "id": 301, "title": "Movie Part 1", "popularity": 200_000},
                {"relationType": "ALTERNATIVE", "id": 302, "title": "TV Mega", "popularity": 800_000},
            ],
        },
        "301": {"id": 301, "title": "Movie Part 1", "format": "MOVIE", "popularity": 200_000, "relations": []},
        "302": {"id": 302, "title": "TV Mega", "format": "TV", "popularity": 800_000, "relations": []},
    }
    res = resolve_franchise_dag_discount("Movie Part 2", members=100_000, anilist_id=300, al_cache=cache)
    assert res["is_sequel"] is True
    assert res["node_type"] == "sequel"
    assert str(res["franchise_id"]) == "301"
    assert res["root_members"] == 200_000
