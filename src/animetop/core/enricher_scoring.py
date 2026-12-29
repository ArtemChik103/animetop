"""Zero-Drift preset scoring & post-sort cohort helper extracted from enricher.py."""

from __future__ import annotations

from typing import Any, Dict, List

from .cqi import calculate_cqi_honest, calculate_niche_lift
from .enricher_helpers import summarize_mal_reactions
from .preset_configs import PRESET_CONFIGS as _PRESET_CONFIGS


def apply_zero_drift_presets(
    enriched: List[Dict[str, Any]],
    ref_stats: Dict[str, Any],
    zd_params: Dict[str, Any],
) -> None:
    """Computes global-centered niche lift & all Honest CQI presets in-place for each item."""
    kappa_bgm = float(zd_params["kappa_bgm"])
    mean_niche_by_preset: Dict[str, float] = zd_params["mean_niche_by_preset"]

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
            b_seq_key = (
                "b_seq_curator"
                if pname == "curator"
                else ("b_seq_critics" if pname in ("critics", "reviews_first") else "b_seq_hof")
            )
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
                review_shrink_k=float(pcfg.get("review_shrink_k", 0.0)),
                members_root=si["members_root"],
                k_rank=pcfg["k_rank"],
                cool_factor=pcfg["cool_factor"],
            )
            preset_map[pname] = {
                "cqi": res["cqi"],
                "cqi_rank": res["cqi_rank"],
                "delta": res["delta"],
                "ci_95": res["ci_95"],
                "calibrated_base": res["calibrated_base"],
                "west_share": res["west_share"],
                "east_share": res["east_share"],
                "rev_adj": res["rev_adj"],
                "rev_adj_raw": res["rev_adj_raw"],
                "rev_shrink_w": res["rev_shrink_w"],
                "ret_adj": res["ret_adj"],
                "passion_adj": res["passion_adj"],
                "peak_adj": res["peak_adj"],
                "niche_adj": res["niche_adj"],
                "curatorial_adj": res["curatorial_adj"],
                "curatorial_compression": res["curatorial_compression"],
                "b_seq": res["b_seq"],
                "cooling_drift": res["cooling_drift"],
                "sigma_age": res["sigma_age"],
                "se_total": res["se_total"],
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
            it["rev_adj_raw"] = cur_res["rev_adj_raw"]
            it["rev_shrink_w"] = cur_res["rev_shrink_w"]
            mal_rx = summarize_mal_reactions(it.get("mal_id") or it.get("id"))
            if mal_rx is not None:
                it["mal_reactions"] = mal_rx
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
                it["conformal_prediction"]["parametric_ci_95"] = cur_res["ci_95"]
