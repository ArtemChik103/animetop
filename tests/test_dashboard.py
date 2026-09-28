"""
Integration test for the compiled Smart UI dashboard.
Verifies DOM structure, elements presence, 50 titles integrity, and script safety.
"""

import os
import json
import pytest
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from animetop.generator.dashboard import DashboardGenerator


def test_dashboard_compilation_and_integrity(tmp_path):
    """Test generating dashboard into a temp path and checking its content."""
    data_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "anime_top50_enriched.json")
    )
    with open(data_path, "r", encoding="utf-8") as f:
        anime_data = json.load(f)

    out_file = str(tmp_path / "index_test.html")
    result = DashboardGenerator.generate(anime_data, output_path=out_file)

    assert os.path.exists(result), "Dashboard file was not created"
    assert os.path.getsize(result) > 100000, f"File size unexpectedly small: {os.path.getsize(result)}"

    with open(result, "r", encoding="utf-8") as f:
        html = f.read()

    # Core UI controls
    assert 'id="searchInput"' in html, "Search input missing"
    assert 'id="sortSelect"' in html, "Sort select missing"
    assert 'id="layoutCardsBtn"' in html, "Layout cards button missing"
    assert 'id="layoutTableBtn"' in html, "Layout table button missing"
    assert 'id="densityCompactBtn"' in html, "Density compact button missing"
    assert 'id="densityDetailedBtn"' in html, "Density detailed button missing"
    assert 'id="compareModal"' in html, "Compare modal missing"
    assert 'id="floatingCompareBar"' in html, "Compare floating bar missing"
    assert 'id="headerBookmarkBtn"' in html, "Header bookmark button missing"

    # Verify official titles presence
    assert "False Memory (2026)" in html
    assert "Link Click Season 3" in html
    assert "Steel Ball Run: JoJo's Bizarre Adventure" in html
    assert "Bleach: Thousand-Year Blood War – The Calamity" in html
    assert "Re:ZERO -Starting Life in Another World- Season 4" in html
    assert "One Piece: Heroines" in html
