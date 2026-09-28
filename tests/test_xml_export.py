"""
Unit tests for XML export compatibility with MyAnimeList and Shikimori.
"""

import os
import json
import xml.etree.ElementTree as ET
import pytest
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from animetop.generator.xml_exporter import generate_mal_xml


def test_mal_xml_generation():
    """Verify generated XML conforms to MAL import schema and is well-formed."""
    sample_data = [
        {
            "id": 60568,
            "en": "False Memory (2026)",
            "category": "ONA",
            "cqi": 9.236,
            "rank": 1
        },
        {
            "id": 61607,
            "en": "Link Click Season 3",
            "category": "ONA",
            "cqi": 9.215,
            "rank": 2
        }
    ]

    xml_str = generate_mal_xml(sample_data, user_name="TestUser")
    assert xml_str.startswith("<?xml"), "XML header missing"

    # Parse XML to verify syntax
    root = ET.fromstring(xml_str)
    assert root.tag == "myanimelist"

    myinfo = root.find("myinfo")
    assert myinfo is not None
    assert myinfo.find("user_total_anime").text == "2"

    anime_elements = root.findall("anime")
    assert len(anime_elements) == 2

    first_anime = anime_elements[0]
    assert first_anime.find("series_animedb_id").text == "60568"
    assert first_anime.find("series_title").text == "False Memory (2026)"
    assert first_anime.find("series_type").text == "ONA"
    assert first_anime.find("my_status").text == "Plan to Watch"
