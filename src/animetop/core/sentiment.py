"""
Sentiment extraction and mood categorization for seasonal anime.
"""

import re
from typing import Any, Dict, List, Tuple


def determine_moods(genres: List[str], synopsis: str = "") -> List[str]:
    """
    Categorizes anime into curated moods:
    - story: deep plot, narrative focus
    - dark: psychological, thriller, horror, mystery
    - hype: action, shounen, high adrenaline
    - cozy: slice of life, comedy, comforting
    - romance: romance, drama
    - epic: fantasy, adventure, sci-fi
    """
    moods = set()
    genres_lower = [g.lower() for g in genres]
    text_lower = synopsis.lower()

    if any(g in genres_lower for g in ["action", "sports", "shounen"]) or "battle" in text_lower or "tournament" in text_lower:
        moods.add("hype")

    if any(g in genres_lower for g in ["psychological", "suspense", "horror", "mystery"]) or "dark" in text_lower or "death" in text_lower:
        moods.add("dark")

    if any(g in genres_lower for g in ["drama", "mystery", "sci-fi"]) or "investigation" in text_lower or "conspiracy" in text_lower:
        moods.add("story")

    if any(g in genres_lower for g in ["slice of life", "comedy", "gourmet"]) or "everyday" in text_lower:
        moods.add("cozy")

    if any(g in genres_lower for g in ["romance", "romantic subtext"]):
        moods.add("romance")

    if any(g in genres_lower for g in ["fantasy", "adventure", "supernatural"]) or "world" in text_lower or "kingdom" in text_lower:
        moods.add("epic")

    if not moods:
        moods.add("story")

    return sorted(list(moods))


def extract_pros_and_cons(reviews: List[Dict[str, Any]]) -> Tuple[List[str], List[str]]:
    """
    Extracts key thematic pros and cons from review texts using ABSA.
    """
    pros = []
    cons = []

    full_text = " ".join([str(r.get("text", "") or r.get("body", "") or r.get("text_ru", "")) for r in reviews]).lower()

    # Heuristics for pros (English, Russian, Asian critique markers with negation guard)
    if any(k in full_text for k in ["animation", "sakuga", "visuals", "сакуга", "анимац", "рисовк", "作画"]) and not re.search(r"\b(?:bad|poor|weak|terrible|awful)\s+(?:animation|visuals)\b", full_text):
        pros.append("Выдающаяся визуальная постановка и сакуга")
    if any(k in full_text for k in ["soundtrack", "ost", "music", "саундтрек", "музык", "звук", "сэйю", "配乐"]) and not re.search(r"\b(?:bad|poor|weak|generic|forgettable)\s+(?:soundtrack|ost|music)\b", full_text):
        pros.append("Мощный атмосферный саундтрек")
    if any(k in full_text for k in ["writing", "pacing", "plot", "story", "сценар", "драматург", "сюжет", "лор", "剧本"]):
        pros.append("Проработанная драматургия и режиссура")
    if any(k in full_text for k in ["character", "protagonist", "персонаж", "геро", "характер", "人物"]):
        pros.append("Глубокое раскрытие персонажей")
    if "worldbuilding" in full_text or re.search(r"\bмир(?:а|у|ом)?\b", full_text) or "сеттинг" in full_text or "лора" in full_text:
        pros.append("Детализированный и самобытный сеттинг")

    # Heuristics for cons
    if re.search(r"\bslow\b", full_text) and not re.search(r"\bnot\s+slow\b", full_text) or any(k in full_text for k in ["pacing issue", "нетороплив", "затянут", "тягомотин"]):
        cons.append("Неторопливый темп в первых эпизодах")
    if any(k in full_text for k in ["cgi", "3d", "3д", "модел"]):
        cons.append("Использование 3D CGI в отдельных сценах")
    if any(k in full_text for k in ["complex", "confusing", "порог", "сложн", "непонятн"]):
        cons.append("Высокий порог вхождения в лор")
    if any(k in full_text for k in ["rushed", "скомкан", "спешк", "галопом"]):
        cons.append("Скомканный темп повествования в развязке")

    if not pros:
        pros = ["Качественная реализация жанрового канона", "Стабильная производственная планка"]
    if not cons:
        cons = ["Требует погружения в контекст сеттинга"]

    return pros[:3], cons[:2]
