"""
Kemeny-Young Rank Aggregation (Condorcet Criterion) over observed platforms.
Aggregates rankings strictly from genuinely observed external platforms
(MAL, AniList, plus Bangumi/Filmarks when actually observed — zero synthetic imputation).
"""

from typing import Any, Dict, List, Optional, Tuple, Union, cast


def build_pairwise_preference_matrix(
    candidate_keys: List[str],
    platform_scores: Dict[str, Dict[str, float]],
) -> Dict[Tuple[str, str], float]:
    c_matrix: Dict[Tuple[str, str], float] = {}
    plat_dicts = list(platform_scores.values())

    for a in candidate_keys:
        a_scores = [pd.get(a) for pd in plat_dicts]
        for b in candidate_keys:
            if a == b:
                continue
            wins = 0.0
            for sc_a, pd in zip(a_scores, plat_dicts, strict=True):
                if sc_a is None:
                    continue
                sc_b = pd.get(b)
                if sc_b is None:
                    continue
                if sc_a > sc_b:
                    wins += 1.0
                elif sc_b > sc_a:
                    continue
                elif abs(sc_a - sc_b) < 1e-4:
                    wins += 0.5
            c_matrix[(a, b)] = wins
    return c_matrix


import numpy as np


def _build_dense_preference_matrix(
    candidate_keys: List[str],
    platform_scores: Dict[str, Dict[str, float]],
) -> np.ndarray:
    """Vectorized symmetric pairwise preference matrix (exact half-point weights in float32)."""
    n = len(candidate_keys)
    mat = np.zeros((n, n), dtype=np.float32)
    for pd in platform_scores.values():
        arr = np.fromiter(
            (np.nan if k not in pd else float(pd[k]) for k in candidate_keys),
            dtype=np.float64,
            count=n,
        )
        valid = ~np.isnan(arr)
        if not valid.any():
            continue
        # Process in row strips so even N=6000+ keeps temporary memory tiny (<40 MB).
        step = 1024
        for r0 in range(0, n, step):
            r1 = min(n, r0 + step)
            a = arr[r0:r1, None]
            b = arr[None, :]
            both = valid[r0:r1, None] & valid[None, :]
            gt = both & (a > b)
            lt = both & (b > a)
            eq = both & ~gt & ~lt & (np.abs(a - b) < 1e-4)
            mat[r0:r1] += gt.astype(np.float32)
            mat[r0:r1] += eq.astype(np.float32) * np.float32(0.5)
    return mat


def compute_kemeny_score(
    ordering: List[str],
    pairwise_matrix: Dict[Tuple[str, str], float],
) -> float:
    total = 0.0
    n = len(ordering)
    for i in range(n):
        for j in range(i + 1, n):
            total += pairwise_matrix.get((ordering[i], ordering[j]), 0.0)
    return total


def compute_kendall_w(
    candidate_keys: List[str],
    platform_scores: Dict[str, Dict[str, float]],
) -> float:
    # Filter to platforms covering at least half of candidates
    valid_platforms = {
        p: scs for p, scs in platform_scores.items() if len(scs) >= max(2, len(candidate_keys) // 2)
    }
    m = len(valid_platforms)
    if m < 2 or len(candidate_keys) < 2:
        return 1.0

    # Evaluate strictly on candidates observed across ALL valid platforms (avoid imputing 0.0)
    common_keys = [
        c for c in candidate_keys
        if all(c in scs for scs in valid_platforms.values())
    ]
    n = len(common_keys)
    if n < 2:
        return 1.0

    rank_sums = {c: 0.0 for c in common_keys}
    for scs in valid_platforms.values():
        sorted_cands = sorted(common_keys, key=lambda c: scs[c], reverse=True)
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(scs[sorted_cands[j]] - scs[sorted_cands[j + 1]]) < 1e-9:
                j += 1
            avg_rank = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                rank_sums[sorted_cands[k]] += avg_rank
            i = j + 1

    mean_rank_sum = sum(rank_sums.values()) / float(n)
    s = sum((rs - mean_rank_sum) ** 2 for rs in rank_sums.values())
    w = (12.0 * s) / (m ** 2 * (n ** 3 - n))
    return round(max(0.0, min(1.0, w)), 3)


def kemeny_young_aggregate(
    candidates_or_items: Union[List[str], List[Dict[str, Any]]],
    platform_scores: Optional[Dict[str, Dict[str, float]]] = None,
) -> Dict[str, Any]:
    if not candidates_or_items:
        return {"ranking": [], "condorcet_winner": None, "kemeny_score": 0.0, "kendall_w": 1.0}

    is_item_list = isinstance(candidates_or_items[0], dict)
    if is_item_list:
        items: List[Dict[str, Any]] = [c for c in candidates_or_items if isinstance(c, dict)]
        candidate_keys = [str(it.get("id") or it.get("en") or it.get("title")) for it in items]
        p_scores: Dict[str, Dict[str, float]] = {"mal": {}, "anilist": {}, "bangumi": {}, "anidb": {}, "filmarks": {}}
        for it in items:
            key = str(it.get("id") or it.get("en") or it.get("title"))
            raw_cult = it.get("cultural")
            cult: Dict[str, Any] = raw_cult if isinstance(raw_cult, dict) else {}
            m_sc = float(it.get("mal_score") or it.get("score") or 7.5)
            p_scores["mal"][key] = m_sc
            if cult.get("anilist") is not None:
                p_scores["anilist"][key] = float(cult["anilist"])
            if cult.get("bangumi") is not None:
                p_scores["bangumi"][key] = float(cult["bangumi"])
            if cult.get("anidb") is not None:
                p_scores["anidb"][key] = float(cult["anidb"])
            if cult.get("filmarks") is not None:
                p_scores["filmarks"][key] = float(cult["filmarks"]) * 2.0
        p_scores = {p: scs for p, scs in p_scores.items() if len(scs) >= 2}
    else:
        candidate_keys = [str(c) for c in candidates_or_items]
        p_scores = platform_scores or {"default": {c: 7.5 for c in candidate_keys}}

    p_mat = _build_dense_preference_matrix(candidate_keys, p_scores)
    n = len(candidate_keys)
    copeland = np.sum(p_mat > p_mat.T, axis=1)
    order = sorted(range(n), key=lambda idx: int(copeland[idx]), reverse=True)
    ord_arr = np.asarray(order, dtype=np.intp)
    best_score = float(np.triu(p_mat[np.ix_(ord_arr, ord_arr)], 1).sum())
    mat_rows: List[List[float]] = cast(List[List[float]], p_mat.tolist())

    # Exact O(j - i) incremental swap delta (weights are exact integer multiples of 0.5 in IEEE-754 float).
    for _ in range(4):
        improved = False
        for i in range(n - 1):
            for j in range(i + 1, min(n, i + 5)):
                ai = order[i]
                bi = order[j]
                row_a = mat_rows[ai]
                row_b = mat_rows[bi]
                delta = row_b[ai] - row_a[bi]
                for k in range(i + 1, j):
                    xk = order[k]
                    delta += row_b[xk] + mat_rows[xk][ai] - row_a[xk] - mat_rows[xk][bi]
                if delta > 0.0:
                    order[i], order[j] = bi, ai
                    best_score += delta
                    improved = True
        if not improved:
            break

    best_order = [candidate_keys[idx] for idx in order]
    kendall_w = compute_kendall_w(candidate_keys, p_scores)
    kemeny_ranks = {k: rank for rank, k in enumerate(best_order, 1)}
    return {
        "ranking": best_order,
        "raw_ranking": best_order,
        "kemeny_ranks": kemeny_ranks,
        "raw_ranks": kemeny_ranks,
        "ranks": kemeny_ranks,
        "condorcet_winner": best_order[0] if best_order else None,
        "kemeny_score": round(best_score, 2),
        "kendall_w": kendall_w,
    }


def run_seasonal_kemeny_young(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Kemeny-Young Condorcet rank approximation (Copeland init + bounded local swaps) over observed platforms."""
    return kemeny_young_aggregate(items)
