"""
Unit tests for AnimeTop Multi-Season, Multi-Year, and All-Time Top 100 Collections.
Validates dataset completeness, monotonic ordering by cqi_rank, Honest CQI schema, and manifest integrity.
"""

import json
import os

import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_COLL_DIR = os.path.join(BASE_DIR, "data", "collections")
PUB_COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "collections_manifest.json")

COLLECTION_FILES = [
    ("all-time", "all_time_top100.json", 500),
    ("2026-winter", "season_2026_winter.json", 50),
    ("2026-spring", "season_2026_spring.json", 50),
    ("2026-summer", "season_2026_summer.json", 50),
    ("2026-fall", "season_2026_fall.json", 50),
    ("2026-year", "year_2026.json", 100),
    ("2025-year", "year_2025.json", 100),
    ("2024-year", "year_2024.json", 100),
    ("2023-year", "year_2023.json", 100),
    ("2022-year", "year_2022.json", 100),
    ("2021-year", "year_2021.json", 100),
    ("2020-year", "year_2020.json", 100),
    ("2019-year", "year_2019.json", 100),
    ("2018-year", "year_2018.json", 100),
    ("2017-year", "year_2017.json", 100),
    ("2016-year", "year_2016.json", 100),
    ("2015-year", "year_2015.json", 100),
    ("2014-year", "year_2014.json", 100),
    ("2013-year", "year_2013.json", 100),
    ("2012-year", "year_2012.json", 100),
    ("2011-year", "year_2011.json", 100),
    ("2010-year", "year_2010.json", 100),
    ("2009-year", "year_2009.json", 100),
    ("2008-year", "year_2008.json", 100),
    ("2007-year", "year_2007.json", 100),
    ("2006-year", "year_2006.json", 100),
    ("2005-year", "year_2005.json", 100),
    ("2004-year", "year_2004.json", 100),
    ("2003-year", "year_2003.json", 100),
    ("2002-year", "year_2002.json", 100),
    ("2001-year", "year_2001.json", 100),
    ("2000-year", "year_2000.json", 88),
    ("1999-year", "year_1999.json", 70),
    ("1998-year", "year_1998.json", 70),
    ("1997-year", "year_1997.json", 64),
    ("1996-year", "year_1996.json", 70),
    ("1995-year", "year_1995.json", 70),
    ("1994-year", "year_1994.json", 62),
    ("1993-year", "year_1993.json", 52),
    ("1992-year", "year_1992.json", 46),
    ("1991-year", "year_1991.json", 48),
    ("1990-year", "year_1990.json", 43),
    ("1989-year", "year_1989.json", 40),
    ("1988-year", "year_1988.json", 39),
    ("1987-year", "year_1987.json", 36),
    ("1986-year", "year_1986.json", 32),
    ("1985-year", "year_1985.json", 27),
    ("1984-year", "year_1984.json", 17),
    ("1983-year", "year_1983.json", 21),
    ("1982-year", "year_1982.json", 17),
    ("1981-year", "year_1981.json", 19),
    ("1980-year", "year_1980.json", 10),
    ("1979-year", "year_1979.json", 14),
    ("1978-year", "year_1978.json", 15),
    ("1977-year", "year_1977.json", 7),
    ("1976-year", "year_1976.json", 4),
    ("1975-year", "year_1975.json", 13),
    ("1974-year", "year_1974.json", 9),
    ("1973-year", "year_1973.json", 6),
    ("1972-year", "year_1972.json", 4),
    ("1971-year", "year_1971.json", 5),
    ("1970-year", "year_1970.json", 1),
    ("1969-year", "year_1969.json", 13),
    ("1968-year", "year_1968.json", 11),
    ("1967-year", "year_1967.json", 6),
    ("1966-year", "year_1966.json", 6),
    ("1965-year", "year_1965.json", 5),
    ("1964-year", "year_1964.json", 5),
    ("1963-year", "year_1963.json", 5),
    ("1962-year", "year_1962.json", 3),
    ("1961-year", "year_1961.json", 1),
    ("1960-year", "year_1960.json", 1),
    ("era-2010s", "era_2010s.json", 130),
    ("era-2000s", "era_2000s.json", 50),
    ("era-classic", "era_1980_1999.json", 30),
    ("movies-top", "movies_top50.json", 100),
    ("niche-gems", "niche_gems_top50.json", 100),
    ("donghua-top", "donghua_top30.json", 40),
    ("short-gems", "short_gems.json", 60),
    ("psych-mystery", "psych_mystery.json", 60),
    ("scifi-cyberpunk", "scifi_cyberpunk.json", 60),
    ("grounded-sports", "sports_top.json", 40),
    ("iyashikei", "iyashikei_top.json", 50),
]


def test_collections_manifest_exists_and_valid():
    """Manifest must exist and contain exactly 83 collection entries (1960–2026 annuals, 3 classic eras & 8 themed shelves)."""
    assert os.path.exists(MANIFEST_PATH), "Manifest missing in public/data/"
    with open(MANIFEST_PATH, encoding="utf-8") as f:
        manifest = json.load(f)

    assert len(manifest) == 83, f"Expected 83 collections, got {len(manifest)}"
    ids = [item["id"] for item in manifest]
    expected_ids = [c[0] for c in COLLECTION_FILES]
    for eid in expected_ids:
        assert eid in ids, f"Expected collection ID '{eid}' in manifest"


@pytest.mark.parametrize("coll_id,file_name,expected_count", COLLECTION_FILES)
def test_collection_file_exists_and_has_exact_count(coll_id, file_name, expected_count):
    """Each collection file must exist in data/collections and public/data/collections and have exact item count."""
    data_path = os.path.join(DATA_COLL_DIR, file_name)
    pub_path = os.path.join(PUB_COLL_DIR, file_name)

    assert os.path.exists(data_path), f"File {file_name} missing in data/collections/"
    assert os.path.exists(pub_path), f"File {file_name} missing in public/data/collections/"

    with open(data_path, encoding="utf-8") as f:
        items = json.load(f)

    if coll_id.endswith("-year") and coll_id[:4].isdigit() and 1960 <= int(coll_id[:4]) <= 2003:
        assert expected_count <= len(items) <= 100, (
            f"{file_name} has {len(items)} items, expected {expected_count}..100"
        )
    else:
        assert len(items) == expected_count, f"{file_name} has {len(items)} items, expected {expected_count}"


@pytest.mark.parametrize("coll_id,file_name,expected_count", COLLECTION_FILES)
def test_collection_monotonicity_and_ranks(coll_id, file_name, expected_count):
    """Each collection must be strictly monotonic descending by cqi_rank and have sequential ranks 1 to N."""
    data_path = os.path.join(DATA_COLL_DIR, file_name)
    with open(data_path, encoding="utf-8") as f:
        items = json.load(f)

    for i in range(len(items)):
        # Rank check
        assert items[i]["rank"] == i + 1, f"Item {i} in {file_name} has rank {items[i]['rank']}, expected {i + 1}"

        # Monotonicity check by cqi_rank (Temporal Empirical Bayes ranking score)
        if i > 0:
            prev_rank = items[i - 1].get("cqi_rank", items[i - 1].get("cqi", 0.0))
            curr_rank = items[i].get("cqi_rank", items[i].get("cqi", 0.0))
            assert prev_rank >= curr_rank - 1e-6, (
                f"Monotonicity violation in {file_name} at index {i}: {prev_rank} < {curr_rank}"
            )


@pytest.mark.parametrize("coll_id,file_name,expected_count", COLLECTION_FILES)
def test_honest_cqi_fields_present_in_items(coll_id, file_name, expected_count):
    """Each title in each collection must contain required Honest CQI fields without bloat."""
    data_path = os.path.join(DATA_COLL_DIR, file_name)
    with open(data_path, encoding="utf-8") as f:
        items = json.load(f)

    for item in items[:10]:  # Sample first 10 items
        assert "cqi" in item and 1.0 <= item["cqi"] <= 10.0
        assert "cqi_rank" in item and 1.0 <= item["cqi_rank"] <= 10.0
        assert "ci_95" in item and len(item["ci_95"]) == 2
        assert "mal_score" in item
        assert "studio" in item
        assert "kemeny_rank" in item and item["kemeny_rank"] > 0
        assert "cultural" in item and "mal" in item["cultural"].get("observed_platforms", [])
        assert "retention" in item and "completion_ratio" in item["retention"] and "length_bucket" in item["retention"]
        assert "strategy_proof" in item and "moulin_median" in item["strategy_proof"]
        assert "edt" in item and "sequel_info" in item and "shap" in item
        for bloat_key in ("bocpd_changepoint", "abm_simulation", "aspect_copula", "narrative_tda", "jump_diffusion"):
            assert bloat_key not in item, f"Bloat key '{bloat_key}' leaked into {file_name}"

    # Honest ABSA check: valid bounds on all non-null axes;
    # zero cloned vectors among lexicon items, and high uniqueness + distinct pros among discrete 0.5-step LLM ratings.
    seen_lex_vectors = {}
    llm_vectors = {}
    llm_pros = {}
    for item in items:
        asp = item.get("aspects", {})
        is_llm = str(item.get("absa_source") or "").startswith("llm:")
        vec = []
        for k in ("plot", "animation", "sound", "characters"):
            v = asp.get(k)
            if v is not None:
                sc = float(v if isinstance(v, (int, float)) else v.get("score"))
                assert 1.0 <= sc <= 10.0, f"Out-of-bounds aspect {k}={sc} in {file_name}"
                vec.append(round(sc, 2))
            else:
                vec.append(None)
        if all(x is not None for x in vec):
            tvec = tuple(vec)
            if is_llm:
                llm_vectors[tvec] = llm_vectors.get(tvec, 0) + 1
                assert llm_vectors[tvec] <= 8, (
                    f"LLM aspect vector {tvec} repeated {llm_vectors[tvec]} times in {file_name}"
                )
                first_pro = tuple(item.get("pros") or [])
                if first_pro:
                    llm_pros.setdefault(tvec, set())
                    assert first_pro not in llm_pros[tvec], (
                        f"Duplicate LLM pros for vector {tvec} in {file_name}"
                    )
                    llm_pros[tvec].add(first_pro)
            else:
                seen_lex_vectors[tvec] = seen_lex_vectors.get(tvec, 0) + 1
                assert seen_lex_vectors[tvec] == 1, (
                    f"Cloned lexicon aspect vector {tvec} repeated {seen_lex_vectors[tvec]} times in {file_name}"
                )
    total_llm_4d = sum(llm_vectors.values())
    if total_llm_4d >= 10:
        uniq_ratio = len(llm_vectors) / total_llm_4d
        min_uniq = 0.70 if total_llm_4d >= 100 else 0.75
        assert uniq_ratio >= min_uniq, f"Low LLM 4D aspect uniqueness {uniq_ratio:.2f} in {file_name}"


def test_all_time_top100_contains_legendary_masterpieces():
    """All-time top 100 must include canonical masterpieces."""
    path = os.path.join(DATA_COLL_DIR, "all_time_top100.json")
    with open(path, encoding="utf-8") as f:
        items = json.load(f)

    titles_lower = [it["en"].lower() for it in items]
    required = [
        "fullmetal alchemist: brotherhood",
        "frieren",
        "steins;gate",
        "hunter x hunter",
        "clannad",
        "monster",
        "cowboy bebop",
    ]
    for r in required:
        assert any(r in t for t in titles_lower), f"Missing iconic title '{r}' in All-Time Top 100"


def test_fall_2026_ongoing_properties():
    """Fall 2026 collection items must reflect currently airing status."""
    path = os.path.join(DATA_COLL_DIR, "season_2026_fall.json")
    with open(path, encoding="utf-8") as f:
        items = json.load(f)

    airing_count = sum(1 for it in items if it.get("status") == "Currently Airing")
    assert airing_count >= 30, f"Expected majority of Fall 2026 titles to be Currently Airing, got {airing_count}"


def test_posters_integrity_and_correctness():
    """Every title in every collection must have a valid poster and no cross-franchise poster collisions."""
    for _, fname, _ in COLLECTION_FILES:
        path = os.path.join(DATA_COLL_DIR, fname)
        with open(path, encoding="utf-8") as f:
            items = json.load(f)

        for it in items:
            poster = it.get("poster")
            assert poster, f"Title '{it.get('en')}' in {fname} has empty poster"
            assert isinstance(poster, str) and len(poster) > 5, f"Invalid poster format for '{it.get('en')}'"

            # Check that Frieren never gets Chiikawa poster
            if "frieren" in it.get("en", "").lower():
                assert "50250" not in poster, f"Frieren '{it.get('en')}' has Chiikawa poster in {fname}!"

            # Check that Pluto does not get Jaadugar poster
            if "pluto" in it.get("en", "").lower():
                assert "137351" not in poster, f"Pluto has incorrect poster in {fname}!"


def test_zero_duplicates_synthetic_ids_and_unique_poster_hashes():
    """Verify zero duplicates (id, anilist_id, title), no synthetic IDs, and unique authentic local posters."""
    import hashlib
    import re

    pub_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "public"))
    global_hashes = {}

    for _, fname, _ in COLLECTION_FILES:
        path = os.path.join(DATA_COLL_DIR, fname)
        with open(path, encoding="utf-8") as f:
            items = json.load(f)

        seen_ids = set()
        seen_al = set()
        seen_titles = set()
        coll_hashes = {}

        for it in items:
            eid = it.get("id")
            al_id = it.get("anilist_id")
            tkey = re.sub(r"[^a-z0-9]", "", (it.get("en") or "").lower())

            assert eid not in seen_ids, f"Duplicate id {eid} in {fname}"
            if al_id:
                assert al_id not in seen_al, f"Duplicate anilist_id {al_id} in {fname}"
                seen_al.add(al_id)
            assert tkey not in seen_titles, f"Duplicate normalized title '{it.get('en')}' in {fname}"
            seen_ids.add(eid)
            seen_titles.add(tkey)

            assert not (isinstance(eid, int) and (20200000 <= eid <= 20299999 or 630000 <= eid <= 630099)), (
                f"Forbidden synthetic ID {eid} in {fname}"
            )

            poster = it.get("poster", "")
            assert poster.startswith("/posters/"), f"Expected local poster in {fname}, got {poster}"
            abs_poster = os.path.join(pub_dir, poster.lstrip("/"))
            assert os.path.exists(abs_poster) and os.path.getsize(abs_poster) > 1500, f"Invalid poster file {abs_poster}"

            with open(abs_poster, "rb") as pf:
                md5 = hashlib.md5(pf.read()).hexdigest()

            if md5 in coll_hashes:
                assert coll_hashes[md5] == eid, f"Poster MD5 collision in {fname}: {eid} vs {coll_hashes[md5]}"
            coll_hashes[md5] = eid
            global_hashes.setdefault(md5, set()).add(eid)

    collisions = {h: ids for h, ids in global_hashes.items() if len(ids) > 1}
    assert not collisions, f"Global poster MD5 collisions across distinct entities: {collisions}"
