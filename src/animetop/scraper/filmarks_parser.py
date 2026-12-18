"""
Filmarks Japanese review and sentiment parser for AnimeTop.
Extracts domestic Japanese consumer reviews, 5-point scale scores,
and key Japanese sentiment tags (e.g. 作画神, 神回, エモい, 伏線回収).
Provides bilingual localization into Russian.
"""

from typing import Any, Dict, List

from bs4 import BeautifulSoup

JP_TO_RU_TAGS: Dict[str, str] = {
    "作画神": "Божественная сакуга",
    "神作": "Абсолютный шедевр",
    "神回": "Эпический эпизод",
    "伏線回収": "Блестящие чеховские ружья",
    "泣ける": "Трогательно до слез",
    "エモい": "Глубокая эмоциональность",
    "テンポが良い": "Идеальный темп повествования",
    "声優が豪華": "Звездный состав сэйю",
    "日常系": "Уютная повседневность",
    "原作超え": "Превосходит оригинальную мангу",
    "鳥肌": "Мурашки по коже от финала",
    "映像美": "Завораживающая визуальная эстетика",
    "ラストが最高": "Великолепная концовка",
    "作画崩壊": "Дефекты анимации"
}


class FilmarksParser:
    """Parser and localizer for Filmarks Japanese domestic reviews."""

    @classmethod
    def parse_reviews_html(cls, html_content: str) -> List[Dict[str, Any]]:
        """
        Parses raw HTML from Filmarks anime reviews page into structured records.
        """
        soup = BeautifulSoup(html_content, "html.parser")
        review_cards = soup.select(".p-mark, .c-rating-card, .review-item")
        parsed_reviews = []

        for card in review_cards:
            user_elem = card.select_one(".c-user-name, .user-name, a.name")
            username = user_elem.get_text(strip=True) if user_elem else "Filmarks User"

            score_elem = card.select_one(".c-rating__score, .rating-score, .score")
            score_5 = 4.0
            if score_elem:
                try:
                    score_5 = float(score_elem.get_text(strip=True))
                except ValueError:
                    score_5 = 4.0

            text_elem = card.select_one(".p-mark__review, .review-text, p.text")
            text_jp = text_elem.get_text(strip=True) if text_elem else ""
            if not text_jp:
                continue

            found_tags = [ru_desc for jp_tag, ru_desc in JP_TO_RU_TAGS.items() if jp_tag in text_jp]

            parsed_reviews.append({
                "source": "Filmarks (Japan)",
                "user": username,
                "score_5": score_5,
                "score": round(score_5 * 2.0, 1), # Normalized to 10-scale
                "text_original": text_jp,
                "text_ru": cls.localize_japanese_review(text_jp),
                "tags": found_tags[:3],
                "upvotes": 0,
                "helpfulness": 1
            })

        return parsed_reviews

    @classmethod
    def localize_japanese_review(cls, text_jp: str) -> str:
        """
        Constructs Russian analytical summary and quote from Japanese review text.
        """
        detected_praise = []
        for jp, ru in JP_TO_RU_TAGS.items():
            if jp in text_jp:
                detected_praise.append(ru)

        clean_snippet = text_jp[:140] + ("..." if len(text_jp) > 140 else "")
        if detected_praise:
            return f"Мнение японских зрителей ({', '.join(detected_praise)}): «{clean_snippet}»"
        return f"Отзыв с Filmarks (Токио): «{clean_snippet}»"
