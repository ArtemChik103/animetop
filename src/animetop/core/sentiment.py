"""
Sentiment extraction and mood categorization for seasonal anime.
"""

from typing import List, Dict, Any, Tuple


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
    Extracts key thematic pros and cons from review texts.
    """
    pros = []
    cons = []
    
    full_text = " ".join([str(r.get("text", "")) for r in reviews]).lower()
    
    # Heuristics for pros
    if "animation" in full_text or "sakuga" in full_text or "visuals" in full_text:
        pros.append("Выдающаяся визуальная постановка и сакуга")
    if "soundtrack" in full_text or "ost" in full_text or "music" in full_text:
        pros.append("Мощный атмосферный саундтрек")
    if "writing" in full_text or "pacing" in full_text or "plot" in full_text or "story" in full_text:
        pros.append("Проработанная драматургия и режиссура")
    if "character" in full_text or "protagonist" in full_text:
        pros.append("Глубокое раскрытие персонажей")
        
    # Heuristics for cons
    if "slow" in full_text or "pacing issue" in full_text:
        cons.append("Неторопливый темп в первых эпизодах")
    if "cgi" in full_text or "3d" in full_text:
        cons.append("Использование 3D CGI в отдельных сценах")
    if "complex" in full_text or "confusing" in full_text:
        cons.append("Высокий порог вхождения в лор")
        
    if not pros:
        pros = ["Качественная реализация жанрового канона", "Стабильная производственная планка"]
    if not cons:
        cons = ["Требует погружения в контекст сеттинга"]
        
    return pros[:3], cons[:2]
