"""
Integration tests for enriched Summer 2026 dataset integrity,
Top-20 pool diversity, and realistic episodic dynamics.
"""

import json
import os


def test_top20_pool_and_review_diversity():
    """Verify that Top-20 pool has exactly 20 items and review counts are diverse."""
    data_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "anime_top50_enriched.json")
    )
    with open(data_path, encoding="utf-8") as f:
        anime_data = json.load(f)

    top20_items = [x for x in anime_data if x.get("is_curated_top20")]
    assert len(top20_items) == 20, f"Expected 20 top items, got {len(top20_items)}"

    quality_top20 = [x for x in anime_data if x.get("quality_rank", 99) <= 20]
    assert len(quality_top20) == 20, f"Expected 20 quality top items, got {len(quality_top20)}"

    rev_counts = set(x.get("n_revs", 0) for x in anime_data)
    assert len(rev_counts) > 5, "Review counts are not diverse (too few distinct values)"
    assert 215 not in [x.get("n_revs") for x in anime_data[:10]], (
        "Artificially inflated 215 reviews count found in top 10"
    )

    for item in anime_data:
        assert "157291.jpg" not in item.get("image", ""), f"Dead 404 image URL in {item['en']}"
        assert "144673.jpg" not in item.get("image", ""), f"Dead 404 image URL in {item['en']}"


def test_realistic_episodic_and_status_retention():
    """Verify realistic episode metadata and status-based retention across Summer 2026."""
    data_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "anime_top50_enriched.json")
    )
    with open(data_path, encoding="utf-8") as f:
        anime_data = json.load(f)

    sbr = next(x for x in anime_data if "steel ball run" in x["en"].lower())
    assert sbr["episodes_aired"] == 12, f"Expected 12 aired episodes for SBR, got {sbr.get('episodes_aired')}"
    assert sbr["episodes_total"] == 24
    assert "12" in sbr["episodes_label"]
    assert sbr["sequel_info"]["node_type"] in ("spin_off", "sequel")

    movies = [x for x in anime_data if "movie" in x["en"].lower()]
    for m in movies:
        assert m["episodes_aired"] == 1

    cand_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "candidates", "candidates_2026_summer.json")
    )
    with open(cand_path, encoding="utf-8") as cf:
        heroines = next(x for x in json.load(cf) if "heroines" in x["en"].lower())
    assert heroines.get("episodes_aired") == 1

    false_memory = next(x for x in anime_data if "false memory" in x["en"].lower())
    assert false_memory["episodes_aired"] == 7
    assert false_memory["retention"]["is_estimated"] is False

    bleach = next(x for x in anime_data if "bleach" in x["en"].lower())
    assert bleach["episodes_aired"] == 10

    rezero = next(x for x in anime_data if "re:zero" in x["en"].lower())
    assert rezero["episodes_aired"] == 19

    mushoku = next(x for x in anime_data if "mushoku" in x["en"].lower())
    assert mushoku["episodes_aired"] == 14
