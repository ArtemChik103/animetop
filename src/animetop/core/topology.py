"""
Topological Season Map & Dimensionality Reduction (UMAP / MDS / Latent Space).
Projects high-dimensional multi-axis anime feature spaces into 2D and 3D
topological coordinates and clusters titles into qualitative archetypes:
1. Cult Auteur Classics (Культовые авторские шедевры)
2. Hype Blockbusters (Мейнстрим-блокбастеры)
3. Emotional Hidden Gems (Нишевые самородки)
4. Polarized Battlegrounds (Поляризованные тайтлы)
5. Evergreen Comfort (Уютная стабильная классика)
"""

import math
from typing import Any, Dict, List

ARCHETYPE_CLUSTERS = [
    {
        "id": "auteur_classics",
        "name": "Культовые авторские шедевры 🌟",
        "color": "#8b5cf6",  # purple
        "description": "Высочайший CQI, признанный режиссерский почерк, глубокие аспекты сюжета."
    },
    {
        "id": "hype_blockbusters",
        "name": "Мейнстрим-блокбастеры 🔥",
        "color": "#f97316",  # orange
        "description": "Массовая аудитория, зрелищный визуал, высокий рейтинг и мощный хайп."
    },
    {
        "id": "hidden_gems",
        "name": "Нишевые самородки (Gems) 💎",
        "color": "#10b981",  # emerald
        "description": "Низкое число участников, исключительное одобрение (approval > 90%), преданная фанбаза."
    },
    {
        "id": "polarized_battleground",
        "name": "Поляризованные тайтлы ⚔️",
        "color": "#ef4444",  # red
        "description": "Высокая сигма (>1.5), фандомные споры, бимодальное распределение 10 и 1."
    },
    {
        "id": "evergreen_comfort",
        "name": "Уютная стабильная классика 🍃",
        "color": "#06b6d4",  # cyan
        "description": "Минимальный темпоральный дрейф, ровные эпизоды, высокий показатель timelessness."
    }
]


def extract_feature_vector(item: Dict[str, Any]) -> List[float]:
    """
    Extracts a standardized 12-dimensional numerical vector for topological embedding.
    """
    cqi = float(item.get("cqi", 7.50))
    mal = float(item.get("mal_score") or item.get("score", 7.50))
    rev = float(item.get("rev_score", mal))
    drop_rate = float(item.get("retention", {}).get("drop_rate", 10.0)) / 100.0
    cri = float(item.get("cultural", {}).get("cri", 1.0))
    sigma = float(item.get("cross_sigma", 1.20))

    aspects = item.get("aspects", {})
    a_story = float(aspects.get("plot") if aspects.get("plot") is not None else (aspects.get("story") if aspects.get("story") is not None else cqi))
    a_anim = float(aspects.get("animation") if aspects.get("animation") is not None else cqi)
    a_sound = float(aspects.get("sound") if aspects.get("sound") is not None else cqi)
    a_char = float(aspects.get("characters") if aspects.get("characters") is not None else cqi)

    members = float(item.get("members", 50000))
    log_members = math.log10(max(1000.0, members))

    crash_penalty = float(item.get("episodic", {}).get("crash_penalty", 0.0))

    return [
        (cqi - 7.50) / 1.0,
        (mal - 7.50) / 1.0,
        (rev - 7.50) / 1.0,
        drop_rate * 2.0,
        (cri - 1.0) * 2.0,
        (sigma - 1.20) / 0.50,
        (a_story - 7.50) / 1.0,
        (a_anim - 7.50) / 1.0,
        (a_sound - 7.50) / 1.0,
        (a_char - 7.50) / 1.0,
        (log_members - 5.0) / 0.80,
        crash_penalty * 3.0
    ]


def compute_euclidean_distance(v1: List[float], v2: List[float]) -> float:
    """Computes Euclidean distance between two vectors."""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2, strict=False)))


def compute_mds_projection(
    vectors: List[List[float]],
    n_components: int = 3,
    max_iter: int = 60
) -> List[List[float]]:
    """
    Classical Multidimensional Scaling (MDS) implementation.
    Projects high-dimensional distance matrix into n_components coordinates.
    """
    n = len(vectors)
    if n == 0:
        return []
    if n == 1:
        return [[0.0] * n_components]

    # Pairwise distance matrix D
    d_sq = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            dist = compute_euclidean_distance(vectors[i], vectors[j])
            sq = dist * dist
            d_sq[i][j] = sq
            d_sq[j][i] = sq

    # Double centering B = -0.5 * H * D^2 * H
    # B_ij = -0.5 * (d_sq[i][j] - mean(row_i) - mean(col_j) + mean(all))
    row_means = [sum(row) / n for row in d_sq]
    total_mean = sum(row_means) / n

    b_mat = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            b_mat[i][j] = -0.5 * (d_sq[i][j] - row_means[i] - row_means[j] + total_mean)

    # Exact classical MDS via numpy symmetric eigendecomposition (fast & accurate vs Python power iteration)
    try:
        import numpy as np

        b_np = np.asarray(b_mat, dtype=np.float64)
        eigvals, eigvecs = np.linalg.eigh(b_np)
        order = np.argsort(eigvals)[::-1]
        coordinates: List[List[float]] = [[0.0] * n_components for _ in range(n)]
        for comp in range(n_components):
            if comp < len(order) and eigvals[order[comp]] > 1e-12:
                scale = float(math.sqrt(float(eigvals[order[comp]])))
                vec = eigvecs[:, order[comp]]
                for i in range(n):
                    coordinates[i][comp] = float(vec[i]) * scale
        return coordinates
    except Exception:
        pass

    # Fallback power iteration with Hotelling deflation
    coordinates = [[0.0] * n_components for _ in range(n)]
    cur_b = [row[:] for row in b_mat]

    for comp in range(n_components):
        v = [math.sin(float(i + 1) * (comp + 1)) for i in range(n)]
        norm = math.sqrt(sum(x * x for x in v))
        v = [x / norm for x in v]

        lambda_val = 0.0
        for _ in range(max_iter):
            v_next = [sum(cur_b[i][j] * v[j] for j in range(n)) for i in range(n)]
            norm_next = math.sqrt(sum(x * x for x in v_next))
            if norm_next < 1e-9:
                break
            v = [x / norm_next for x in v_next]
            bv = [sum(cur_b[i][j] * v[j] for j in range(n)) for i in range(n)]
            lambda_val = sum(v[i] * bv[i] for i in range(n))

        if lambda_val > 0.0:
            scale = math.sqrt(lambda_val)
            for i in range(n):
                coordinates[i][comp] = v[i] * scale
            for i in range(n):
                for j in range(n):
                    cur_b[i][j] -= lambda_val * v[i] * v[j]

    return coordinates


def classify_title_archetype(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Classifies an anime into one of 5 canonical archetypes based on its metrics.
    """
    cqi = float(item.get("cqi", 7.50))
    members = float(item.get("members", 50000))
    is_gem = bool(item.get("is_hidden_gem", False) or item.get("gem_bonus", 0.0) >= 0.03)
    sigma = float(item.get("cross_sigma", 1.20))
    is_bombed = bool(item.get("bimodality", {}).get("review_bombing", False))

    if is_bombed or sigma >= 1.65:
        return ARCHETYPE_CLUSTERS[3]  # Polarized Battleground
    if is_gem or (members <= 60000 and float(item.get("approval", 0)) >= 88.0):
        return ARCHETYPE_CLUSTERS[2]  # Hidden Gems
    if cqi >= 8.65:
        return ARCHETYPE_CLUSTERS[0]  # Auteur Classics
    if members >= 140000:
        return ARCHETYPE_CLUSTERS[1]  # Hype Blockbusters
    return ARCHETYPE_CLUSTERS[4]      # Evergreen Comfort


def compute_season_topological_map(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generates the complete 2D and 3D topological map for a season's titles.
    Maps items onto a normalized [-80, 80] canvas with cluster groupings.
    """
    if not items:
        return {"nodes": [], "clusters": ARCHETYPE_CLUSTERS}

    vectors = [extract_feature_vector(it) for it in items]
    coords_3d = compute_mds_projection(vectors, n_components=3)

    # Normalize uniformly using max spread across axes to preserve Euclidean MDS aspect ratios
    n = len(items)
    comp_mins = [min(coords_3d[i][c] for i in range(n)) for c in range(3)]
    comp_maxs = [max(coords_3d[i][c] for i in range(n)) for c in range(3)]
    comp_mids = [0.5 * (comp_mins[c] + comp_maxs[c]) for c in range(3)]
    max_spread = max(1e-5, max(comp_maxs[c] - comp_mins[c] for c in range(3)))
    for comp in range(3):
        for i in range(n):
            normalized = ((coords_3d[i][comp] - comp_mids[comp]) / max_spread) * 160.0
            coords_3d[i][comp] = round(normalized, 2)

    nodes = []
    for idx, it in enumerate(items):
        archetype = classify_title_archetype(it)
        node_info = {
            "id": str(it.get("id") or idx),
            "rank": it.get("rank", idx + 1),
            "title": it.get("en") or it.get("title", f"Title {idx+1}"),
            "title_ru": it.get("title_ru") or it.get("ru", ""),
            "cqi": float(it.get("cqi", 7.50)),
            "mal_score": float(it.get("mal_score") or it.get("score", 7.50)),
            "studio": it.get("studio", "Unknown"),
            "image": it.get("image", ""),
            "cluster_id": archetype["id"],
            "cluster_name": archetype["name"],
            "cluster_color": archetype["color"],
            "x": coords_3d[idx][0],
            "y": coords_3d[idx][1],
            "z": coords_3d[idx][2]
        }
        nodes.append(node_info)

    return {
        "nodes": nodes,
        "clusters": ARCHETYPE_CLUSTERS
    }
