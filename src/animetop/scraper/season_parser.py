"""
Seasonal Anime Catalog Parser for MyAnimeList.
Extracts anime metadata, categories, scores, member counts, genres, and synopsis.
"""

import re
from typing import Any, Dict, List

from bs4 import BeautifulSoup

from .titles_db import get_official_title


class SeasonParser:
    """Parser for MyAnimeList seasonal anime pages."""

    @staticmethod
    def parse_html(html_content: str) -> List[Dict[str, Any]]:
        """
        Parses raw HTML of a MyAnimeList seasonal page into structured records.
        """
        soup = BeautifulSoup(html_content, "html.parser")
        categories = soup.select(".anime-seasonal-by-category, .seasonal-anime-list")
        items = []

        for cat in categories:
            cat_header = cat.select_one(".anime-header, h2, h3")
            cat_name = cat_header.get_text(strip=True) if cat_header else "Unknown"

            anime_cards = cat.select(".seasonal-anime")
            for card in anime_cards:
                title_elem = card.select_one(".title a, .link-title")
                if not title_elem:
                    continue
                title_jp = title_elem.get_text(strip=True)
                raw_href = title_elem.get("href", "")
                link = str(raw_href[0] if isinstance(raw_href, list) else raw_href or "")

                m = re.search(r"/anime/(\d+)", link)
                anime_id = int(m.group(1)) if m else None

                score_elem = card.select_one(".score, .score-label")
                score_raw = score_elem.get_text(strip=True) if score_elem else "N/A"
                try:
                    score = float(score_raw)
                except ValueError:
                    score = None

                members_elem = card.select_one(".member")
                members_raw = members_elem.get_text(strip=True) if members_elem else "0"
                m_num = SeasonParser._parse_members(members_raw)

                info_elem = card.select_one(".info")
                info_str = info_elem.get_text(" ", strip=True) if info_elem else ""

                genres = [g.get_text(strip=True) for g in card.select(".genre a")]
                producers = [p.get_text(strip=True) for p in card.select(".producer a")]
                synopsis_elem = card.select_one(".synopsis .preline, .synopsis")
                synopsis = synopsis_elem.get_text(" ", strip=True) if synopsis_elem else ""

                # Official title resolution
                title_en = get_official_title(anime_id, title_jp) if anime_id else title_jp

                items.append({
                    "id": anime_id,
                    "category": cat_name,
                    "title": title_jp,
                    "title_en": title_en,
                    "link": link,
                    "score": score,
                    "score_raw": score_raw,
                    "members": m_num,
                    "members_raw": members_raw,
                    "info": info_str,
                    "genres": genres,
                    "producers": producers,
                    "synopsis": synopsis
                })

        # Deduplicate by ID
        unique_items: Dict[int, Dict[str, Any]] = {}
        for it in items:
            aid = it["id"]
            if isinstance(aid, int) and (aid not in unique_items or (it["score"] is not None and unique_items[aid]["score"] is None)):
                unique_items[aid] = it

        return list(unique_items.values())

    @staticmethod
    def _parse_members(raw_val: str) -> int:
        """Parses members string like '336K' or '1,200,000' into integer."""
        if not raw_val:
            return 0
        clean_m = raw_val.replace(",", "").strip()
        if clean_m.endswith("K"):
            try:
                return int(float(clean_m[:-1]) * 1000)
            except ValueError:
                return 0
        elif clean_m.endswith("M"):
            try:
                return int(float(clean_m[:-1]) * 1000000)
            except ValueError:
                return 0
        else:
            try:
                return int(clean_m)
            except ValueError:
                return 0
