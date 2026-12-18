"""
Scraper and data ingestion utilities for MyAnimeList, AniList, Bangumi, and Filmarks.
"""

from .anilist_client import AniListClient
from .bangumi_client import BangumiClient
from .cross_platform_aggregator import CrossPlatformAggregator
from .filmarks_parser import FilmarksParser
from .review_parser import ReviewParser
from .season_parser import SeasonParser
from .titles_db import OFFICIAL_TITLES_MAP, get_official_title

__all__ = [
    "OFFICIAL_TITLES_MAP",
    "get_official_title",
    "SeasonParser",
    "ReviewParser",
    "AniListClient",
    "BangumiClient",
    "FilmarksParser",
    "CrossPlatformAggregator",
]
