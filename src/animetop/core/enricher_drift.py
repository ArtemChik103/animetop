"""Frozen global zero-drift calibration parameter builder extracted from enricher.py."""

from __future__ import annotations

import glob
import json
import os
import statistics
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from .aspects import ASPECT_KEYS
from .cqi import (
    calculate_niche_lift,
    fit_passion_gateway_model,
    fit_passion_residual_norm,
    fit_peak_10_curve,
    fit_peak_intensity_norm,
)
from .cultural import get_global_reference_stats
from .enricher_helpers import (
    classify_origin,
    load_absa_llm_cache,
    load_anilist_metadata_cache,
    load_bangumi_cache,
    load_mal_statistics_cache,
    parse_members,
)
from .franchise_dag import resolve_franchise_dag_discount
from .preset_configs import PRESET_CONFIGS as _PRESET_CONFIGS

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


@lru_cache(maxsize=1)
def get_global_zero_drift_params() -> Dict[str, Any]:
    """
    Computes frozen global normalization parameters once across the cached universe
    so identical titles receive IDENTICAL CQI, CultResidual, Excess 10s, niche_adj,
    and LLM-ABSA aspect scores across every seasonal, annual, and all-time collection.
    """
    al_cache = load_anilist_metadata_cache()
    mal_stats_cache = load_mal_statistics_cache()
    bgm_cache = load_bangumi_cache()
    absa_llm_cache = load_absa_llm_cache()
    ref_stats = get_global_reference_stats()
    kappa_bgm = float(ref_stats.get("kappa_bgm") or 73.0)

    gateway_model = fit_passion_gateway_model(al_cache)
    passion_norm = fit_passion_residual_norm(al_cache, gateway_model)
    peak_curve = fit_peak_10_curve(mal_stats_cache)
    peak_norm = fit_peak_intensity_norm(mal_stats_cache, peak_curve)

    mal_sorted = (ref_stats.get("sorted") or {}).get("mal") or []
    if len(mal_sorted) >= 30:
        cqi_med = statistics.median(mal_sorted)
        cqi_std = max(0.15, statistics.stdev(mal_sorted))
    else:
        cqi_med, cqi_std = 7.90, 0.42
    target_scale = max(0.32, min(0.55, 1.35 * cqi_std))

    axis_params: Dict[str, Tuple[float, float]] = {}
    all_llm_vals: List[float] = []
    for ent in absa_llm_cache.values():
        if isinstance(ent, dict) and isinstance(ent.get("aspects"), dict):
            for ax in ASPECT_KEYS:
                v = ent["aspects"].get(ax)
                if v is not None:
                    all_llm_vals.append(float(v))
    if len(all_llm_vals) >= 30:
        pool_med = statistics.median(all_llm_vals)
        pool_mad = max(0.08, statistics.median([abs(x - pool_med) for x in all_llm_vals]))
        for ax in ASPECT_KEYS:
            vals = [
                float(ent["aspects"][ax])
                for ent in absa_llm_cache.values()
                if isinstance(ent, dict) and isinstance(ent.get("aspects"), dict) and ent["aspects"].get(ax) is not None
            ]
            if len(vals) >= 20:
                m_k = statistics.median(vals)
                mad_k = max(0.08, statistics.median([abs(x - m_k) for x in vals]))
                axis_params[ax] = (round(m_k, 4), round(1.4826 * mad_k, 4))
            else:
                axis_params[ax] = (round(pool_med, 4), round(1.4826 * pool_mad, 4))
        ref_aspect_stats: Optional[Dict[str, Any]] = {
            "cqi_med": round(float(cqi_med), 4),
            "target_scale": round(float(target_scale), 4),
            "axis_params": axis_params,
        }
    else:
        ref_aspect_stats = None

    cand_dir = os.path.join(_BASE_DIR, "data", "candidates")
    seen_cands: Dict[str, Dict[str, Any]] = {}
    for p in sorted(glob.glob(os.path.join(cand_dir, "candidates_*.json"))):
        fname = os.path.basename(p)
        if fname.startswith("candidates_year_"):
            continue
        try:
            with open(p, encoding="utf-8") as cf:
                rows = json.load(cf)
        except Exception:
            continue
        for it in rows:
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid and mid not in seen_cands:
                seen_cands[mid] = it

    global_mean_niche: Dict[str, float] = {pname: 0.0 for pname in _PRESET_CONFIGS}
    if len(seen_cands) >= 50:
        buckets: Dict[str, List[float]] = {pname: [] for pname in _PRESET_CONFIGS}
        for mid, it in seen_cands.items():
            members = parse_members(it.get("members") or it.get("popularity", 50000))
            aid = it.get("anilist_id") or it.get("id")
            dag_i = resolve_franchise_dag_discount(
                title=str(it.get("en") or ""),
                members=members,
                anilist_id=aid,
                alpha=0.10,
                al_cache=al_cache,
            )
            al_e = al_cache.get(str(aid)) if aid else None
            bgm_e = bgm_cache.get(mid)
            bgm_v = int(bgm_e.get("votes") or 0) if isinstance(bgm_e, dict) else 0
            _, is_dn = classify_origin(it, str(it.get("studio") or ""), str(it.get("en") or ""), al_entry=al_e if isinstance(al_e, dict) else None)
            ms = float(it.get("mal_score") or it.get("score") or 7.5)
            votes = max(500, int(members * 0.40))
            for pname, pcfg in _PRESET_CONFIGS.items():
                if pcfg["niche_gamma"] <= 0.0:
                    continue
                buckets[pname].append(
                    calculate_niche_lift(
                        members_root=int(dag_i["root_members"]),
                        connoisseur_score=ms,
                        total_votes=votes,
                        gamma=pcfg["niche_gamma"],
                        bgm_votes=bgm_v,
                        kappa_bgm=kappa_bgm,
                        is_donghua=is_dn,
                    )
                )
        for pname, vals in buckets.items():
            if vals:
                global_mean_niche[pname] = round(sum(vals) / float(len(vals)), 5)

    return {
        "gateway_model": gateway_model,
        "passion_norm": passion_norm,
        "peak_curve": peak_curve,
        "peak_norm": peak_norm,
        "mean_niche_by_preset": global_mean_niche,
        "ref_aspect_stats": ref_aspect_stats,
        "kappa_bgm": kappa_bgm,
    }
