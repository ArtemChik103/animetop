"""
Bangumi API client and Chinese review localization engine for AnimeTop.
Queries Bangumi API v0 (api.bgm.tv) for subject ratings, community comments («吐槽»),
and long-form critique («日志»).
Provides bilingual localization (Chinese original + Russian analytical translation).
"""

import json
import urllib.request
from typing import Any, Dict, Optional

BANGUMI_API_BASE = "https://api.bgm.tv/v0"

# Community term translations for Donghua and Anime reviews
CN_TO_RU_TERMS: Dict[str, str] = {
    "神作": "Шедевр",
    "神回": "Эпическая серия",
    "作画崩坏": "Провал анимации",
    "制作精良": "Первоклассный продакшн",
    "打斗精彩": "Великолепная боевка",
    "剧情紧凑": "Плотный, насыщенный сюжет",
    "节奏起飞": "Стремительный захватывающий темп",
    "人物塑造": "Глубокая проработка персонажей",
    "建模精致": "Высокая детализация 3D-моделей",
    "滤镜厚重": "Чрезмерные визуальные фильтры",
    "烂尾": "Слитый финал",
    "高开低走": "Мощный старт, но спад к концу",
    "伏笔回收": "Блестящее раскрытие чеховских ружей",
    "视听盛宴": "Аудиовизуальный триумф"
}


class BangumiClient:
    """Client for fetching and localizing reviews from Bangumi (bgm.tv)."""

    @classmethod
    def fetch_subject_comments(cls, subject_id: int, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """
        Fetches comments from Bangumi API v0 for a subject.
        """
        url = f"{BANGUMI_API_BASE}/subjects/{subject_id}/comments?limit=10"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "AnimeTop-CQI/3.0 (https://github.com/animetop)",
                "Accept": "application/json"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    return cls.parse_comments(data, subject_id)
        except Exception:
            pass

        return None

    @classmethod
    def parse_comments(cls, raw_data: Dict[str, Any], subject_id: int) -> Dict[str, Any]:
        """
        Parses Bangumi comments into AnimeTop standard review format with Russian insights.
        """
        raw_items = raw_data.get("data", [])
        reviews = []

        for item in raw_items:
            user = item.get("user", {}).get("nickname") or item.get("user", {}).get("username", "BangumiOtaku")
            rate = item.get("rate")
            if rate is None or float(rate) <= 0:
                continue
            comment_text = item.get("comment", "").strip()
            if not comment_text:
                continue

            # Identify recognized tags
            found_tags = [ru_desc for cn_term, ru_desc in CN_TO_RU_TERMS.items() if cn_term in comment_text]

            reviews.append({
                "source": "Bangumi",
                "user": user,
                "score": float(rate),
                "score_raw": rate,
                "text_original": comment_text,
                "text_ru": cls.localize_chinese_comment(comment_text),
                "tags": found_tags[:3],
                "upvotes": 0,
                "helpfulness": 1
            })

        return {
            "platform": "Bangumi",
            "subject_id": subject_id,
            "reviews_count": raw_data.get("total", len(reviews)),
            "reviews": reviews
        }

    @classmethod
    def localize_chinese_comment(cls, text: str) -> str:
        """
        Translates or structures key sentiment insight from a Chinese comment.
        """
        insights = []
        for cn, ru in CN_TO_RU_TERMS.items():
            if cn in text:
                insights.append(ru)

        if insights:
            return f"Критика сообщества: {', '.join(insights)}. «{text[:120]}»"
        return f"Отзыв сообщества: «{text[:120]}»"
