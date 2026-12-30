"""Post-enrichment cohort ranking, GEM detection, SHAP, topology, DPP, and Kemeny-Young helpers."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from .delta import calculate_genre_delta, calculate_hype_vs_quality, compute_cohort_genre_means
from .kemeny_young import run_seasonal_kemeny_young
from .preference import dpp_diverse_recommendation, extract_title_taste_features
from .topology import compute_season_topological_map
from .xai_shap import compute_cqi_shap_waterfall


def finalize_enriched_cohort(
    enriched: List[Dict[str, Any]],
    is_mega_franchise_fn: Callable[[Dict[str, Any]], bool],
) -> List[Dict[str, Any]]:
    """Sort cohort by CQI_rank and compute ranks, hype deltas, GEM badges, SHAP, topology, DPP, and Kemeny ranks."""
    genre_means = compute_cohort_genre_means(enriched)
    all_members = sorted(int(it.get("members") or 50000) for it in enriched)
    p20_members = all_members[max(0, int(0.20 * len(all_members)) - 1)] if all_members else 100000
    gem_members_cap = min(150000, max(35000, p20_members))

    enriched.sort(
        key=lambda x: (x.get("cqi_rank", x["cqi"]), x["cqi"], x.get("mal_score", 0)),
        reverse=True,
    )

    cqi_vals_sorted = sorted(float(x["cqi_rank"]) for x in enriched)
    top35_cqi_floor = cqi_vals_sorted[max(0, int(0.65 * len(cqi_vals_sorted)) - 1)] if cqi_vals_sorted else 8.0

    for idx, item in enumerate(enriched, 1):
        item["rank"] = idx
        item["quality_rank"] = idx
        item["is_curated_top20"] = bool(idx <= 20)

        hype_info = calculate_hype_vs_quality(item["members"], idx, all_members)
        item["hype_rank"] = hype_info["hype_rank"]
        item["hype_pct"] = hype_info["hype_pct"]
        item["quality_pct"] = hype_info["quality_pct"]
        item["hype_vs_quality"] = hype_info["hype_vs_quality"]
        item["hype_type"] = hype_info["hype_type"]

        p_genre = item.get("primary_genre") or "Action"
        item["genre_delta"] = calculate_genre_delta(item["cqi"], p_genre, genre_stats=genre_means)

        # Strict GEM: bottom 20% audience (< 150k), NOT a sequel, NOT a mega-franchise, high quality
        is_niche = item["members"] <= gem_members_cap and item["members"] < 150000
        is_standalone = not (item.get("sequel_info") or {}).get("is_sequel", False)
        is_gem = bool(
            is_niche
            and is_standalone
            and not is_mega_franchise_fn(item)
            and float(item["cqi_rank"]) >= max(7.85, top35_cqi_floor)
            and not item.get("is_review_bombed")
        )
        item["is_hidden_gem"] = is_gem
        item["gem_bonus"] = 0.0
        item.pop("_has_popular_franchise_rel", None)

        item["taste_features"] = extract_title_taste_features(item)
        item["shap"] = compute_cqi_shap_waterfall(item)

    topo_res = compute_season_topological_map(enriched)
    topo_nodes = {str(n["id"]): n for n in topo_res.get("nodes", [])}
    for it in enriched:
        node = topo_nodes.get(str(it.get("id")))
        it["topology"] = (
            {
                "x": node["x"],
                "y": node["y"],
                "z": node["z"],
                "cluster_id": node["cluster_id"],
                "cluster_name": node["cluster_name"],
                "cluster_color": node["cluster_color"],
            }
            if node
            else {
                "x": 0.0,
                "y": 0.0,
                "z": 0.0,
                "cluster_id": "evergreen_comfort",
                "cluster_name": "Стабильная классика",
                "cluster_color": "#06b6d4",
            }
        )

    k_dpp = 10 if len(enriched) >= 90 else 6
    dpp_picks = dpp_diverse_recommendation(enriched, top_k=k_dpp)
    dpp_ids = {str(d.get("id")) for d in dpp_picks}
    for item in enriched:
        item["is_dpp_diverse_pick"] = bool(str(item.get("id")) in dpp_ids)

    kemeny_res = run_seasonal_kemeny_young(enriched)
    for item in enriched:
        c_id = str(item.get("id") or item.get("en") or item.get("title"))
        item["kemeny_rank"] = kemeny_res["ranks"].get(c_id, item["rank"])

    return enriched
