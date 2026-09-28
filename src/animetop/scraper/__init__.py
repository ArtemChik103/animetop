"""
Scraper and data ingestion utilities for MyAnimeList seasonal catalogs and reviews.
"""

from .titles_db import OFFICIAL_TITLES_MAP, get_official_title
from .season_parser import SeasonParser
from .review_parser import ReviewParser

__all__ = [
    "OFFICIAL_TITLES_MAP",
    "get_official_title",
    "SeasonParser",
    "ReviewParser",
]
