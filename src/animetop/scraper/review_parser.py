"""
Review Parser and Bias Cleansing for MyAnimeList reviews.
Filters out broadcast schedule delays (e.g. Bleach TYBW hiatus case)
and defends against review-bombing and unhelpful troll 1/10 scores.
"""

import re
from typing import List, Dict, Any, Tuple


class ReviewParser:
    """Parses and sanitizes user reviews from MyAnimeList."""

    # Keywords indicating complaints about broadcast delays / hiatus rather than anime content
    SCHEDULE_BIAS_KEYWORDS = [
        "delayed", "hiatus", "postponed", "production delay", "break",
        "delay", "why delayed", "broadcast issue", "schedule change"
    ]

    @classmethod
    def is_schedule_biased(cls, review_text: str, score: float) -> bool:
        """
        Detects if a low score review (<= 4/10) is primarily an emotional rant
        about broadcast delays rather than artistic/narrative critique.
        """
        if score > 4.0:
            return False
        
        text_lower = review_text.lower()
        bias_count = sum(1 for kw in cls.SCHEDULE_BIAS_KEYWORDS if kw in text_lower)
        # If review is short or heavily mentions delays with a 1-3 score
        if bias_count >= 2 or (bias_count >= 1 and len(text_lower.split()) < 60):
            return True
        return False

    @classmethod
    def sanitize_reviews(cls, reviews: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filters out biased reviews and returns sanitized review list.
        """
        sanitized = []
        for r in reviews:
            score = float(r.get("score") or r.get("rating", 7.0))
            text = r.get("text", "")
            if cls.is_schedule_biased(text, score):
                continue
            sanitized.append(r)
        return sanitized

    @classmethod
    def extract_scores(cls, reviews: List[Dict[str, Any]]) -> List[float]:
        """Extracts valid numeric scores from review list."""
        scores = []
        for r in reviews:
            val = r.get("score") or r.get("rating")
            if val is not None:
                try:
                    scores.append(float(val))
                except ValueError:
                    continue
        return scores
