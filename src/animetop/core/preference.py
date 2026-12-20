"""
Layer 5: Active Bayesian Preference Elicitation & Recommendation Engine for CQI 3.0.
Implements:
1. Bradley-Terry Pairwise Preference Learning across 5 fundamental axes
2. Active Query Selection (Entropy Minimization / Max Information Gain)
3. Personalized CQI Ranking & Custom Re-ranking
4. Personalized Niche Recommendation Generator
"""

import math
from typing import Any, Dict, List, Optional, Tuple

ASPECT_KEYS = ["plot", "animation", "sound", "characters", "pacing"]

DEFAULT_WEIGHTS = {
    "plot": 0.20,
    "animation": 0.20,
    "sound": 0.20,
    "characters": 0.20,
    "pacing": 0.20,
}

ASPECT_LABELS_RU = {
    "plot": "Сюжет и драматургия",
    "animation": "Сакуга и анимация",
    "sound": "Звуковой дизайн и OST",
    "characters": "Глубина персонажей",
    "pacing": "Ритм и темп повествования",
}


class BayesianPreferenceLearner:
    """
    Learns user aspect weights w through active pairwise comparisons.
    Uses Bradley-Terry likelihood updates with Dirichlet/Exponential shrinkage.
    """

    def __init__(self, initial_weights: Optional[Dict[str, float]] = None, learning_rate: float = 0.35):
        self.weights = dict(initial_weights or DEFAULT_WEIGHTS)
        self.lr = learning_rate
        self.history: List[Dict[str, Any]] = []

    def update_from_aspect_preference(self, preferred_aspect: str, alternative_aspect: str) -> Dict[str, float]:
        """
        Updates weights based on direct aspect comparison (e.g. 'I value Plot over Animation').
        """
        if preferred_aspect not in self.weights or alternative_aspect not in self.weights:
            return dict(self.weights)

        # Multiplicative update
        self.weights[preferred_aspect] *= math.exp(self.lr)
        self.weights[alternative_aspect] *= math.exp(-self.lr * 0.7)

        self._normalize()
        self.history.append({
            "type": "aspect_pair",
            "winner": preferred_aspect,
            "loser": alternative_aspect,
            "weights": dict(self.weights)
        })
        return dict(self.weights)

    def update_from_title_choice(
        self,
        winner_aspects: Dict[str, float],
        loser_aspects: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Updates weights when user chooses Title A over Title B:
            Delta_k = x_{A, k} - x_{B, k}
            w_k <- w_k * exp(lr * Delta_k)
        """
        for k in ASPECT_KEYS:
            diff = float(winner_aspects.get(k, 8.0)) - float(loser_aspects.get(k, 8.0))
            # Bound difference step
            bounded_diff = max(-2.5, min(2.5, diff))
            self.weights[k] *= math.exp(self.lr * 0.4 * bounded_diff)

        self._normalize()
        self.history.append({
            "type": "title_pair",
            "winner_aspects": winner_aspects,
            "loser_aspects": loser_aspects,
            "weights": dict(self.weights)
        })
        return dict(self.weights)

    def select_next_active_query(
        self,
        candidate_pairs: Optional[List[Tuple[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Selects the most informative next comparison pair (closest to 50/50 probability,
        maximizing entropy and information gain).
        """
        if candidate_pairs is None:
            pairs = []
            for i in range(len(ASPECT_KEYS)):
                for j in range(i + 1, len(ASPECT_KEYS)):
                    pairs.append((ASPECT_KEYS[i], ASPECT_KEYS[j]))
        else:
            pairs = candidate_pairs

        best_pair = pairs[0]
        max_uncertainty = -1.0

        for a, b in pairs:
            # Probability user prefers A over B given current weights:
            # P(A > B) = w_A / (w_A + w_B)
            p = self.weights[a] / max(1e-5, (self.weights[a] + self.weights[b]))
            # Binary entropy: -p log p - (1-p) log (1-p)
            entropy = -p * math.log2(max(1e-6, p)) - (1 - p) * math.log2(max(1e-6, 1 - p))

            # Prioritize pairs with high entropy and not recently asked
            recently_asked = any(
                h.get("winner") in (a, b) and h.get("loser") in (a, b)
                for h in self.history[-3:]
            )
            score = entropy * (0.6 if recently_asked else 1.0)

            if score > max_uncertainty:
                max_uncertainty = score
                best_pair = (a, b)

        a, b = best_pair
        return {
            "aspect_a": a,
            "aspect_b": b,
            "label_a": ASPECT_LABELS_RU.get(a, a),
            "label_b": ASPECT_LABELS_RU.get(b, b),
            "uncertainty": round(max_uncertainty, 3)
        }

    def _normalize(self) -> None:
        total = sum(self.weights.values())
        if total <= 0:
            self.weights = dict(DEFAULT_WEIGHTS)
        else:
            self.weights = {k: round(v / total, 4) for k, v in self.weights.items()}


KNOWN_TROPES: Dict[str, str] = {
    "isekai_cheat": "Исекай с читерскими способностями и окном статуса",
    "harem_fanservice": "Гарем и этти-фансервис штампы",
    "magic_school": "Магическая академия и турнирная арка",
    "edgy_grimdark": "Чрезмерная жестокость ради шок-контента",
    "dense_protagonist": "Непробиваемо наивный главный герой",
}


def calculate_personalized_cqi(
    item: Dict[str, Any],
    weights: Dict[str, float],
    trope_penalties: Optional[Dict[str, float]] = None
) -> float:
    """
    Calculates personalized CQI score for an individual title based on custom aspect weights
    and optional trope fatigue penalties:
        CQI_personalized = 0.55 * CQI_base + 0.45 * Aspect_user - sum(Trope_penalty)
    """
    tot = sum(weights.values())
    norm_w = {k: weights.get(k, 0.20) / tot if tot > 0 else 0.20 for k in ASPECT_KEYS}

    aspects = item.get("aspects") or item.get("aspect_scores") or {}
    base_cqi = float(item.get("cqi") or item.get("score") or 7.50)
    aspect_score = sum(
        norm_w[k] * (float(aspects[k]) if aspects.get(k) is not None else base_cqi)
        for k in ASPECT_KEYS
    )

    pers_score = 0.55 * base_cqi + 0.45 * aspect_score

    if trope_penalties:
        title_tropes = item.get("tropes", [])
        if isinstance(title_tropes, list):
            for t_key in title_tropes:
                if t_key in trope_penalties:
                    pers_score -= float(trope_penalties[t_key])

    return round(max(1.0, min(10.0, pers_score)), 3)


def compute_personalized_cqi(
    anime_items: List[Dict[str, Any]],
    weights: Dict[str, float],
    trope_penalties: Optional[Dict[str, float]] = None
) -> List[Dict[str, Any]]:

    """
    Ranks anime items based on user's custom aspect weights and optional trope fatigue penalties:
        CQI_personalized = 0.55 * CQI_base + 0.45 * Aspect_user - sum(Trope_penalty)
    Maintains anchor to robust base quality while reflecting personal tastes.
    """
    norm_w = {}
    tot = sum(weights.values())
    for k in ASPECT_KEYS:
        norm_w[k] = weights.get(k, 0.20) / tot if tot > 0 else 0.20

    active_trope_penalties = trope_penalties or {}

    ranked = []
    for item in anime_items:
        aspects = item.get("aspects", {})
        base_cqi = float(item.get("cqi", 8.0))
        aspect_score = sum(
            norm_w[k] * (float(aspects[k]) if aspects.get(k) is not None else base_cqi)
            for k in ASPECT_KEYS
        )

        # Personalized blend: 55% base cqi, 45% personalized aspect score
        personalized_score = 0.55 * base_cqi + 0.45 * aspect_score

        # Apply Trope Fatigue Penalty if title has matching tropes
        title_tropes = item.get("tropes", [])
        total_trope_penalty = 0.0
        applied_tropes = []

        if isinstance(title_tropes, list):
            for t_key in title_tropes:
                if t_key in active_trope_penalties:
                    pen = float(active_trope_penalties[t_key])
                    total_trope_penalty += pen
                    applied_tropes.append(t_key)

        personalized_score = max(1.0, personalized_score - total_trope_penalty)
        personalized_score = round(personalized_score, 3)
        personal_delta = round(personalized_score - base_cqi, 3)

        new_item = dict(item)
        new_item["personalized_score"] = personalized_score
        new_item["personal_delta"] = personal_delta
        new_item["trope_penalty_applied"] = round(total_trope_penalty, 3)
        new_item["applied_trope_filters"] = applied_tropes
        ranked.append(new_item)

    ranked.sort(key=lambda x: (x["personalized_score"], x.get("cqi_lcb", 0.0)), reverse=True)

    for idx, it in enumerate(ranked, 1):
        it["personal_rank"] = idx
        it["rank_diff"] = it.get("rank", idx) - idx

    return ranked


def generate_personalized_recommendations(
    ranked_items: List[Dict[str, Any]],
    weights: Dict[str, float],
    top_n: int = 3
) -> List[Dict[str, Any]]:
    """
    Identifies top recommendations specifically suited to user preferences,
    especially hidden gems that rise significantly under user weighting.
    """
    # Find top weight aspect
    dominant_aspect = max(weights.items(), key=lambda x: x[1])[0]
    dominant_label = ASPECT_LABELS_RU.get(dominant_aspect, dominant_aspect)

    gems_elevated = [it for it in ranked_items if it.get("rank_diff", 0) >= 3 or it.get("is_hidden_gem")]
    candidates = gems_elevated if len(gems_elevated) >= top_n else ranked_items[:top_n * 2]

    recommendations = []
    for it in candidates[:top_n]:
        asp_val = it.get("aspects", {}).get(dominant_aspect, 8.0)
        recommendations.append({
            "id": it.get("id"),
            "title": it.get("en"),
            "personalized_score": it.get("personalized_score"),
            "base_cqi": it.get("cqi"),
            "rank": it.get("personal_rank"),
            "original_rank": it.get("rank"),
            "reason": f"Исключительный показатель по критерию «{dominant_label}» ({asp_val}/10)"
        })

    return recommendations


def compute_serendipity_recommendations(
    ranked_items: List[Dict[str, Any]],
    weights: Dict[str, float],
    top_n: int = 3,
    exploration_factor: float = 0.35
) -> List[Dict[str, Any]]:
    """
    Serendipity / Exploration Engine (Upper Confidence Bound on 95% HDI).
    Surfaces niche, auteur, or overlooked masterpieces with high personal match and high upside potential:
        Score_serendipity = CQI_pers + kappa * HDI_width * (1.0 - PopularityRank / N)
    """
    if not ranked_items:
        return []

    n_total = len(ranked_items)
    scored_candidates = []

    for it in ranked_items:
        cqi_p = float(it.get("personalized_score", it.get("cqi", 7.5)))
        orig_rank = int(it.get("rank", it.get("personal_rank", 25)))

        # Uncertainty from HDI if available
        hdi = it.get("hdi_95", [cqi_p - 0.5, cqi_p + 0.5])
        hdi_width = max(0.2, float(hdi[1]) - float(hdi[0])) if isinstance(hdi, (list, tuple)) and len(hdi) >= 2 else 0.8

        # Niche booster: higher for non-top-10 items
        niche_boost = max(0.10, 1.0 - (orig_rank / float(n_total + 1)))

        serendipity_score = cqi_p + exploration_factor * hdi_width * niche_boost

        # Boost if auteur or hidden gem
        if it.get("is_hidden_gem") or it.get("gem_bonus", 0) > 0:
            serendipity_score += 0.25

        scored_candidates.append({
            "id": it.get("id"),
            "title": it.get("en"),
            "personalized_score": cqi_p,
            "serendipity_score": round(serendipity_score, 3),
            "original_rank": orig_rank,
            "hdi_width": round(hdi_width, 2),
            "reason": (
                "Высокий авторский потенциал в нишевом сегменте (скрытое сокровище) 💎"
                if it.get("is_hidden_gem")
                else "Высокая вероятность неожиданного эстетического резонанса 🔮"
            )
        })

    # Sort by serendipity score
    scored_candidates.sort(key=lambda x: float(x.get("serendipity_score") or 0.0), reverse=True)
    return scored_candidates[:top_n]


# ============================================================================
# Determinantal Point Processes (DPP) Diversity Engine
# ============================================================================

def _aspect_cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Computes cosine similarity between two aspect rating vectors."""
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a < 1e-6 or norm_b < 1e-6:
        return 0.50
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def dpp_greedy_map_inference(
    qualities: List[float],
    similarity_matrix: List[List[float]],
    k: int
) -> List[int]:
    """
    Fast Greedy MAP inference for Determinantal Point Processes (Chen et al., 2018).
    Selects subset of size k maximizing log det(L_Y) in O(k^2 * N) time via incremental
    Cholesky factor updates:
        L_ij = q_i * q_j * S_ij
    """
    n = len(qualities)
    if n == 0 or k <= 0:
        return []
    k = min(k, n)

    # Initialize Cholesky columns c_i and squared conditional distances d_i^2 = L_ii = q_i^2
    c_vectors: List[List[float]] = [[] for _ in range(n)]
    d_squared: List[float] = [max(1e-6, q * q) for q in qualities]

    selected_indices: List[int] = []

    for _ in range(k):
        # Pick item with maximum conditional variance d_j^2
        best_j = -1
        best_d2 = -1.0
        for i in range(n):
            if i not in selected_indices and d_squared[i] > best_d2:
                best_d2 = d_squared[i]
                best_j = i

        if best_j == -1 or best_d2 <= 1e-8:
            break

        selected_indices.append(best_j)
        d_j = math.sqrt(best_d2)

        # Update Cholesky vectors for remaining items
        for i in range(n):
            if i not in selected_indices:
                # Kernel element L_ij = q_i * q_j * S_ij
                l_ij = qualities[i] * qualities[best_j] * similarity_matrix[i][best_j]
                inner_prod = sum(c_vectors[i][m] * c_vectors[best_j][m] for m in range(len(c_vectors[best_j])))
                e_i = (l_ij - inner_prod) / d_j
                c_vectors[i].append(e_i)
                d_squared[i] = max(0.0, d_squared[i] - e_i * e_i)

    return selected_indices


def dpp_diverse_recommendation(
    anime_list: List[Dict[str, Any]],
    user_weights: Optional[Dict[str, float]] = None,
    top_k: int = 5,
    diversity_tradeoff: float = 0.50
) -> List[Dict[str, Any]]:
    """
    Selects a top-k recommendation set balancing high personal quality and maximum diversity
    via Determinantal Point Processes (DPP):
    Prevents "filter bubbles" where all recommendations belong to the same narrow archetype.
    """
    if not anime_list:
        return []

    weights = user_weights or DEFAULT_WEIGHTS
    candidates: List[Dict[str, Any]] = []

    # 1. Compute personal scores and extract 5D aspect vectors
    for it in anime_list:
        pers_score = calculate_personalized_cqi(it, weights)
        aspects_dict = it.get("aspects") or it.get("aspect_scores") or {}
        fallback_sc = float(it.get("cqi") or 7.5)
        vec = [float(aspects_dict[dim]) if aspects_dict.get(dim) is not None else fallback_sc for dim in ASPECT_KEYS]
        candidates.append({
            "item": it,
            "pers_score": pers_score,
            "vector": vec,
            "genre": it.get("primary_genre") or (it.get("genres", ["Anime"])[0] if it.get("genres") else "Anime")
        })

    n = len(candidates)
    # Exponentiate quality score for DPP quality factor q_i = exp(score / 2.5)
    qualities = [math.exp(c["pers_score"] / 2.5) for c in candidates]

    # 2. Build pairwise similarity matrix (PSD-safe multiplicative blend; higher diversity_tradeoff -> stronger repulsion)
    similarity_matrix = [[1.0] * n for _ in range(n)]
    genre_factor = 0.85 if diversity_tradeoff > 0 else 1.0
    exp_p = max(0.25, min(4.0, 2.0 * float(diversity_tradeoff)))
    for i in range(n):
        for j in range(i + 1, n):
            # Base similarity on aspect profile
            sim = _aspect_cosine_similarity(candidates[i]["vector"], candidates[j]["vector"])
            # Downweight cross-genre similarity slightly (preserves PSD better than additive +0.15)
            if candidates[i]["genre"] != candidates[j]["genre"]:
                sim *= genre_factor
            # Higher diversity_tradeoff shrinks off-diagonal similarity^exp_p -> more diverse subset
            sim_dpp = max(0.0, min(1.0, sim)) ** exp_p
            similarity_matrix[i][j] = sim_dpp
            similarity_matrix[j][i] = sim_dpp

    # 3. Greedy MAP DPP Inference
    selected_idx = dpp_greedy_map_inference(qualities, similarity_matrix, k=top_k)

    results = []
    for rank_idx, idx in enumerate(selected_idx, 1):
        c = candidates[idx]
        item = dict(c["item"])
        item["dpp_rank"] = rank_idx
        item["personalized_score"] = c["pers_score"]
        item["diversity_cluster"] = c["genre"]
        results.append(item)

    return results




def extract_title_taste_features(item: Dict[str, Any]) -> List[float]:
    """
    Extracts 4D taste profile [slow_burn, sakuga_action, niche_auteur, emotional_catharsis]
    in [-1.0, 1.0] from grounded genres, audience size, and observed aspects.
    Used by TasteBanditQuiz in the frontend.
    """
    genres = set(item.get("genres") or [])
    aspects = item.get("aspects") or {}
    members = int(item.get("members") or 50000)

    slow_burn = 0.0
    if genres & {"Drama", "Mystery", "Psychological", "Slice of Life", "Historical"}:
        slow_burn += 0.6
    if genres & {"Action", "Sports"}:
        slow_burn -= 0.4
    if int(item.get("episodes_total") or 12) >= 24:
        slow_burn += 0.2

    sakuga = 0.0
    if genres & {"Action", "Adventure", "Fantasy", "Sci-Fi", "Mecha"}:
        sakuga += 0.5
    if aspects.get("animation") is not None and aspects.get("plot") is not None:
        sakuga += max(-0.4, min(0.4, (float(aspects["animation"]) - float(aspects["plot"])) * 0.5))

    niche = 0.5 if members < 150000 else (-0.4 if members > 800000 else 0.0)
    if item.get("is_hidden_gem"):
        niche = min(1.0, niche + 0.4)

    catharsis = 0.0
    if genres & {"Drama", "Romance", "Psychological", "Thriller"}:
        catharsis += 0.6
    elif genres & {"Comedy", "Slice of Life"}:
        catharsis -= 0.5

    return [
        round(max(-1.0, min(1.0, slow_burn)), 2),
        round(max(-1.0, min(1.0, sakuga)), 2),
        round(max(-1.0, min(1.0, niche)), 2),
        round(max(-1.0, min(1.0, catharsis)), 2),
    ]
