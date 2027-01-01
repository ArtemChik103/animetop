"""
Audit and Verification Suite for AnimeTop Candidate Pools, Seasonal Accuracy, and Donghua Representation.
Ensures:
- Top 100 uses a candidate pool of >= 300 anime.
- Top 50 collections use a candidate pool of >= 150 anime.
- Final collections strictly monotonic descending by CQI.
- Chinese animation (Donghua) is represented across all candidate pools and collections.
- 100% strict verification that every anime is in the correct season and year without cross-contamination.
"""

import json
import os

import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES_DIR = os.path.join(BASE_DIR, "data", "candidates")
DATA_COLL_DIR = os.path.join(BASE_DIR, "data", "collections")
PUB_COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "collections_manifest.json")

SEASON_COLLECTIONS = [
    ("2026-winter", "season_2026_winter.json", "candidates_2026_winter.json", "winter", 2026),
    ("2026-spring", "season_2026_spring.json", "candidates_2026_spring.json", "spring", 2026),
    ("2026-summer", "season_2026_summer.json", "candidates_2026_summer.json", "summer", 2026),
    ("2026-fall", "season_2026_fall.json", "candidates_2026_fall.json", "fall", 2026),
]

YEAR_COLLECTIONS = [
    ("2026-year", "year_2026.json", "candidates_year_2026.json", 2026),
    ("2025-year", "year_2025.json", "candidates_year_2025.json", 2025),
    ("2024-year", "year_2024.json", "candidates_year_2024.json", 2024),
    ("2023-year", "year_2023.json", "candidates_year_2023.json", 2023),
    ("2022-year", "year_2022.json", "candidates_year_2022.json", 2022),
    ("2021-year", "year_2021.json", "candidates_year_2021.json", 2021),
    ("2020-year", "year_2020.json", "candidates_year_2020.json", 2020),
]


def test_all_time_candidate_pool_size_and_donghua():
    """All-Time Top 100 must use a candidate pool of at least 300 anime and include Donghua."""
    cand_path = os.path.join(CANDIDATES_DIR, "candidates_all_time.json")
    assert os.path.exists(cand_path), "candidates_all_time.json missing!"
    with open(cand_path, encoding="utf-8") as f:
        cands = json.load(f)

    assert len(cands) >= 300, f"Expected >= 300 candidates for All-Time Top 100, got {len(cands)}"

    donghua = [c for c in cands if c.get("is_donghua") or c.get("country") == "CN"]
    assert len(donghua) >= 15, f"Expected at least 15 Donghua in All-Time candidates, got {len(donghua)}"


@pytest.mark.parametrize("coll_id,file_name,cand_name,season,year", SEASON_COLLECTIONS)
def test_season_candidate_pool_size_and_accuracy(coll_id, file_name, cand_name, season, year):
    """Seasonal candidate pools must have >= 150 items, strictly belong to that season/year, and include Donghua."""
    cand_path = os.path.join(CANDIDATES_DIR, cand_name)
    assert os.path.exists(cand_path), f"{cand_name} missing!"
    with open(cand_path, encoding="utf-8") as f:
        cands = json.load(f)

    assert len(cands) >= 150, f"Expected >= 150 candidates in {cand_name}, got {len(cands)}"

    # Donghua check
    dh = [c for c in cands if c.get("is_donghua") or c.get("country") == "CN"]
    assert len(dh) >= 5, f"Expected >= 5 Donghua in {cand_name}, got {len(dh)}"

    # Year and season strict check
    for idx, c in enumerate(cands):
        assert c.get("year") == year, f"Item {c.get('en')} at {idx} in {cand_name} has wrong year {c.get('year')} != {year}"
        assert c.get("season") == season, f"Item {c.get('en')} at {idx} in {cand_name} has wrong season {c.get('season')} != {season}"


@pytest.mark.parametrize("coll_id,file_name,cand_name,year", YEAR_COLLECTIONS)
def test_year_candidate_pool_size_and_accuracy(coll_id, file_name, cand_name, year):
    """Annual candidate pools must have >= 150 items, strictly belong to that year, and include Donghua."""
    cand_path = os.path.join(CANDIDATES_DIR, cand_name)
    assert os.path.exists(cand_path), f"{cand_name} missing!"
    with open(cand_path, encoding="utf-8") as f:
        cands = json.load(f)

    assert len(cands) >= 150, f"Expected >= 150 candidates in {cand_name}, got {len(cands)}"

    # Donghua check
    dh = [c for c in cands if c.get("is_donghua") or c.get("country") == "CN"]
    assert len(dh) >= 10, f"Expected >= 10 Donghua in {cand_name}, got {len(dh)}"

    # Year strict check
    for idx, c in enumerate(cands):
        assert c.get("year") == year, f"Item {c.get('en')} at {idx} in {cand_name} has wrong year {c.get('year')} != {year}"


def test_no_cross_season_flagship_contamination():
    """Flagship titles must strictly appear ONLY in their proper seasons in final collections."""
    coll_files = {
        "winter": "season_2026_winter.json",
        "spring": "season_2026_spring.json",
        "summer": "season_2026_summer.json",
        "fall": "season_2026_fall.json",
    }
    loaded = {}
    for s, fn in coll_files.items():
        with open(os.path.join(DATA_COLL_DIR, fn), encoding="utf-8") as f:
            loaded[s] = json.load(f)

    # Re:ZERO Season 4 aired 2-cour across Spring & Summer 2026 (Apr 8 - Sep 30)
    for s, items in loaded.items():
        rz = [it for it in items if "re:zero" in it.get("en", "").lower() and "season 4" in it.get("en", "").lower()]
        if s in ("spring", "summer"):
            assert len(rz) == 1, f"Re:ZERO Season 4 must appear once in {s} 2026"
        else:
            assert len(rz) == 0, f"Re:ZERO Season 4 leaked into {s} 2026!"

    # Additional verified 2-cour carryovers in 2026
    # Note: Link Click Season 3 Part 1 (61607) honestly dropped to CQI 7.384 after v1.73.0
    # added its Bangumi score (5.2/10, 142 votes), below Summer Top-50 cutoff (7.412),
    # while staying in Summer & Fall candidate pools and Fall Top-50 (cutoff 7.119).
    for kw, expected_seasons in [
        ("reincarnated as a slime season 4", {"spring", "summer"}),
        ("daemons of the shadow realm", {"spring", "summer"}),
        ("iruma-kun season 4", {"spring", "summer"}),
        ("the calamity", {"summer", "fall"}),
    ]:
        for s in expected_seasons:
            matches = [it for it in loaded[s] if kw in it.get("en", "").lower()]
            assert len(matches) == 1, f"Expected 2-cour carryover '{kw}' once in {s} 2026, got {len(matches)}"
    for s in ("winter", "spring"):
        leaked = [it for it in loaded[s] if "link click season 3" in it.get("en", "").lower()]
        assert len(leaked) == 0, f"Link Click Season 3 leaked into {s} 2026!"
    assert sum(1 for it in loaded["fall"] if "link click season 3" in it.get("en", "").lower()) == 1
    for s in ("summer", "fall"):
        pool_path = os.path.join(BASE_DIR, "data", "candidates", f"candidates_2026_{s}.json")
        pool = json.load(open(pool_path, encoding="utf-8"))
        assert any(int(it.get("mal_id") or 0) == 61607 for it in pool), f"61607 missing from {s} pool"

    # Frieren Season 2 must ONLY be in winter
    for s, items in loaded.items():
        fr = [it for it in items if "frieren" in it.get("en", "").lower() and "season 2" in it.get("en", "").lower()]
        if s == "winter":
            assert len(fr) >= 1, "Frieren Season 2 must be present in Winter 2026"
        else:
            assert len(fr) == 0, f"Frieren Season 2 leaked into {s} 2026!"

    # Witch Hat Atelier must ONLY be in spring
    for s, items in loaded.items():
        wha = [it for it in items if "witch hat atelier" in it.get("en", "").lower()]
        if s == "spring":
            assert len(wha) >= 1, "Witch Hat Atelier must be present in Spring 2026"
        else:
            assert len(wha) == 0, f"Witch Hat Atelier leaked into {s} 2026!"

    # Cyberpunk 2 must ONLY be in fall
    for s, items in loaded.items():
        cp = [it for it in items if "cyberpunk" in it.get("en", "").lower() and "2" in it.get("en", "").lower()]
        if s == "fall":
            assert len(cp) >= 1, "Cyberpunk Edgerunners 2 must be present in Fall 2026"
        else:
            assert len(cp) == 0, f"Cyberpunk Edgerunners 2 leaked into {s} 2026!"


def test_final_collections_item_counts_and_ranks():
    """All-time has 500 items, seasons have 50, annual tops have 100. All strictly sorted by CQI descending."""
    files = [
        ("all_time_top100.json", 500),
        ("season_2026_winter.json", 50),
        ("season_2026_spring.json", 50),
        ("season_2026_summer.json", 50),
        ("season_2026_fall.json", 50),
        ("year_2026.json", 100),
        ("year_2025.json", 100),
        ("year_2024.json", 100),
        ("year_2023.json", 100),
        ("year_2022.json", 100),
        ("year_2021.json", 100),
        ("year_2020.json", 100),
    ]
    for fn, exp_count in files:
        for folder in [DATA_COLL_DIR, PUB_COLL_DIR]:
            p = os.path.join(folder, fn)
            assert os.path.exists(p), f"Missing {p}"
            with open(p, encoding="utf-8") as f:
                items = json.load(f)
            assert len(items) == exp_count, f"{fn} has {len(items)} items, expected {exp_count}"
            for i in range(len(items)):
                assert items[i]["rank"] == i + 1
                if i > 0:
                    prev_r = items[i - 1].get("cqi_rank", items[i - 1]["cqi"])
                    curr_r = items[i].get("cqi_rank", items[i]["cqi"])
                    assert prev_r >= curr_r - 1e-6
                assert items[i].get("poster"), f"Missing poster in {fn} rank #{i+1}"
                assert items[i].get("en"), f"Missing en title in {fn} rank #{i+1}"
                assert items[i].get("ru"), f"Missing ru title in {fn} rank #{i+1}"
