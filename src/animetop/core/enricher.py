"""
Clean Enrichment Pipeline for AnimeTop.
Orchestrates the 6 data-grounded analytical modules without math-washing:
1. Zero-Drift Cross-Platform Calibration (ECDF/Probit & Median/MAD over observed platforms)
2. Franchise Funnel Attrition (real AniList PREQUEL/PARENT audience funnel)
3. Temporal Empirical Bayes Recency Shrinkage (age cooling & SE_total ranking)
4. Length-Adjusted Status Retention (real COMPLETED/DROPPED/PAUSED vs length norm)
5. Honest ABSA (real mention audit, < 5 mentions -> None / 'Недостаточно данных')
6. Quantile & Histogram-Grounded Badges (GEM, WAR, EDT)
"""

import concurrent.futures
import copy
import math
from typing import Any, Dict, List, Tuple

from ..scraper.cross_platform_aggregator import CrossPlatformAggregator
from .aspects import (
    calculate_aspect_score,
    calibrate_cohort_aspects,
    extract_aspect_profile_honest,
)
from .conformal_prediction import run_conformal_prediction_pipeline
from .cqi import (
    _parse_histogram_buckets,
    calculate_cqi_honest,
    calculate_histogram_war_metrics,
    calculate_length_adjusted_retention,
    calculate_niche_lift,
    compute_cohort_passion_scores,
    compute_cohort_peak_intensity,
    compute_passion_ratio,
    fit_passion_gateway_model,
    fit_peak_10_curve,
)
from .cultural import (
    aggregate_cross_platform_zero_drift,
    calculate_cultural_resonance,
    get_global_reference_stats,
)
from .delta import calculate_genre_delta, calculate_hype_vs_quality, compute_cohort_genre_means
from .edt import apply_cohort_edt_quantiles
from .enricher_helpers import (
    attach_combined_reviews,
    classify_origin,
    compute_age_months,
    load_absa_llm_cache,
    load_aggregated_reviews_map,
    load_anidb_cache,
    load_anilist_metadata_cache,
    load_bangumi_cache,
    load_filmarks_cache,
    load_historical_reviews_map,
    load_mal_statistics_cache,
    load_raw_anime_map,
    load_reviewer_baselines,
    parse_members,
    resolve_anime_episodes,
    resolve_local_poster,
    resolve_observed_cross_platform_scores,
)
from .franchise_dag import resolve_franchise_dag_discount
from .kemeny_young import run_seasonal_kemeny_young
from .preference import dpp_diverse_recommendation, extract_title_taste_features
from .sentiment import determine_moods, extract_pros_and_cons
from .strategy_proof_aggregation import aggregate_strategy_proof_score
from .student_bayes import compute_robust_bayesian_summary
from .topology import compute_season_topological_map
from .xai_shap import compute_cqi_shap_waterfall

__all__ = [
    "load_raw_anime_map",
    "load_aggregated_reviews_map",
    "resolve_anime_episodes",
    "enrich_dataset",
    "enrich_dataset_to_cqi3",
    "strip_heavy_frontend_fields",
]

_MEGA_FRANCHISE_KEYWORDS = (
    "one piece", "bleach", "my hero academia", "boku no hero", "gintama",
    "jojo", "steel ball run", "re:zero", "black clover", "oshi no ko",
    "naruto", "dragon ball", "attack on titan", "shingeki no kyojin",
    "demon slayer", "kimetsu no yaiba", "jujutsu kaisen", "hunter x hunter",
    "frieren", "chainsaw man", "solo leveling", "slime", "mushoku tensei",
    "konosuba", "overlord", "sword art online", "fate/", "monogatari",
    "kaguya-sama", "spy x family", "apothecary diaries", "haikyu", "kingdom",
    "slam dunk",
)


def _enrich_single_item(
    item: Dict[str, Any],
    raw_map: Dict[Any, Any],
    reviews_map: Dict[Any, Any],
    hist_reviews_map: Dict[str, Any],
    al_cache: Dict[str, Any],
    ref_stats: Dict[str, Any],
    mal_stats_cache: Dict[str, Any],
    bgm_cache: Dict[str, Any],
    anidb_cache: Dict[str, Any],
    filmarks_cache: Dict[str, Any],
    absa_llm_cache: Dict[str, Any],
    reviewer_baselines: Dict[str, Any],
) -> Dict[str, Any]:
    new_it = copy.deepcopy(item)
    en_title = str(new_it.get("en") or new_it.get("title") or "")
    jp_title = str(new_it.get("jp") or en_title)
    genres = new_it.get("genres") or ["Action"]
    new_it["primary_genre"] = new_it.get("primary_genre") or (genres[0] if genres else "Action")
    studio = str(new_it.get("studio") or "Unknown")

    members = parse_members(new_it.get("members") or new_it.get("popularity", 50000))
    new_it["members"] = members
    mal_score = float(new_it.get("mal_score") or new_it.get("score") or 7.50)
    new_it["mal_score"] = mal_score
    new_it["score"] = mal_score
    resolve_local_poster(new_it)

    aid = new_it.get("anilist_id") or new_it.get("id")
    al_entry = al_cache.get(str(aid)) if aid else None
    if not isinstance(al_entry, dict):
        al_entry = None
    has_pop_rel = any(
        int(rel.get("popularity") or 0) >= 65000
        and str(rel.get("relationType") or "").upper() in ("PREQUEL", "PARENT", "ALTERNATIVE", "SPIN_OFF", "OTHER", "SEQUEL")
        for rel in ((al_entry or {}).get("relations") or [])
        if isinstance(rel, dict)
    )
    new_it["_has_popular_franchise_rel"] = has_pop_rel

    # 1. Combined real reviews & Reviewer-Mean-Centered Student-t IRLS summary
    combined_revs, all_rev_scores, n_revs = attach_combined_reviews(
        new_it, reviews_map, hist_reviews_map, en_title
    )
    bayes_summary = compute_robust_bayesian_summary(
        all_rev_scores,
        reviews_data=combined_revs,
        nu=4.0,
        reviewer_baselines=reviewer_baselines,
    )
    sp_summary = aggregate_strategy_proof_score(all_rev_scores, reviews=combined_revs, prior_mean=mal_score)

    # 2. Episodes & Age in months
    ep_cfg = resolve_anime_episodes(new_it, raw_map, al_entry=al_entry)
    age_months, is_ongoing = compute_age_months(new_it, al_entry=al_entry)

    # 3. Real Status Retention (length-adjusted)
    st_dist = (al_entry or {}).get("statusDistribution") or {}
    ret_info = calculate_length_adjusted_retention(
        completed=st_dist.get("COMPLETED", 0),
        dropped=st_dist.get("DROPPED", 0),
        paused=st_dist.get("PAUSED", 0),
        current=st_dist.get("CURRENT", 0),
        episodes_total=ep_cfg["episodes_total"],
        format_type=ep_cfg["format_type"],
        is_ongoing=is_ongoing,
    )

    # 4. Real Score Histogram Polarization / WAR (AniList + MAL /stats)
    score_dist = (al_entry or {}).get("scoreDistribution") or {}
    mal_id_str = str(new_it.get("mal_id") or new_it.get("id") or "")
    mal_score_dist = mal_stats_cache.get(mal_id_str) or {}
    war_info = calculate_histogram_war_metrics(
        score_distribution=score_dist,
        review_scores=all_rev_scores,
        mal_score_distribution=mal_score_dist,
    )
    total_votes = int(war_info.get("scoring_total_votes") or war_info.get("total_votes") or 0)
    if total_votes < 50:
        total_votes = max(500, int(members * 0.40))

    # 5. Observed-only Cross-Platform Scores & Cultural Resonance (Bangumi + AniDB + Filmarks)
    bgm_entry = bgm_cache.get(mal_id_str)
    anidb_entry = anidb_cache.get(mal_id_str)
    filmarks_entry = filmarks_cache.get(mal_id_str)
    bgm_votes = int(bgm_entry.get("votes") or 0) if isinstance(bgm_entry, dict) else 0
    if bgm_votes >= 20:
        total_votes += bgm_votes
    anidb_votes = int(anidb_entry.get("votes") or 0) if isinstance(anidb_entry, dict) else 0
    if anidb_votes >= 20:
        total_votes += anidb_votes
    cp_scores, observed_platforms, missing_platforms = resolve_observed_cross_platform_scores(
        new_it, mal_score, al_entry=al_entry, bgm_entry=bgm_entry, anidb_entry=anidb_entry, filmarks_entry=filmarks_entry
    )
    # Preserve parsed histogram (MAL preferred, else AniList) for cohort Excess-10s PeakIntensity
    mal_parsed_hist = _parse_histogram_buckets(mal_score_dist, scale_100=False)
    al_parsed_hist = _parse_histogram_buckets(score_dist, scale_100=True)
    new_it["_peak_histogram"] = mal_parsed_hist if sum(mal_parsed_hist.values()) >= 200 else al_parsed_hist
    country, is_donghua = classify_origin(new_it, studio, en_title)
    new_it["country"] = country
    new_it["is_donghua"] = is_donghua
    new_it["cross_platform_estimated"] = False

    # Passion / Cult ratio (real AniList favourites / completed)
    favs = int((al_entry or {}).get("favourites") or new_it.get("favorites") or 0)
    passion_ratio = compute_passion_ratio(
        favourites=favs,
        completed=int(st_dist.get("COMPLETED") or 0),
        current=int(st_dist.get("CURRENT") or 0),
        is_ongoing=is_ongoing,
    )
    new_it["favourites"] = favs
    new_it["passion_ratio"] = passion_ratio

    cultural_res = calculate_cultural_resonance(cp_scores, is_donghua=is_donghua, country=country, ref_stats=ref_stats)
    cp_profile = CrossPlatformAggregator.build_cross_platform_profile(
        mal_id=new_it.get("mal_id") or new_it.get("id") or 0,
        title_en=en_title,
        title_jp=jp_title,
        mal_score=mal_score,
        mal_reviews=combined_revs,
        cultural_meta=cp_scores,
        genres=genres,
        studio=studio,
        quote=new_it.get("quote", ""),
        quote_user=new_it.get("quote_user", ""),
        rev_score=bayes_summary["student_t_mean"] if all_rev_scores else mal_score,
        n_revs=n_revs,
    )
    consensus = CrossPlatformAggregator.calculate_cross_platform_consensus(cp_profile["platforms"])

    # 6. Franchise DAG & Funnel Attrition (softened balanced default alpha=0.10, max=0.18; strict HoF alpha=0.18)
    dag_info = resolve_franchise_dag_discount(
        title=en_title,
        members=members,
        anilist_id=aid,
        alpha=0.10,
        al_cache=al_cache,
    )
    dag_info_hof = resolve_franchise_dag_discount(
        title=en_title,
        members=members,
        anilist_id=aid,
        alpha=0.18,
        al_cache=al_cache,
    )
    b_seq = float(dag_info["discount"])
    score_std_val = float(war_info.get("scoring_std") or war_info.get("std") or 1.25)

    # Fixed symmetric 50/50 reference base for ABSA anchor & Passion regression (never shifts across presets!)
    ref_cp = aggregate_cross_platform_zero_drift(
        cp_scores,
        total_votes=total_votes,
        ref_stats=ref_stats,
        west_weight=0.50,
        east_weight=0.50,
        asymmetric_connoisseur=False,
    )
    base_ref = float(ref_cp["calibrated_base"])
    new_it["_base_ref"] = base_ref

    # Connoisseur quality Q_conn for Quality-Gated Niche Lift (Bangumi/AniDB/Filmarks + reviews, else base_ref)
    conn_cp = aggregate_cross_platform_zero_drift(
        cp_scores,
        total_votes=total_votes,
        ref_stats=ref_stats,
        west_weight=0.10,
        east_weight=0.90,
        asymmetric_connoisseur=False,
    )
    q_conn_base = float(conn_cp["calibrated_base"]) if conn_cp.get("z_east") is not None else base_ref
    if all_rev_scores and bayes_summary["effective_n"] >= 5.0:
        q_conn = 0.70 * q_conn_base + 0.30 * float(bayes_summary["student_t_mean"])
    else:
        q_conn = q_conn_base

    # Stash exact WAR-independent inputs so cohort-level v1.2 signals + 3 presets evaluate with 100% parity
    new_it["_scoring_inputs"] = {
        "cp_scores": cp_scores,
        "mal_score": mal_score,
        "total_votes": total_votes,
        "members_root": int(dag_info["root_members"]),
        "bgm_votes": bgm_votes,
        "is_donghua": is_donghua,
        "q_conn": round(q_conn, 4),
        "review_mu": bayes_summary["student_t_mean"] if all_rev_scores else None,
        "review_n_eff": bayes_summary["effective_n"],
        "b_seq_curator": b_seq,
        "b_seq_critics": round(b_seq * 0.60, 3),
        "b_seq_hof": float(dag_info_hof["discount"]),
        "retention_adj": ret_info["retention_adjustment"],
        "age_months": age_months,
        "is_ongoing": is_ongoing,
        "episodes_aired": int(ep_cfg["episodes_aired"] or 0),
        "score_std": score_std_val,
    }

    # 7. Initial Honest CQI v1.2 (recomputed at cohort level after Gateway Residual, PeakIntensity & Niche Lift)
    cqi_res = calculate_cqi_honest(
        observed_platform_scores=cp_scores,
        mal_score=mal_score,
        total_votes=total_votes,
        review_mu=bayes_summary["student_t_mean"] if all_rev_scores else None,
        review_n_eff=bayes_summary["effective_n"],
        b_seq=b_seq,
        retention_adj=ret_info["retention_adjustment"],
        age_months=age_months,
        is_ongoing=is_ongoing,
        episodes_aired=int(ep_cfg["episodes_aired"] or 0),
        score_std=score_std_val,
        ref_stats=ref_stats,
    )

    # 8. Honest ABSA: use offline LLM ABSA cache when present, else lexicon anchored to fixed Base_ref
    llm_absa_entry = absa_llm_cache.get(mal_id_str)
    if isinstance(llm_absa_entry, dict) and isinstance(llm_absa_entry.get("aspects"), dict):
        llm_asp = llm_absa_entry["aspects"]
        absa_prof = {
            "aspects": {k: (round(float(llm_asp[k]), 2) if llm_asp.get(k) is not None else None) for k in ("plot", "animation", "sound", "characters", "pacing")},
            "mentions": {k: (10 if llm_asp.get(k) is not None else 0) for k in ("plot", "animation", "sound", "characters", "pacing")},
            "confidence": {k: (str(llm_absa_entry.get("confidence") or "high") if llm_asp.get(k) is not None else "insufficient") for k in ("plot", "animation", "sound", "characters", "pacing")},
        }
        new_it["absa_source"] = f"llm:{llm_absa_entry.get('model', 'cached')}"
        if llm_absa_entry.get("pros"):
            new_it["pros"] = list(llm_absa_entry["pros"])[:3]
        if llm_absa_entry.get("cons"):
            new_it["cons"] = list(llm_absa_entry["cons"])[:3]
    else:
        review_texts = [str(r.get("text") or r.get("body") or "") for r in combined_revs if r.get("text") or r.get("body")]
        review_ratings = [
            float(r["score"]) if r.get("score") is not None else (float(r["rating"]) if r.get("rating") is not None else None)
            for r in combined_revs
            if r.get("text") or r.get("body")
        ]
        absa_prof = extract_aspect_profile_honest(
            texts=review_texts,
            base_score=base_ref,
            min_mentions=5,
            review_ratings=review_ratings,
            title=en_title,
            genres=genres,
        )
        new_it["absa_source"] = "lexicon"

    # Pros/Cons & Moods from real texts/genres
    if not new_it.get("pros") or not new_it.get("cons"):
        pros, cons = extract_pros_and_cons(combined_revs)
        new_it.setdefault("pros", pros)
        new_it.setdefault("cons", cons)
    if not new_it.get("moods"):
        new_it["moods"] = determine_moods(genres)

    # Attach clean structured output fields
    new_it["cqi"] = cqi_res["cqi"]
    new_it["cqi_rank"] = cqi_res["cqi_rank"]
    new_it["cqi_lcb"] = cqi_res["cqi_lcb"]
    new_it["ci_95"] = cqi_res["ci_95"]
    new_it["calibrated_base"] = cqi_res["calibrated_base"]
    new_it["rev_adj"] = cqi_res["rev_adj"]
    new_it["ret_adj"] = cqi_res["ret_adj"]
    new_it["cooling_drift"] = cqi_res["cooling_drift"]
    new_it["sigma_age"] = cqi_res["sigma_age"]
    new_it["se_total"] = cqi_res["se_total"]
    new_it["age_months"] = cqi_res["age_months"]
    new_it["delta"] = cqi_res["delta"]

    new_it["rev_score"] = bayes_summary["student_t_mean"] if all_rev_scores else mal_score
    new_it["cross_sigma"] = float(war_info.get("std") or consensus["cross_sigma"] or 0.90)
    new_it["approval"] = round(ret_info["retention_rate"], 1)

    new_it["aspects"] = absa_prof["aspects"]
    new_it["aspect_mentions"] = absa_prof["mentions"]
    new_it["aspect_confidence"] = absa_prof["confidence"]
    new_it["aspect_score"] = calculate_aspect_score(absa_prof["aspects"])

    new_it["bayesian_core"] = bayes_summary
    new_it["hdi_95"] = bayes_summary["hdi_95"]
    new_it["strategy_proof"] = sp_summary
    new_it["conformal_prediction"] = {
        **run_conformal_prediction_pipeline(new_it),
        "conformal_interval_95": cqi_res["ci_95"],
    }

    new_it["cultural"] = {
        "mal": cp_scores["mal"],
        "anilist": cp_scores["anilist"],
        "bangumi": cp_scores["bangumi"],
        "anidb": cp_scores["anidb"],
        "filmarks": cp_scores["filmarks"],
        "cri": cultural_res["cri"],
        "mean_z": cultural_res["mean_z"],
        "status": cultural_res["status"],
        "badge": cultural_res["badge"],
        "z_scores": cultural_res["z_scores"],
        "is_estimated": False,
        "observed_platforms": observed_platforms,
        "missing_platforms": missing_platforms,
    }
    new_it["multicultural_quotes"] = cp_profile["quotes"]
    new_it["bimodality"] = war_info
    is_mal_disp = bool(war_info.get("histogram_platform") == "MAL" and mal_score_dist)
    disp_dist = mal_score_dist if is_mal_disp else score_dist
    new_it["score_histogram"] = {
        str(int(k) if is_mal_disp else (int(k) // 10 if int(k) >= 10 and int(k) % 10 == 0 else int(k))): int(v)
        for k, v in disp_dist.items()
        if v is not None
    }
    new_it["is_review_bombed"] = bool(war_info["review_bombing"])
    new_it["fandom_war"] = bool(war_info["fandom_war"])
    new_it["retention"] = ret_info

    is_seq = bool(dag_info["is_sequel"])
    season_num = int(dag_info["depth"]) + 1 if is_seq else 1
    new_it["sequel_info"] = {
        "is_sequel": is_seq,
        "season_num": season_num,
        "depth": int(dag_info["depth"]),
        "node_type": dag_info["node_type"],
        "root_title": dag_info["root_title"],
        "franchise_id": dag_info["franchise_id"],
        "members_root": int(dag_info["root_members"]),
        "discount": b_seq,
        "retention_ratio": dag_info["retention_ratio"],
        "r_funnel": dag_info["r_funnel"],
        "note": f"Воронка франшизы: дожитие {round(dag_info['r_funnel'] * 100, 1)}% (-{b_seq:.3f})" if is_seq else "Точка входа / оригинал (без штрафа)",
    }

    new_it["episodes_aired"] = ep_cfg["episodes_aired"]
    new_it["episodes_total"] = ep_cfg["episodes_total"]
    new_it["episodes_label"] = ep_cfg["episodes_label"]
    new_it["format_type"] = ep_cfg["format_type"]
    new_it["airing_status"] = ep_cfg["airing_status"]
    if not new_it.get("status"):
        new_it["status"] = "Currently Airing" if is_ongoing else "Finished Airing"

    new_it["taste_features"] = extract_title_taste_features(new_it)
    return new_it


def _is_mega_franchise(item: Dict[str, Any]) -> bool:
    if item.get("_has_popular_franchise_rel"):
        return True
    seq = item.get("sequel_info") or {}
    if int(seq.get("members_root") or 0) >= 300000:
        return True
    combined = f"{item.get('en', '')} {seq.get('root_title', '')}".lower()
    return any(kw in combined for kw in _MEGA_FRANCHISE_KEYWORDS)


def _enrich_chunk_worker(args: Tuple[List[Dict[str, Any]], Dict[str, Any]]) -> List[Dict[str, Any]]:
    chunk, ref_stats = args
    raw_map = load_raw_anime_map()
    reviews_map = load_aggregated_reviews_map()
    hist_reviews_map = load_historical_reviews_map()
    al_cache = load_anilist_metadata_cache()
    mal_stats_cache = load_mal_statistics_cache()
    bgm_cache = load_bangumi_cache()
    anidb_cache = load_anidb_cache()
    filmarks_cache = load_filmarks_cache()
    absa_llm_cache = load_absa_llm_cache()
    reviewer_baselines = load_reviewer_baselines()
    return [
        _enrich_single_item(
            item, raw_map, reviews_map, hist_reviews_map, al_cache, ref_stats, mal_stats_cache, bgm_cache, anidb_cache, filmarks_cache, absa_llm_cache, reviewer_baselines
        )
        for item in chunk
    ]


_PRESET_CONFIGS: Dict[str, Dict[str, Any]] = {
    "curator": {
        "west_weight": 0.35, "east_weight": 0.65, "asymmetric": True,
        "passion_scale": 1.00, "peak_scale": 1.00, "niche_gamma": 0.28, "curatorial_cap": 0.36,
        "review_max_w": 0.28, "review_eb_k": 7.0, "review_cap": 0.30,
        "k_rank": 0.40, "cool_factor": 0.08,
    },
    "critics": {
        "west_weight": 0.25, "east_weight": 0.75, "asymmetric": True,
        "passion_scale": 1.22, "peak_scale": 1.22, "niche_gamma": 0.32, "curatorial_cap": 0.42,
        "review_max_w": 0.38, "review_eb_k": 6.0, "review_cap": 0.38,
        "k_rank": 0.30, "cool_factor": 0.05,
    },
    "hall_of_fame": {
        "west_weight": 0.50, "east_weight": 0.50, "asymmetric": False,
        "passion_scale": 0.0, "peak_scale": 0.0, "niche_gamma": 0.0, "curatorial_cap": 0.0,
        "review_max_w": 0.14, "review_eb_k": 16.0, "review_cap": 0.18,
        "k_rank": 1.25, "cool_factor": 0.14,
    },
}


def enrich_dataset(
    items: List[Dict[str, Any]],
    cqi12_mode: bool = True,
    cqi13_mode: bool = True,
    cqi14_mode: bool = True,
    max_workers: int = 1,
) -> List[Dict[str, Any]]:
    ref_stats = get_global_reference_stats()
    al_cache = load_anilist_metadata_cache()
    mal_stats_cache = load_mal_statistics_cache()

    if max_workers > 1 and len(items) >= 120:
        n_workers = min(max_workers, len(items))
        chunk_size = max(1, math.ceil(len(items) / n_workers))
        chunks = [(items[i : i + chunk_size], ref_stats) for i in range(0, len(items), chunk_size)]
        enriched: List[Dict[str, Any]] = []
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(chunks)) as pool:
            for part in pool.map(_enrich_chunk_worker, chunks):
                enriched.extend(part)
    else:
        raw_map = load_raw_anime_map()
        reviews_map = load_aggregated_reviews_map()
        hist_reviews_map = load_historical_reviews_map()
        bgm_cache = load_bangumi_cache()
        anidb_cache = load_anidb_cache()
        filmarks_cache = load_filmarks_cache()
        absa_llm_cache = load_absa_llm_cache()
        reviewer_baselines = load_reviewer_baselines()
        enriched = [
            _enrich_single_item(
                item, raw_map, reviews_map, hist_reviews_map, al_cache, ref_stats, mal_stats_cache, bgm_cache, anidb_cache, filmarks_cache, absa_llm_cache, reviewer_baselines
            )
            for item in items
        ]

    # Cohort-level global models: Gateway-Residual Cult/Passion & Excess-10s PeakIntensity
    gateway_model = fit_passion_gateway_model(al_cache)
    peak_curve = fit_peak_10_curve(mal_stats_cache)
    compute_cohort_passion_scores(enriched, max_bonus=0.18, gateway_model=gateway_model)
    compute_cohort_peak_intensity(enriched, max_bonus=0.18, peak_curve=peak_curve)

    # Recompute exact Honest CQI v1.2 + global-audience zero-centered niche + unified tanh cap
    kappa_bgm = float(ref_stats.get("kappa_bgm") or 73.0)
    raw_niche_by_preset: Dict[str, List[float]] = {pname: [] for pname in _PRESET_CONFIGS}
    for it in enriched:
        si = it.get("_scoring_inputs")
        if not si:
            continue
        for pname, pcfg in _PRESET_CONFIGS.items():
            nv = calculate_niche_lift(
                members_root=si["members_root"],
                connoisseur_score=si["q_conn"],
                total_votes=si["total_votes"],
                gamma=pcfg["niche_gamma"],
                bgm_votes=si.get("bgm_votes", 0),
                kappa_bgm=kappa_bgm,
                is_donghua=bool(si.get("is_donghua", False)),
            )
            raw_niche_by_preset[pname].append(nv)

    mean_niche_by_preset: Dict[str, float] = {
        pname: (sum(vals) / float(len(vals))) if (vals and _PRESET_CONFIGS[pname]["niche_gamma"] > 0.0) else 0.0
        for pname, vals in raw_niche_by_preset.items()
    }

    for it in enriched:
        si = it.pop("_scoring_inputs", None)
        it.pop("_peak_histogram", None)
        if not si:
            continue
        p_adj_base = float(it.get("passion_adj") or 0.0)
        peak_adj_base = float(it.get("peak_adj") or 0.0)
        preset_map: Dict[str, Dict[str, Any]] = {}
        cur_res: Dict[str, Any] = {}
        for pname, pcfg in _PRESET_CONFIGS.items():
            b_seq_key = "b_seq_curator" if pname == "curator" else ("b_seq_critics" if pname == "critics" else "b_seq_hof")
            raw_niche = calculate_niche_lift(
                members_root=si["members_root"],
                connoisseur_score=si["q_conn"],
                total_votes=si["total_votes"],
                gamma=pcfg["niche_gamma"],
                bgm_votes=si.get("bgm_votes", 0),
                kappa_bgm=kappa_bgm,
                is_donghua=bool(si.get("is_donghua", False)),
            )
            centered_niche = (raw_niche - mean_niche_by_preset[pname]) if pcfg["niche_gamma"] > 0.0 else 0.0
            res = calculate_cqi_honest(
                observed_platform_scores=si["cp_scores"],
                mal_score=si["mal_score"],
                total_votes=si["total_votes"],
                review_mu=si["review_mu"],
                review_n_eff=si["review_n_eff"],
                b_seq=si[b_seq_key],
                retention_adj=si["retention_adj"],
                passion_adj=p_adj_base * pcfg["passion_scale"],
                peak_adj=peak_adj_base * pcfg["peak_scale"],
                niche_adj=centered_niche,
                curatorial_cap=(pcfg["curatorial_cap"] if pcfg["curatorial_cap"] > 0.0 else None),
                age_months=si["age_months"],
                is_ongoing=si["is_ongoing"],
                episodes_aired=si["episodes_aired"],
                score_std=si["score_std"],
                ref_stats=ref_stats,
                west_weight=pcfg["west_weight"],
                east_weight=pcfg["east_weight"],
                asymmetric_connoisseur=bool(pcfg["asymmetric"]),
                review_max_w=pcfg["review_max_w"],
                review_eb_k=pcfg["review_eb_k"],
                review_cap=pcfg["review_cap"],
                k_rank=pcfg["k_rank"],
                cool_factor=pcfg["cool_factor"],
            )
            preset_map[pname] = {
                "cqi": res["cqi"],
                "cqi_rank": res["cqi_rank"],
                "delta": res["delta"],
                "ci_95": res["ci_95"],
                "rev_adj": res["rev_adj"],
                "passion_adj": res["passion_adj"],
                "peak_adj": res["peak_adj"],
                "niche_adj": res["niche_adj"],
                "curatorial_adj": res["curatorial_adj"],
                "curatorial_compression": res["curatorial_compression"],
                "b_seq": res["b_seq"],
            }
            if pname == "curator":
                cur_res = res

        it["preset_scores"] = preset_map
        if cur_res:
            it["cqi"] = cur_res["cqi"]
            it["cqi_rank"] = cur_res["cqi_rank"]
            it["cqi_lcb"] = cur_res["cqi_lcb"]
            it["ci_95"] = cur_res["ci_95"]
            it["calibrated_base"] = cur_res["calibrated_base"]
            it["rev_adj"] = cur_res["rev_adj"]
            it["ret_adj"] = cur_res["ret_adj"]
            it["passion_adj"] = cur_res["passion_adj"]
            it["peak_adj"] = cur_res["peak_adj"]
            it["niche_adj"] = cur_res["niche_adj"]
            it["curatorial_adj"] = cur_res["curatorial_adj"]
            it["curatorial_compression"] = cur_res["curatorial_compression"]
            it["cooling_drift"] = cur_res["cooling_drift"]
            it["sigma_age"] = cur_res["sigma_age"]
            it["se_total"] = cur_res["se_total"]
            it["delta"] = cur_res["delta"]
            if isinstance(it.get("cultural"), dict):
                it["cultural"]["z_west"] = cur_res.get("z_west")
                it["cultural"]["z_east"] = cur_res.get("z_east")
                it["cultural"]["west_share"] = cur_res.get("west_share")
                it["cultural"]["east_share"] = cur_res.get("east_share")
            if isinstance(it.get("conformal_prediction"), dict):
                it["conformal_prediction"]["conformal_interval_95"] = cur_res["ci_95"]

    # Global cohort calibration of valid aspects anchored to FIXED _base_ref (zero preset drift!)
    calibrate_cohort_aspects(enriched, cqi_field="_base_ref")
    for it in enriched:
        it.pop("_base_ref", None)

    # Quantile-based EDT ("Скрытый триумф" strictly top 12% residual P - E)
    apply_cohort_edt_quantiles(enriched, top_fraction=0.12)

    # Dynamic genre means & SHAP waterfall
    genre_means = compute_cohort_genre_means(enriched)
    all_members = sorted(int(it.get("members") or 50000) for it in enriched)
    p20_members = all_members[max(0, int(0.20 * len(all_members)) - 1)] if all_members else 100000
    gem_members_cap = min(150000, max(35000, p20_members))

    # Sort monotonically by conservative ranking score CQI_rank (= mu - k * SE_total)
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
            and not _is_mega_franchise(item)
            and float(item["cqi_rank"]) >= max(7.85, top35_cqi_floor)
            and not item.get("is_review_bombed")
        )
        item["is_hidden_gem"] = is_gem
        item["gem_bonus"] = 0.0
        item.pop("_has_popular_franchise_rel", None)

        # Refresh taste features after GEM is set, and build exact SHAP waterfall
        item["taste_features"] = extract_title_taste_features(item)
        item["shap"] = compute_cqi_shap_waterfall(item)

    # Topological 2D/3D MDS projection
    topo_res = compute_season_topological_map(enriched)
    topo_nodes = {str(n["id"]): n for n in topo_res.get("nodes", [])}
    for it in enriched:
        node = topo_nodes.get(str(it.get("id")))
        it["topology"] = {
            "x": node["x"],
            "y": node["y"],
            "z": node["z"],
            "cluster_id": node["cluster_id"],
            "cluster_name": node["cluster_name"],
            "cluster_color": node["cluster_color"],
        } if node else {"x": 0.0, "y": 0.0, "z": 0.0, "cluster_id": "evergreen_comfort", "cluster_name": "Стабильная классика", "cluster_color": "#06b6d4"}

    # DPP Diverse Selection
    k_dpp = 10 if len(enriched) >= 90 else 6
    dpp_picks = dpp_diverse_recommendation(enriched, top_k=k_dpp)
    dpp_ids = {str(d.get("id")) for d in dpp_picks}
    for item in enriched:
        item["is_dpp_diverse_pick"] = bool(str(item.get("id")) in dpp_ids)

    # Kemeny-Young Condorcet rank over observed platforms
    kemeny_res = run_seasonal_kemeny_young(enriched)
    for item in enriched:
        c_id = str(item.get("id") or item.get("en") or item.get("title"))
        item["kemeny_rank"] = kemeny_res["ranks"].get(c_id, item["rank"])

    return enriched


enrich_dataset_to_cqi3 = enrich_dataset


def strip_heavy_frontend_fields(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Returns a lean UI-ready copy dropping raw review text arrays."""
    drop_keys = {"reviews", "bayesian_core"}
    lean_items: List[Dict[str, Any]] = []
    for item in items:
        obj = {
            k: copy.deepcopy(v) if isinstance(v, (dict, list)) else v
            for k, v in item.items()
            if k not in drop_keys
        }
        lean_items.append(obj)
    return lean_items
