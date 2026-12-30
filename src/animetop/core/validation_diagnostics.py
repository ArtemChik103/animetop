"""
Curatorial lens metrics and structural funnel / retention diagnostics
extracted from `validation.py` (v1.51.0).
"""

import json
import os
from typing import Any, Callable, Dict, List

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def run_curatorial_lens_metrics(*, base_dir: str | None = None) -> Dict[str, Any]:
    """
    Measures how effectively the Curator preset advances its actual product objective
    on All-Time Top-250: connoisseur alignment (Bangumi/AniDB/Filmarks) & niche classic lift.
    """
    root = base_dir if base_dir is not None else _BASE_DIR
    at_path = os.path.join(root, "public", "data", "collections", "all_time_top100.json")
    if not os.path.exists(at_path):
        return {}
    with open(at_path, encoding="utf-8") as f:
        items = json.load(f)
    if not items:
        return {}

    def _top50_metrics(score_fn: Any) -> Dict[str, Any]:
        top50 = sorted(items, key=score_fn, reverse=True)[:50]
        niche_cnt = sum(
            1
            for x in top50
            if int((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0) < 400_000
        )
        bgm_vals = [float(x["cultural"]["bangumi"]) for x in top50 if (x.get("cultural") or {}).get("bangumi") is not None]
        adb_vals = [float(x["cultural"]["anidb"]) for x in top50 if (x.get("cultural") or {}).get("anidb") is not None]
        return {
            "niche_under_400k_in_top50": niche_cnt,
            "avg_bangumi": round(sum(bgm_vals) / max(1, len(bgm_vals)), 3) if bgm_vals else None,
            "avg_anidb": round(sum(adb_vals) / max(1, len(adb_vals)), 3) if adb_vals else None,
        }

    return {
        "mal_top50": _top50_metrics(lambda x: float(x.get("mal_score") or 0)),
        "hall_of_fame_top50": _top50_metrics(lambda x: float(((x.get("preset_scores") or {}).get("hall_of_fame") or {}).get("cqi_rank") or 0)),
        "curator_top50": _top50_metrics(lambda x: float(x.get("cqi_rank") or x.get("cqi") or 0)),
        "critics_top50": _top50_metrics(lambda x: float(((x.get("preset_scores") or {}).get("critics") or {}).get("cqi_rank") or 0)),
        "reviews_first_top50": _top50_metrics(lambda x: float(((x.get("preset_scores") or {}).get("reviews_first") or {}).get("cqi_rank") or 0)),
    }


def run_funnel_and_retention_validation(
    spearman_fn: Callable[[List[float], List[float]], float],
    *,
    base_dir: str | None = None,
) -> Dict[str, Any]:
    """
    Validates the two non-text structural modules across the full AniList cache:
    1. Franchise Funnel Attrition: compares mean sequel bias (score_seq - score_root)
       before and after applying B_seq across real PREQUEL chains.
    2. Smooth Retention Curve: measures Spearman correlation between excess retention
       (CR - CR_expected(eps)) vs quality rating across finished series.
    """
    from .cqi import expected_completion_baseline
    from .cultural import exact_anilist_score_from_cache
    from .franchise_dag import calculate_sequel_funnel_discount

    root = base_dir if base_dir is not None else _BASE_DIR
    al_path = os.path.join(root, "data", "anilist_metadata_cache.json")
    if not os.path.exists(al_path):
        return {}
    with open(al_path, encoding="utf-8") as f:
        cache = json.load(f)

    raw_gaps: List[float] = []
    adj_gaps_hof: List[float] = []
    adj_gaps_cur: List[float] = []
    high_raw_gaps: List[float] = []
    high_adj_gaps_hof: List[float] = []
    high_adj_gaps_cur: List[float] = []
    for key, entry in cache.items():
        if not key.isdigit() or not isinstance(entry, dict):
            continue
        cur_sc = exact_anilist_score_from_cache(entry)
        cur_pop = int(entry.get("popularity") or 0)
        if not cur_sc or cur_pop < 5000:
            continue
        q = [
            str(r.get("id"))
            for r in (entry.get("relations") or [])
            if isinstance(r, dict) and r.get("relationType") in ("PREQUEL", "PARENT") and r.get("id")
        ]
        if not q:
            continue
        seen = {key}
        anc = []
        while q:
            cid = q.pop(0)
            if cid in seen:
                continue
            seen.add(cid)
            node = cache.get(cid)
            if not isinstance(node, dict):
                continue
            anc.append(node)
            for r in (node.get("relations") or []):
                if isinstance(r, dict) and r.get("relationType") in ("PREQUEL", "PARENT") and r.get("id"):
                    q.append(str(r["id"]))
        if not anc:
            continue
        best_root = max(anc, key=lambda a: int(a.get("popularity") or 0))
        root_pop = int(best_root.get("popularity") or 0)
        root_sc = exact_anilist_score_from_cache(best_root)
        if root_sc and root_pop > cur_pop:
            disc_hof, _ = calculate_sequel_funnel_discount(
                cur_pop, root_pop, alpha=0.18, is_sequel=True, max_discount=0.35, deadzone_ratio=1.0
            )
            disc_cur, _ = calculate_sequel_funnel_discount(
                cur_pop, root_pop, alpha=0.10, is_sequel=True, max_discount=0.14, deadzone_ratio=0.70
            )
            gap = cur_sc - root_sc
            raw_gaps.append(gap)
            adj_gaps_hof.append(gap - disc_hof)
            adj_gaps_cur.append(gap - disc_cur)
            if root_sc >= 7.80:
                high_raw_gaps.append(gap)
                high_adj_gaps_hof.append(gap - disc_hof)
                high_adj_gaps_cur.append(gap - disc_cur)

    excess_crs: List[float] = []
    raw_crs: List[float] = []
    scores_list: List[float] = []
    for key, entry in cache.items():
        if not key.isdigit() or not isinstance(entry, dict):
            continue
        if entry.get("status") != "FINISHED" or (entry.get("format") or "").upper() == "MOVIE":
            continue
        eps = entry.get("episodes") or 12
        if eps < 2:
            continue
        sd = entry.get("statusDistribution") or {}
        c = int(sd.get("COMPLETED") or 0)
        d = int(sd.get("DROPPED") or 0)
        p = int(sd.get("PAUSED") or 0)
        denom = c + d + 0.5 * p
        sc = exact_anilist_score_from_cache(entry)
        if denom < 1000 or not sc:
            continue
        cr = c / float(denom)
        exp_cr = expected_completion_baseline(eps, "tv_series")
        raw_crs.append(cr)
        excess_crs.append(cr - exp_cr)
        scores_list.append(sc)

    return {
        "franchise_funnel_pairs": len(raw_gaps),
        "mean_sequel_bias_raw": round(sum(raw_gaps) / max(1, len(raw_gaps)), 4),
        "mean_sequel_bias_after_curator_alpha010": round(sum(adj_gaps_cur) / max(1, len(adj_gaps_cur)), 4),
        "mean_sequel_bias_after_funnel": round(sum(adj_gaps_hof) / max(1, len(adj_gaps_hof)), 4),
        "high_rated_funnel_pairs": len(high_raw_gaps),
        "high_rated_bias_raw": round(sum(high_raw_gaps) / max(1, len(high_raw_gaps)), 4),
        "high_rated_bias_after_curator_alpha010": round(sum(high_adj_gaps_cur) / max(1, len(high_adj_gaps_cur)), 4),
        "high_rated_bias_after_funnel": round(sum(high_adj_gaps_hof) / max(1, len(high_adj_gaps_hof)), 4),
        "retention_series_n": len(scores_list),
        "spearman_raw_cr_vs_score": spearman_fn(raw_crs, scores_list),
        "spearman_excess_cr_vs_score": spearman_fn(excess_crs, scores_list),
    }
