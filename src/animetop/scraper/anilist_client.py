"""
AniList GraphQL API client for AnimeTop.
Fetches anime metadata, community scores, and detailed user reviews.
Supports offline fallback and robust error handling.
"""

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

ANILIST_API_URL = "https://graphql.anilist.co"

ANILIST_REVIEW_QUERY = """
query ($idMal: Int) {
  Media(idMal: $idMal, type: ANIME) {
    id
    idMal
    title {
      romaji
      english
      native
    }
    averageScore
    meanScore
    popularity
    favourites
    reviews(page: 1, perPage: 5, sort: [RATING_DESC, ID_DESC]) {
      pageInfo {
        total
      }
      nodes {
        id
        summary
        body
        rating
        ratingAmount
        score
        user {
          name
          avatar {
            medium
          }
        }
      }
    }
  }
}
"""


class AniListClient:
    """Client for fetching structured review datasets from AniList GraphQL."""

    @classmethod
    def fetch_by_mal_id(cls, mal_id: int, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """
        Queries AniList GraphQL API by MyAnimeList ID.
        Returns parsed media record with review nodes or None on network error.
        """
        payload = json.dumps({
            "query": ANILIST_REVIEW_QUERY,
            "variables": {"idMal": mal_id}
        }).encode("utf-8")

        req = urllib.request.Request(
            ANILIST_API_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AnimeTop-CQI/3.0 (Educational MAL Audit)"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    media = data.get("data", {}).get("Media")
                    if media:
                        return cls.parse_media_reviews(media)
        except Exception:
            # Gracefully handle network timeouts / offline environments
            pass

        return None

    @classmethod
    def parse_media_reviews(cls, media_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parses raw AniList Media response into standard AnimeTop review structure.
        """
        avg_score = media_data.get("averageScore")
        raw_reviews = media_data.get("reviews", {}).get("nodes", [])

        reviews_list = []
        for r in raw_reviews:
            summary = r.get("summary", "").strip()
            body = r.get("body", "").strip()
            score_100 = r.get("score", 80)
            score_10 = round(score_100 / 10.0, 1)
            upvotes = r.get("rating", 0)
            username = r.get("user", {}).get("name", "AniList Critic")

            reviews_list.append({
                "source": "AniList",
                "user": username,
                "score": score_10,
                "score_raw": score_100,
                "summary": summary,
                "text": body[:400] + ("..." if len(body) > 400 else ""),
                "upvotes": upvotes,
                "helpfulness": upvotes
            })

        return {
            "platform": "AniList",
            "anilist_id": media_data.get("id"),
            "score": round((avg_score / 10.0), 2) if avg_score else None,
            "popularity": media_data.get("popularity", 0),
            "favourites": media_data.get("favourites", 0),
            "reviews_count": media_data.get("reviews", {}).get("pageInfo", {}).get("total", len(reviews_list)),
            "reviews": reviews_list
        }
