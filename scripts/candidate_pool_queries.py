"""AniList GraphQL query strings and retry helper extracted from fetch_and_build_candidate_pools.py."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

ANILIST_API = "https://graphql.anilist.co"

QUERY_SEASON = """
query ($season: MediaSeason, $seasonYear: Int, $country: CountryCode, $page: Int) {
  Page(page: $page, perPage: 50) {
    pageInfo { hasNextPage }
    media(season: $season, seasonYear: $seasonYear, countryOfOrigin: $country, type: ANIME, sort: POPULARITY_DESC) {
      id
      idMal
      title { romaji english native }
      format
      status
      episodes
      season
      seasonYear
      startDate { year month day }
      averageScore
      popularity
      genres
      countryOfOrigin
      studios(isMain: true) { nodes { name } }
      coverImage { extraLarge large medium }
    }
  }
}
"""

QUERY_YEAR = """
query ($year: Int, $country: CountryCode, $page: Int) {
  Page(page: $page, perPage: 50) {
    pageInfo { hasNextPage }
    media(seasonYear: $year, countryOfOrigin: $country, type: ANIME, sort: POPULARITY_DESC) {
      id
      idMal
      title { romaji english native }
      format
      status
      episodes
      season
      seasonYear
      startDate { year month day }
      averageScore
      popularity
      genres
      countryOfOrigin
      studios(isMain: true) { nodes { name } }
      coverImage { extraLarge large medium }
    }
  }
}
"""

QUERY_CN_DATE = """
query ($start: FuzzyDateInt, $end: FuzzyDateInt, $page: Int) {
  Page(page: $page, perPage: 50) {
    pageInfo { hasNextPage }
    media(startDate_greater: $start, startDate_lesser: $end, countryOfOrigin: "CN", type: ANIME, sort: POPULARITY_DESC) {
      id
      idMal
      title { romaji english native }
      format
      status
      episodes
      season
      seasonYear
      startDate { year month day }
      averageScore
      popularity
      genres
      countryOfOrigin
      studios(isMain: true) { nodes { name } }
      coverImage { extraLarge large medium }
    }
  }
}
"""

QUERY_ALL_TIME = """
query ($country: CountryCode, $page: Int, $sort: [MediaSort]) {
  Page(page: $page, perPage: 50) {
    pageInfo { hasNextPage }
    media(countryOfOrigin: $country, type: ANIME, sort: $sort) {
      id
      idMal
      title { romaji english native }
      format
      status
      episodes
      season
      seasonYear
      startDate { year month day }
      averageScore
      popularity
      genres
      countryOfOrigin
      studios(isMain: true) { nodes { name } }
      coverImage { extraLarge large medium }
    }
  }
}
"""


def execute_graphql(query: str, variables: Dict[str, Any]) -> List[Dict[str, Any]]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        ANILIST_API,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "AnimeTop/1.0 (Auditing Candidate Pools)",
        },
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    return data.get("data", {}).get("Page", {}).get("media", [])
        except urllib.error.HTTPError as e:
            if e.code == 429:
                retry_after = int(e.headers.get("Retry-After", 60))
                print(f"[RATE LIMIT 429] Waiting {retry_after}s before retry...")
                time.sleep(retry_after + 2)
            else:
                time.sleep(2.0 + attempt * 2.0)
                if attempt == 4:
                    print(f"[WARN] GraphQL request failed: {variables}, error: {e}")
                    return []
        except Exception as e:
            time.sleep(2.0 + attempt * 2.0)
            if attempt == 4:
                print(f"[WARN] GraphQL request failed: {variables}, error: {e}")
                return []
    return []
