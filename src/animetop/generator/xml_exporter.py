"""
MyAnimeList & Shikimori XML Watchlist Exporter.
Allows 1-click importing of top titles and bookmarks directly into MAL / Shikimori.
"""

import time
import xml.sax.saxutils as saxutils
from typing import Any, Dict, List


def generate_mal_xml(
    anime_items: List[Dict[str, Any]],
    user_name: str = "AnimeTopUser",
    collection_label: str = "Summer 2026",
) -> str:
    """
    Generates standard MyAnimeList XML export file.
    """
    total = len(anime_items)
    now = int(time.time())

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8" ?>',
        '<myanimelist>',
        '  <myinfo>',
        '    <user_id>0</user_id>',
        f'    <user_name>{saxutils.escape(user_name)}</user_name>',
        '    <user_export_type>1</user_export_type>',
        f'    <user_total_anime>{total}</user_total_anime>',
        '    <user_total_watching>0</user_total_watching>',
        '    <user_total_completed>0</user_total_completed>',
        '    <user_total_onhold>0</user_total_onhold>',
        '    <user_total_dropped>0</user_total_dropped>',
        f'    <user_total_plantowatch>{total}</user_total_plantowatch>',
        '  </myinfo>'
    ]

    for item in anime_items:
        aid = item.get("mal_id") or item.get("id", 0)
        title = str(item.get("en") or item.get("title_en") or item.get("title", "Unknown")).replace("]]>", "")
        cat = item.get("category", "TV")
        eps = int(item.get("episodes_total") or item.get("episodes") or 0)
        cqi = item.get("cqi", 0.0)
        rank = item.get("rank", 0)
        label = item.get("collection_id") or collection_label
        tags = f"AnimeTop {label} Rank #{rank} | CQI: {cqi}".replace("]]>", "")

        xml_lines.extend([
            '  <anime>',
            f'    <series_animedb_id>{saxutils.escape(str(aid))}</series_animedb_id>',
            f'    <series_title><![CDATA[{title}]]></series_title>',
            f'    <series_type>{saxutils.escape(str(cat))}</series_type>',
            f'    <series_episodes>{eps}</series_episodes>',
            '    <my_id>0</my_id>',
            '    <my_watched_episodes>0</my_watched_episodes>',
            '    <my_start_date>0000-00-00</my_start_date>',
            '    <my_finish_date>0000-00-00</my_finish_date>',
            '    <my_score>0</my_score>',
            '    <my_status>Plan to Watch</my_status>',
            '    <my_rewatching>0</my_rewatching>',
            '    <my_rewatching_ep>0</my_rewatching_ep>',
            f'    <my_last_updated>{now}</my_last_updated>',
            f'    <my_tags><![CDATA[{tags}]]></my_tags>',
            '  </anime>'
        ])

    xml_lines.append('</myanimelist>')
    return '\n'.join(xml_lines)
