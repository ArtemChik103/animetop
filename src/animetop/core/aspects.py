"""
Honest Aspect-Based Sentiment Analysis (ABSA) Engine for AnimeTop.
Decomposes anime reception into 5 axes:
1. plot (Сюжет и драматургия)
2. animation (Сакуга и анимация)
3. sound (Звук и OST)
4. characters (Глубина персонажей)
5. pacing (Ритм и темп)

Guarantees:
- Zero genre/studio template fallback clones.
- Honest Missingness: any aspect with < min_mentions (default 5) real mentions
  is marked as None ('Недостаточно данных').
- Global cohort-level calibration without per-title CQI coupling, preserving
  authentic authorial contrast (e.g. high plot / weak pacing).
"""

import math
import re
import statistics
from functools import lru_cache
from typing import Any, Dict, List, Optional, Set, Tuple, Union

DEFAULT_ASPECT_WEIGHTS: Dict[str, float] = {
    "plot": 0.20,
    "animation": 0.20,
    "sound": 0.20,
    "characters": 0.20,
    "pacing": 0.20,
}

ASPECT_KEYS: Tuple[str, ...] = ("plot", "animation", "sound", "characters", "pacing")

ASPECT_LABELS_RU: Dict[str, str] = {
    "plot": "Сюжет и драматургия",
    "animation": "Сакуга и анимация",
    "sound": "Звук и OST",
    "characters": "Глубина персонажей",
    "pacing": "Ритм и темп",
}

ASPECT_LEXICONS: Dict[str, List[str]] = {
    "plot": [
        "plot", "story", "writing", "screenplay", "narrative", "twist", "lore", "worldbuilding",
        "mystery", "premise", "climax", "ending", "storyline", "script", "foreshadowing",
        "сюжет", "драматургия", "история", "сценарий", "твист", "лор", "завязка", "развязка",
        "финал", "концовка", "клиффхэнгер", "интрига", "剧本", "剧情", "伏笔",
        "adaptation", "intrigue", "stakes", "экранизация", "замысел",
    ],
    "animation": [
        "animation", "sakuga", "visuals", "visual", "art", "cgi", "3d", "framerate", "aesthetic",
        "cinematography", "drawing", "fluidity", "vfx", "lighting", "shading", "artstyle",
        "анимация", "сакуга", "визуал", "рисовка", "графика", "картинка", "кадры", "режиссура",
        "динамика", "визуальный", "作画", "画面", "特效",
        "choreography", "camera", "polish", "хореография", "постановка", "background", "backgrounds",
    ],
    "sound": [
        "sound", "ost", "soundtrack", "audio", "bgm", "voiceover", "seiyuu", "composer",
        "vocals", "vocal", "voice", "opening", "instrumentation", "acoustic",
        "harmonies", "orchestral",
        "саундтрек", "звук", "озвучка", "сэйю", "опенинг", "эндинг", "вокал", "композитор",
        "配乐", "声优",
    ],
    "characters": [
        "character", "characters", "protagonist", "antagonist", "cast", "development", "arc",
        "chemistry", "villain", "hero", "persona", "archetype", "personality", "relationships",
        "персонаж", "герой", "протагонист", "антагонист", "развитие", "арка", "химия",
        "характер", "раскрытие", "харизма", "人物", "角色", "主角",
        "charisma", "vulnerability", "banter", "харизматичный", "взаимодействие",
    ],
    "pacing": [
        "pacing", "tempo", "flow", "rhythm", "filler", "drag", "dragged", "rush", "rushed",
        "slog", "slow", "fast", "consistency", "episode", "episodes",
        "темп", "ритм", "затянуто", "спешка", "филлер", "тягомотина", "хронометраж",
        "повествование", "тайминг", "бодрый", "节奏", "集数",
    ],
}

POSITIVE_VALENCE: Dict[str, float] = {
    "masterpiece": 0.65, "breathtaking": 0.65, "brilliant": 0.60, "outstanding": 0.55,
    "exceptional": 0.55, "superb": 0.55, "peak": 0.60, "stunning": 0.55, "divine": 0.60,
    "immaculate": 0.60, "godly": 0.60, "flawless": 0.65, "heartbreaking": 0.45, "genius": 0.55,
    "fluid": 0.45, "cinematic": 0.50, "beautiful": 0.45, "gorgeous": 0.55, "captivating": 0.50,
    "phenomenal": 0.65, "mindblowing": 0.60, "dynamic": 0.40, "masterly": 0.55, "memorable": 0.45,
    "amazing": 0.55, "great": 0.45, "excellent": 0.55, "fantastic": 0.55, "wonderful": 0.50,
    "love": 0.45, "loved": 0.45, "incredible": 0.55, "compelling": 0.45, "engaging": 0.45,
    "top-notch": 0.55, "impressive": 0.45, "stellar": 0.55, "phenomenally": 0.60, "fitting": 0.35,
    "well-written": 0.55, "well-paced": 0.55, "catchy": 0.40, "likable": 0.40, "likeable": 0.40,
    "joy": 0.45, "warm": 0.35, "expressive": 0.40, "immersive": 0.45, "resonant": 0.45,
    "good": 0.30, "solid": 0.30, "decent": 0.25, "consistent": 0.30, "enjoyable": 0.30,
    "nice": 0.25, "tight": 0.35, "clever": 0.35, "polished": 0.45, "authentic": 0.45,
    "шедевр": 0.65, "великолепно": 0.55, "потрясающе": 0.55, "отлично": 0.45, "божественно": 0.60,
    "лучший": 0.50, "эпично": 0.50, "восторг": 0.55, "безупречно": 0.60, "захватывающе": 0.50,
    "хорошо": 0.30, "годно": 0.30, "приятно": 0.25, "убедительно": 0.35, "выдающийся": 0.55,
    "神作": 0.65, "顶级": 0.55, "神回": 0.55,
}

NEGATIVE_VALENCE: Dict[str, float] = {
    "horrible": -0.65, "terrible": -0.65, "awful": -0.65, "trash": -0.65, "disaster": -0.70,
    "garbage": -0.65, "ruined": -0.60, "crap": -0.65, "disappointing": -0.50, "unwatchable": -0.75,
    "cringe": -0.45, "mediocre": -0.35, "tedious": -0.45, "pointless": -0.45,
    "weak": -0.40, "bland": -0.40, "boring": -0.45, "clunky": -0.35, "shallow": -0.40,
    "flat": -0.35, "generic": -0.35, "confusing": -0.35, "slow": -0.30, "dragged": -0.45,
    "drags": -0.45, "rushed": -0.45, "issue": -0.25, "issues": -0.30, "bad": -0.45,
    "poor": -0.45, "worst": -0.65, "forgettable": -0.40, "inconsistent": -0.35, "static": -0.40,
    "slideshow": -0.60, "awkward": -0.35, "underdeveloped": -0.45, "repetitive": -0.40, "lacking": -0.35,
    "слив": -0.65, "ужасно": -0.65, "провал": -0.70, "катастрофа": -0.70, "отвратительно": -0.65,
    "мусор": -0.65, "шлак": -0.65, "убого": -0.55, "кринж": -0.45, "посредственно": -0.35,
    "уныло": -0.40, "картонно": -0.40, "бездарно": -0.55, "скучно": -0.40, "слабо": -0.35,
    "плоско": -0.35, "вторично": -0.30, "невнятно": -0.35, "затянуто": -0.45, "скомкано": -0.45,
    "烂": -0.65,
}

NEGATION_TOKENS: Set[str] = {
    "not", "no", "never", "hardly", "barely", "lack", "without", "nowhere", "isnt", "wasnt",
    "didnt", "dont", "doesnt", "не", "ни", "нет", "без", "нехватка", "лишен", "отнюдь", "вовсе",
}

AMPLIFIER_TOKENS: Dict[str, float] = {
    "very": 1.35, "extremely": 1.55, "insanely": 1.65, "masterfully": 1.50, "truly": 1.30,
    "phenomenally": 1.65, "deeply": 1.30, "incredibly": 1.50, "remarkably": 1.40,
    "очень": 1.35, "невероятно": 1.55, "безумно": 1.65, "крайне": 1.45, "абсолютно": 1.45,
}

_CLAUSE_SPLIT_RE = re.compile(
    r"[.,;!?\n]+|\b(?:but|however|yet|although|though|nevertheless|nonetheless|но|однако|хотя|зато|тем не менее)\b",
    re.IGNORECASE,
)
_WORD_RE = re.compile(r"[\w\-]+")

# Ambiguous short stems must match strictly (prevent e.g. 'drag'->'dragon', 'cast'->'castle', 'flow'->'flower', 'flat'->'flattering', 'good'->'goodbye')
_EXACT_ONLY_STEMS: Set[str] = {
    "drag", "cast", "flow", "flat", "good", "love", "slow", "plot", "hero", "lore", "rush", "slog", "peak", "cute",
    "nice", "warm", "poor", "weak", "fast", "pace", "fine", "best", "draw", "edit", "song", "tune", "dark", "deep",
}

_ASPECT_EXACT: Dict[str, Tuple[str, ...]] = {}
_ASPECT_PREFIX4: Dict[str, List[Tuple[str, str]]] = {}
for _aspect_name, _kw_list in ASPECT_LEXICONS.items():
    for _kw in _kw_list:
        _ASPECT_EXACT.setdefault(_kw, ())
        if _aspect_name not in _ASPECT_EXACT[_kw]:
            _ASPECT_EXACT[_kw] = _ASPECT_EXACT[_kw] + (_aspect_name,)
        if len(_kw) >= 5 and _kw not in _EXACT_ONLY_STEMS:
            _ASPECT_PREFIX4.setdefault(_kw[:4], []).append((_aspect_name, _kw))

_POS_PREFIX4: Dict[str, List[Tuple[str, float]]] = {}
for _pw, _pv in POSITIVE_VALENCE.items():
    if len(_pw) >= 5 and _pw not in _EXACT_ONLY_STEMS:
        _POS_PREFIX4.setdefault(_pw[:4], []).append((_pw, _pv))

_NEG_PREFIX4: Dict[str, List[Tuple[str, float]]] = {}
for _nw, _nv in NEGATIVE_VALENCE.items():
    if len(_nw) >= 5 and _nw not in _EXACT_ONLY_STEMS:
        _NEG_PREFIX4.setdefault(_nw[:4], []).append((_nw, _nv))


@lru_cache(maxsize=65536)
def _match_word_aspects(w: str) -> Tuple[str, ...]:
    exact = _ASPECT_EXACT.get(w, ())
    if len(w) < 5:
        return exact
    bucket = _ASPECT_PREFIX4.get(w[:4])
    if not bucket:
        return exact
    matched_set = set(exact)
    for aspect, kw in bucket:
        if aspect not in matched_set and w.startswith(kw):
            matched_set.add(aspect)
    return tuple(matched_set)


@lru_cache(maxsize=65536)
def _match_word_valence(w: str) -> float:
    val = POSITIVE_VALENCE.get(w, 0.0) or NEGATIVE_VALENCE.get(w, 0.0)
    if val != 0.0 or len(w) < 5:
        return val
    p4 = w[:4]
    for pos_word, p_val in _POS_PREFIX4.get(p4, ()):
        if w.startswith(pos_word):
            return p_val
    for neg_word, n_val in _NEG_PREFIX4.get(p4, ()):
        if w.startswith(neg_word):
            return n_val
    return 0.0


def normalize_aspect_weights(weights: Dict[str, float]) -> Dict[str, float]:
    total = sum(weights.values())
    if total <= 0:
        return dict(DEFAULT_ASPECT_WEIGHTS)
    return {k: round(v / total, 4) for k, v in weights.items()}


def calculate_aspect_score(
    aspects: Dict[str, Optional[float]],
    weights: Optional[Dict[str, float]] = None,
) -> Optional[float]:
    """Calculates weighted mean over non-missing aspect scores."""
    w = normalize_aspect_weights(weights or DEFAULT_ASPECT_WEIGHTS)
    num = 0.0
    den = 0.0
    for key, weight in w.items():
        val = aspects.get(key)
        if isinstance(val, dict):
            val = val.get("score")
        if val is not None:
            num += weight * float(val)
            den += weight
    if den <= 1e-6:
        return None
    return round(num / den, 3)


def regularize_aspect_ceiling(
    score: float,
    max_ceiling: float = 9.85,
    inflection_point: float = 9.40,
) -> float:
    if score <= inflection_point:
        return round(max(1.0, score), 2)
    delta = score - inflection_point
    span = max_ceiling - inflection_point
    shrunk = inflection_point + span * math.tanh(delta / span)
    return round(min(max_ceiling, max(1.0, shrunk)), 2)


def validate_aspects(aspects: Dict[str, Any]) -> Dict[str, Optional[float]]:
    sanitized: Dict[str, Optional[float]] = {}
    for key in ASPECT_KEYS:
        raw_val = aspects.get(key) if isinstance(aspects, dict) else None
        if isinstance(raw_val, dict):
            raw_val = raw_val.get("score") if raw_val.get("score") is not None else raw_val.get("val")
        if raw_val is None:
            sanitized[key] = None
            continue
        try:
            val = float(raw_val)
            sanitized[key] = regularize_aspect_ceiling(val)
        except (ValueError, TypeError):
            sanitized[key] = None
    return sanitized


def extract_aspect_profile_honest(
    texts: Union[str, List[str]],
    base_score: float = 7.5,
    min_mentions: int = 5,
    review_ratings: Optional[List[Optional[float]]] = None,
    title: str = "",
    genres: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Audits real aspect mentions and clause-level sentiment across review texts.
    - Strips occurrences of the anime's own title (e.g. 'Sound! Euphonium') before
      lexicon matching so title words do not contaminate aspect counts/sentiment.
    - For Music-genre titles, restricts 'sound' triggers to production/audio tokens
      (ost, soundtrack, bgm, audio, seiyuu, acoustic, etc.) to avoid confounding plot drama.
    - When mentions[axis] < min_mentions: returns None ('Недостаточно данных').
    """
    is_music_genre = any("music" in str(g).lower() for g in (genres or []))
    _music_prod_tokens = {
        "sound", "ost", "soundtrack", "bgm", "audio", "seiyuu", "voiceover", "composer",
        "sounddesign", "opening", "vocals", "vocal", "voice", "instrumentation", "acoustic",
        "harmonies", "orchestral", "саундтрек", "звук", "озвучка", "сэйю", "композитор", "配乐", "声优",
    }
    _plot_drama_words = {
        "heartbreaking", "painful", "tragic", "struggle", "struggling", "conflict",
        "tension", "pressure", "failure", "failed", "defeat", "lose", "losing", "cry", "cried",
    }
    text_corpus = [texts] if isinstance(texts, str) else list(texts)
    title_clean = re.sub(r"[^\w\s]+", " ", (title or "").lower()).strip()
    title_rx = re.compile(r"\b" + re.escape(title_clean) + r"\b", re.IGNORECASE) if len(title_clean) >= 4 else None
    aspect_clauses: Dict[str, List[float]] = {k: [] for k in ASPECT_KEYS}
    aspect_mentions: Dict[str, int] = {k: 0 for k in ASPECT_KEYS}
    aspect_rating_adj: Dict[str, List[float]] = {k: [] for k in ASPECT_KEYS}

    for idx, doc in enumerate(text_corpus):
        if not doc or not str(doc).strip():
            continue
        doc_str = str(doc)
        if title_rx is not None:
            doc_str = title_rx.sub(" ", re.sub(r"([a-zA-Z])!([a-zA-Z])", r"\1 \2", doc_str))
        r_score: Optional[float] = None
        if review_ratings and idx < len(review_ratings):
            raw_rs = review_ratings[idx]
            if raw_rs is not None:
                r_score = float(raw_rs)

        clauses = _CLAUSE_SPLIT_RE.split(doc_str)
        seen_in_doc: Set[str] = set()
        for clause in clauses:
            words = [w.strip().lower() for w in _WORD_RE.findall(clause)]
            if not words:
                continue
            word_set = set(words)
            mentioned: Set[str] = set()
            for w in word_set:
                mentioned.update(_match_word_aspects(w))
            if "sound" in mentioned and is_music_genre:
                if not any(t in _music_prod_tokens for t in word_set):
                    mentioned.discard("sound")
                elif word_set & _plot_drama_words and not word_set & {"ost", "soundtrack", "audio", "bgm"}:
                    mentioned.discard("sound")
            if not mentioned:
                continue

            clause_val = 0.0
            neg_window = 0
            amplifier = 1.0
            for w in words:
                w_clean = w.replace("'", "")
                if w_clean in NEGATION_TOKENS:
                    neg_window = 3
                    continue
                if w_clean in AMPLIFIER_TOKENS:
                    amplifier = AMPLIFIER_TOKENS[w_clean]
                    if neg_window > 0:
                        neg_window -= 1
                    continue
                # Avoid treating narrative 'slowly' as pacing drag unless clause actually mentions pacing
                if w_clean == "slowly" and "pacing" not in mentioned:
                    if neg_window > 0:
                        neg_window -= 1
                    continue
                val = _match_word_valence(w_clean)
                if val != 0.0:
                    clause_val += val * (-1.0 if neg_window > 0 else 1.0) * amplifier
                    amplifier = 1.0
                    neg_window = 0
                elif neg_window > 0:
                    neg_window -= 1

            for asp in mentioned:
                aspect_mentions[asp] += 1
                aspect_clauses[asp].append(clause_val)
                if r_score is not None and asp not in seen_in_doc:
                    aspect_rating_adj[asp].append(r_score - base_score)
                    seen_in_doc.add(asp)

    aspects: Dict[str, Optional[float]] = {}
    confidence: Dict[str, str] = {}
    raw_deltas: Dict[str, float] = {}

    for asp in ASPECT_KEYS:
        cnt = aspect_mentions[asp]
        if cnt < min_mentions:
            aspects[asp] = None
            confidence[asp] = "insufficient"
            raw_deltas[asp] = 0.0
            continue

        clauses_vals = aspect_clauses[asp]
        # Empirical Bayes mean sentiment per mention (shrinks small mention counts smoothly)
        shrunk_pol = sum(clauses_vals) / float(cnt + 4.0)
        # Optional subtle signal from ratings of reviews that discuss this aspect
        r_diffs = aspect_rating_adj[asp]
        rating_shift = (sum(r_diffs) / float(len(r_diffs) + 6.0)) * 0.25 if r_diffs else 0.0

        delta = 1.15 * math.tanh(shrunk_pol * 2.2) + max(-0.35, min(0.35, rating_shift))
        raw_deltas[asp] = round(delta, 4)
        score = regularize_aspect_ceiling(max(1.0, min(9.85, base_score + delta)))
        aspects[asp] = round(score, 2)
        confidence[asp] = "high" if cnt >= 15 else "medium"

    return {
        "aspects": aspects,
        "mentions": aspect_mentions,
        "confidence": confidence,
        "raw_deltas": raw_deltas,
        "min_mentions": min_mentions,
    }


def extract_aspect_sentiments(
    texts: Union[str, List[str]],
    base_score: float = 7.5,
    cqi13_mode: bool = False,
) -> Dict[str, float]:
    """
    Backwards-compatible sentiment helper returning numeric aspect estimates across 5 axes
    (uses base_score for axes without mentions when a strictly numeric dict is requested).
    """
    prof = extract_aspect_profile_honest(texts, base_score=base_score, min_mentions=1)
    return {
        k: float(prof["aspects"][k]) if prof["aspects"][k] is not None else round(base_score, 2)
        for k in ASPECT_KEYS
    }


def calibrate_cohort_aspects(
    items: List[Dict[str, Any]],
    cqi_field: str = "cqi",
    ref_aspect_stats: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Per-axis Robust Z-norm calibration:
    - Normalizes each of the 5 aspect axes independently by its own median & MAD
      (eliminating lexical bias toward 'animation' or systemic depression of 'pacing').
    - When ref_aspect_stats is provided (computed once over the global catalog/LLM cache),
      aspect scores are strictly Zero-Drift across seasonal, annual, and all-time collections.
    """
    if ref_aspect_stats:
        cqi_med = float(ref_aspect_stats["cqi_med"])
        target_scale = float(ref_aspect_stats["target_scale"])
        axis_params: Dict[str, Tuple[float, float]] = ref_aspect_stats["axis_params"]
    else:
        cqi_vals = [float(it.get(cqi_field) or it.get("mal_score") or 7.5) for it in items]
        if len(cqi_vals) < 5:
            return items

        cqi_med = statistics.median(cqi_vals)
        cqi_std = max(0.15, statistics.stdev(cqi_vals))
        target_scale = max(0.32, min(0.55, 1.35 * cqi_std))

        pooled = [
            float(it["aspects"][axis])
            for it in items
            if isinstance(it.get("aspects"), dict)
            for axis in ASPECT_KEYS
            if it["aspects"].get(axis) is not None
        ]
        if len(pooled) < 5:
            return items
        pool_med = statistics.median(pooled)
        pool_mad = max(0.08, statistics.median([abs(v - pool_med) for v in pooled]))

        axis_params = {}
        for axis in ASPECT_KEYS:
            vals = [
                float(it["aspects"][axis])
                for it in items
                if isinstance(it.get("aspects"), dict) and it["aspects"].get(axis) is not None
            ]
            if len(vals) >= 8:
                med_k = statistics.median(vals)
                mad_k = max(0.08, statistics.median([abs(v - med_k) for v in vals]))
                axis_params[axis] = (med_k, 1.4826 * mad_k)
            else:
                axis_params[axis] = (pool_med, 1.4826 * pool_mad)

    for it in items:
        asp = it.get("aspects")
        if not isinstance(asp, dict):
            continue
        for axis in ASPECT_KEYS:
            if asp.get(axis) is not None and axis in axis_params:
                med_k, scale_k = axis_params[axis]
                z_k = (float(asp[axis]) - med_k) / max(0.12, scale_k)
                # Center slightly below ceiling so authentic peaks reach 9.2..9.6 cleanly
                cal = cqi_med + target_scale * math.tanh(z_k / 2.4) * 2.4
                asp[axis] = round(regularize_aspect_ceiling(max(1.0, min(9.85, cal))), 2)
        it["aspect_score"] = calculate_aspect_score(asp)
    return items


def analyze_aspect_breakdown(
    reviews: List[Dict[str, Any]],
    base_score: float = 7.5,
    min_mentions: int = 5,
) -> Dict[str, Any]:
    review_texts = []
    review_ratings = []
    for r in reviews:
        txt = r.get("text") or r.get("body") or r.get("text_ru") or ""
        if txt:
            review_texts.append(txt)
            rt = r.get("score") if r.get("score") is not None else r.get("rating")
            review_ratings.append(float(rt) if rt is not None else None)

    prof = extract_aspect_profile_honest(
        review_texts, base_score=base_score, min_mentions=min_mentions, review_ratings=review_ratings
    )
    aspects = prof["aspects"]
    valid_pairs = [(k, v) for k, v in aspects.items() if v is not None]
    composite = calculate_aspect_score(aspects)

    if valid_pairs:
        sorted_axes = sorted(valid_pairs, key=lambda x: x[1], reverse=True)
        s_ax, s_sc = sorted_axes[0]
        w_ax, w_sc = sorted_axes[-1]
    else:
        s_ax, s_sc = "plot", None
        w_ax, w_sc = "pacing", None

    return {
        "aspects": aspects,
        "mentions": prof["mentions"],
        "confidence": prof["confidence"],
        "aspect_composite": composite,
        "primary_strength": {
            "axis": s_ax,
            "label": ASPECT_LABELS_RU.get(s_ax, s_ax),
            "score": s_sc,
        },
        "primary_weakness": {
            "axis": w_ax,
            "label": ASPECT_LABELS_RU.get(w_ax, w_ax),
            "score": w_sc,
        },
    }
