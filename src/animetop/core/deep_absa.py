"""
Deep Multilingual Semantic Aspect-Based Sentiment Analysis (ABSA).
Performs syntax-aware sentiment parsing across EN, RU, JA, and ZH, with
contextual irony detection and indirect source-reader purism identification.
"""

import math
import re
from functools import lru_cache
from typing import Any, Dict, List, Tuple

ASPECT_CATEGORIES = ["plot", "animation", "sound", "characters", "pacing"]

# Contextual Irony & Sarcasm patterns across 4 languages
IRONY_PATTERNS = [
    # English
    r"\bmasterpiece\s+of\s+garbage\b",
    r"\b10/10\s+(?:slide\s*show|garbage|crap|joke)\b",
    r"\bwritten\s+(?:in|during)\s+(?:5\s+minutes|lunch\s*break)\b",
    r"\banimators?\s+were\s+paid\s+in\s+exposure\b",
    r"\bpeak\s+cinema\s*\(\s*not\s*\)\b",
    r"\bbudget\s+went\s+(?:all\s+)?into\s+(?:the\s+)?(?:op|opening)\b",
    r"\bpowerpoint\s+(?:presentation|animation)\b",
    # Russian
    r"шедевр\s+для\s+мусорки",
    r"10\s+из\s+10\s+слайд[\s-]*шоу",
    r"сценарий\s+за\s+5\s+минут",
    r"бюджет\s+ушел\s+на\s+опенинг",
    r"(?:гениально|шедевр)\s*\(\s*нет\s*\)",
    r"анимаци[яи]\s+уровня\s+(?:пауэрпоинт|powerpoint|слайдов)",
    r"писали\s+левой\s+пяткой",
    # Japanese
    r"演出神\s*[（\(]笑[）\)]",
    r"作画崩壊の極み",
    r"予算が(?:オープニング|OP)で尽きた",
    r"紙芝居アニメ",
    # Chinese
    r"ppt动画",
    r"神作\s*[（\(]反讽[）\)]",
    r"预算全在(?:op|OP)",
    r"剧本用脚写的",
    r"作画崩塌",
]

# Indirect Purism patterns (nuanced adaptation critique without generic "manga is better")
INDIRECT_PURISM_PATTERNS = [
    # English
    r"\bin\s+chapter\s+\d+\b",
    r"\bvolume\s+\d+\s+explained\b",
    r"\bskipped\s+(?:the\s+)?(?:training|backstory|arc|scene)\b",
    r"\bwhy\s+cut\s+(?:the\s+)?(?:scene|monologue|dialogue)\b",
    r"\bcontext\s+makes\s+sense\s+in\s+the\s+(?:manga|novel)\b",
    # Russian
    r"в\s+главе\s+\d+",
    r"в\s+томе\s+\d+",
    r"пропустили\s+арку",
    r"почему\s+вырезали\s+(?:сцену|монолог|диалог)",
    r"в\s+первоисточнике\s+(?:это\s+)?имело\s+смысл",
    r"ранобэ\s+лучше\s+раскры(?:ло|вает)",
    # Japanese
    r"原作の(?:あの)?(?:重要|名)?シーンがカット",
    r"第\d+話の(?:心理描写|伏線)が省略",
    r"小説版の(?:設定|伏線)が消えた",
    # Chinese
    r"(?:小说|漫画)第\d+[卷话章]的(?:伏笔|剧情)被删",
    r"为什么把关键剧情跳过",
    r"原作里明明解释过",
]

# Contrastive clause conjunctions
CONTRASTIVE_CONJUNCTIONS = [
    # English
    r"\bbut\b", r"\bhowever\b", r"\balthough\b", r"\bnevertheless\b", r"\byet\b", r"\bthough\b",
    # Russian
    r"\bно\b", r"\bоднако\b", r"\bхотя\b", r"\bтем\s+не\s+менее\b", r"\bвпрочем\b",
    # Japanese
    r"しかし", r"だが", r"けれども", r"なのに",
    # Chinese
    r"但是", r"然而", r"不过", r"虽然",
]

ASPECT_KEYWORDS = {
    "plot": {
        "en": ["plot", "story", "writing", "script", "narrative", "twist", "lore", "climax"],
        "ru": ["сюжет", "история", "сценарий", "повествование", "лора", "твист", "драматургия"],
        "ja": ["シナリオ", "脚本", "ストーリー", "伏線", "構成"],
        "zh": ["剧情", "故事", "剧本", "叙事", "伏笔"],
    },
    "animation": {
        "en": ["animation", "sakuga", "visuals", "art", "drawing", "crayons", "cgi", "framerate"],
        "ru": ["анимация", "сакуга", "визуал", "рисовка", "графика", "кадры", "cgi"],
        "ja": ["作画", "作監", "アニメーション", "アクション", "カット"],
        "zh": ["作画", "动画", "视觉", "画面", "打戏"],
    },
    "sound": {
        "en": ["sound", "ost", "music", "soundtrack", "voice", "voice acting", "va", "seiyuu", "opening", "ending"],
        "ru": ["звук", "ост", "музыка", "саундтрек", "сейю", "озвучка", "опенинг", "эндинг"],
        "ja": ["音響", "劇伴", "声優", "音楽", "主題歌"],
        "zh": ["配乐", "声优", "音效", "音乐", "配音"],
    },
    "characters": {
        "en": ["character", "protagonist", "development", "cast", "villain", "hero", "relationship"],
        "ru": ["персонаж", "герой", "протагонист", "развитие", "каст", "злодей", "взаимоотношения"],
        "ja": ["キャラクター", "主人公", "成長", "登場人物", "心理"],
        "zh": ["角色", "主角", "人物", "人设", "成长"],
    },
    "pacing": {
        "en": ["pacing", "tempo", "dragged", "rushed", "slow", "fast", "timing"],
        "ru": ["темп", "пейсинг", "затянуто", "скомкано", "динамика", "быстро", "медленно"],
        "ja": ["テンポ", "尺", "間延び", "駆け足"],
        "zh": ["节奏", "推进", "拖沓", "赶戏"],
    },
}


_POS_WORDS = (
    "great", "masterpiece", "amazing", "superb", "brilliant", "excellent",
    "отличн", "шедевр", "великолепн", "прекрасн", "良", "神", "佳", "好",
)
_NEG_WORDS = (
    "bad", "terrible", "awful", "trash", "horrible", "poor",
    "ужасн", "плох", "провал", "слаб", "мусор", "差", "崩", "烂", "毁",
)
_POS_RE = re.compile("|".join(re.escape(w) for w in _POS_WORDS))
_NEG_RE = re.compile("|".join(re.escape(w) for w in _NEG_WORDS))
_ASPECT_CLAUSE_RES: Tuple[Tuple[str, re.Pattern[str]], ...] = tuple(
    (
        asp,
        re.compile(
            "|".join(
                (rf"\b{re.escape(kw)}\b" if re.fullmatch(r"[a-z]+", kw) else re.escape(kw))
                for lang_kws in lang_dict.values()
                for kw in lang_kws
            )
        ),
    )
    for asp, lang_dict in ASPECT_KEYWORDS.items()
)


_IRONY_RES = tuple(re.compile(p, re.IGNORECASE) for p in IRONY_PATTERNS)
_IRONY_ANY_RE = re.compile("|".join(f"(?:{p})" for p in IRONY_PATTERNS), re.IGNORECASE)
_PURISM_RES = tuple(re.compile(p, re.IGNORECASE) for p in INDIRECT_PURISM_PATTERNS)
_PURISM_ANY_RE = re.compile("|".join(f"(?:{p})" for p in INDIRECT_PURISM_PATTERNS), re.IGNORECASE)
_CONTRAST_SPLIT_RE = re.compile("|".join(f"(?:{p})" for p in CONTRASTIVE_CONJUNCTIONS), re.IGNORECASE)


@lru_cache(maxsize=8192)
def _analyze_text_cached(text: str) -> Tuple[bool, bool, Tuple[str, ...], Tuple[str, ...], Tuple[Tuple[str, float], ...]]:
    if not text or not text.strip():
        return False, False, (), (), tuple((a, 0.0) for a in ASPECT_CATEGORIES)

    ironic_phrases = [m.group(0) for rx in _IRONY_RES if (m := rx.search(text))] if _IRONY_ANY_RE.search(text) else []
    has_irony = len(ironic_phrases) > 0

    purism_phrases = [m.group(0) for rx in _PURISM_RES if (m := rx.search(text))] if _PURISM_ANY_RE.search(text) else []
    has_indirect_purism = len(purism_phrases) > 0

    clauses = _CONTRAST_SPLIT_RE.split(text)
    aspect_polarity = {a: 0.0 for a in ASPECT_CATEGORIES}
    aspect_counts = {a: 0 for a in ASPECT_CATEGORIES}

    for clause in clauses:
        clause_lower = clause.lower()
        pos_count = len(set(_POS_RE.findall(clause_lower)))
        neg_count = len(set(_NEG_RE.findall(clause_lower)))

        # Invert only the clause that actually contains an ironic phrase (not the entire review)
        clause_is_ironic = has_irony and bool(_IRONY_ANY_RE.search(clause))
        if clause_is_ironic:
            pos_count, neg_count = 0, max(neg_count, 1 + pos_count)

        score = 1.0 if pos_count > neg_count else (-1.0 if neg_count > pos_count else 0.0)

        for asp, rx in _ASPECT_CLAUSE_RES:
            if rx.search(clause_lower):
                aspect_polarity[asp] += score
                aspect_counts[asp] += 1

    normalized_polarity = tuple(
        (a, round(aspect_polarity[a] / max(1, aspect_counts[a]), 2) if aspect_counts[a] > 0 else 0.0)
        for a in ASPECT_CATEGORIES
    )
    return has_irony, has_indirect_purism, tuple(ironic_phrases), tuple(purism_phrases), normalized_polarity


class DeepMultilingualABSA:
    """
    Syntax and discourse-aware ABSA with context-aware polarity resolution.
    """

    def __init__(self):
        self.irony_regexes = [re.compile(p, re.IGNORECASE) for p in IRONY_PATTERNS]
        self.irony_any_regex = re.compile("|".join(f"(?:{p})" for p in IRONY_PATTERNS), re.IGNORECASE)
        self.purism_regexes = [re.compile(p, re.IGNORECASE) for p in INDIRECT_PURISM_PATTERNS]
        self.purism_any_regex = re.compile("|".join(f"(?:{p})" for p in INDIRECT_PURISM_PATTERNS), re.IGNORECASE)
        split_pattern = "|".join(f"(?:{p})" for p in CONTRASTIVE_CONJUNCTIONS)
        self.contrast_split = re.compile(split_pattern, re.IGNORECASE)

    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Parses a single review text across aspects, irony, and purism.
        """
        has_irony, has_purism, ironic_tuple, purism_tuple, norm_pairs = _analyze_text_cached(text)
        return {
            "irony_detected": has_irony,
            "indirect_purism_detected": has_purism,
            "ironic_phrases": list(ironic_tuple),
            "purism_phrases": list(purism_tuple),
            "aspect_polarity": dict(norm_pairs),
        }

    def analyze_reviews_batch(self, reviews: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Processes a batch of reviews for a title.
        """
        all_irony = []
        all_purism = []
        aspect_sums = {a: 0.0 for a in ASPECT_CATEGORIES}
        aspect_weights = {a: 0.0 for a in ASPECT_CATEGORIES}

        for r in reviews:
            txt = r.get("text") or r.get("summary") or ""
            res = self.analyze_text(txt)
            if res["irony_detected"]:
                all_irony.extend(res["ironic_phrases"])
            if res["indirect_purism_detected"]:
                all_purism.extend(res["purism_phrases"])

            weight = float(r.get("upvotes") or r.get("helpful") or 1.0)
            weight = math.log1p(max(0.0, weight)) + 1.0

            for a in ASPECT_CATEGORIES:
                pol = res["aspect_polarity"][a]
                if abs(pol) > 0.01:
                    aspect_sums[a] += pol * weight
                    aspect_weights[a] += weight

        net_polarity = {}
        for a in ASPECT_CATEGORIES:
            w_sum = aspect_weights[a]
            net_polarity[a] = round(aspect_sums[a] / max(1.0, w_sum), 3) if w_sum > 0 else 0.0

        return {
            "has_irony": len(all_irony) > 0,
            "ironic_phrases": list(set(all_irony)),
            "has_indirect_purism": len(all_purism) > 0,
            "purism_phrases": list(set(all_purism)),
            "aspect_net_polarities": net_polarity,
            "standalone_compensation": round(min(0.35, len(all_purism) * 0.10), 3),
        }


_DEFAULT_ANALYZER = DeepMultilingualABSA()


def run_deep_absa(reviews: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Helper functional interface reusing precompiled regex analyzer."""
    return _DEFAULT_ANALYZER.analyze_reviews_batch(reviews)
