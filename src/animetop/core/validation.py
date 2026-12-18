"""
Out-of-Time (OOT) Validation & Ablation Study Engine for AnimeTop.

Evaluates zero-leakage predictions from 2019-2022 post-finale snapshots (endDate + 45 days)
against stabilized 2026 cross-platform consensus (0.5 * MAL + 0.5 * AniList),
and measures the exact RMSE, MAE, and Spearman rho impact of each active module.
"""

import glob
import json
import math
import os
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from .student_bayes import estimate_weighted_student_t

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def _spearman_corr(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 2 or len(y) != n:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        indexed = sorted(enumerate(vals), key=lambda p: p[1])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(indexed[j][1] - indexed[j + 1][1]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                r[indexed[k][0]] = mr
            i = j + 1
        return r

    rx = _ranks(x)
    ry = _ranks(y)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=False))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    if den < 1e-12:
        return 0.0
    return round(num / den, 4)


def _rmse(preds: List[float], targets: List[float]) -> float:
    return round(math.sqrt(sum((p - t) ** 2 for p, t in zip(preds, targets, strict=False)) / max(1, len(preds))), 4)


def _mae(preds: List[float], targets: List[float]) -> float:
    return round(sum(abs(p - t) for p, t in zip(preds, targets, strict=False)) / max(1, len(preds)), 4)


def _parse_date(d_str: str) -> Optional[datetime]:
    if not d_str:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(d_str[:19], fmt)
        except ValueError:
            pass
    return None


def build_oot_cohort(
    year_min: int = 2019,
    year_max: int = 2022,
    window_days: int = 45,
    min_early_reviews: int = 3,
) -> List[Dict[str, Any]]:
    """
    Constructs a strictly zero-leakage Out-of-Time dataset from candidate pools,
    AniList finale dates, and timestamped MAL reviews (full_aggregated_reviews + historical_reviews_cache).
    """
    al_path = os.path.join(_BASE_DIR, "data", "anilist_metadata_cache.json")
    agg_path = os.path.join(_BASE_DIR, "data", "full_aggregated_reviews.json")
    hist_path = os.path.join(_BASE_DIR, "data", "historical_reviews_cache.json")
    cand_dir = os.path.join(_BASE_DIR, "data", "candidates")

    with open(al_path, encoding="utf-8") as f:
        al_cache = json.load(f)
    with open(agg_path, encoding="utf-8") as f:
        agg_list = json.load(f)
    hist_cache = {}
    if os.path.exists(hist_path):
        with open(hist_path, encoding="utf-8") as f:
            hist_cache = json.load(f)

    agg_by_mal = {e["mal_id"]: e.get("reviews", []) for e in agg_list if e.get("mal_id")}
    seen_cands: Dict[int, Dict[str, Any]] = {}
    for p in sorted(glob.glob(os.path.join(cand_dir, "candidates_*.json"))):
        with open(p, encoding="utf-8") as f:
            for it in json.load(f):
                if it.get("mal_id") and it.get("anilist_id"):
                    seen_cands[int(it["mal_id"])] = it

    cohort: List[Dict[str, Any]] = []
    for mid, it in seen_cands.items():
        m = al_cache.get(str(it["anilist_id"]))
        if not isinstance(m, dict):
            continue
        end_d = m.get("endDate") or m.get("startDate") or {}
        ey = end_d.get("year")
        if not ey or not (year_min <= int(ey) <= year_max):
            continue
        em = int(end_d.get("month") or 6)
        ed = int(end_d.get("day") or 15)
        cutoff = datetime(int(ey), em, min(28, ed)) + timedelta(days=window_days)

        early_revs: List[Dict[str, Any]] = []
        seen_txt = set()
        for src_revs in (
            (hist_cache.get(str(mid)) or {}).get("reviews", []),
            agg_by_mal.get(mid, []),
        ):
            for r in src_revs:
                dt = _parse_date(str(r.get("date") or ""))
                sc = r.get("score") if r.get("score") is not None else r.get("rating")
                if dt and dt <= cutoff and sc is not None:
                    sig = str(r.get("text") or "")[:60].lower().strip()
                    if sig and sig in seen_txt:
                        continue
                    if sig:
                        seen_txt.add(sig)
                    early_revs.append({
                        "score": float(sc),
                        "text": str(r.get("text") or ""),
                        "upvotes": int(r.get("helpful_count") or r.get("upvotes") or 0),
                        "is_funny_dominated": bool(r.get("is_funny_dominated")),
                    })

        if len(early_revs) < min_early_reviews:
            continue

        mal_2026 = float(it.get("mal_score") or 0.0)
        sd = m.get("scoreDistribution") or {}
        tot_s = sum(int(v) for v in sd.values() if v is not None)
        al_2026 = (
            sum((int(k) / 10.0) * int(v) for k, v in sd.items() if v is not None) / tot_s
            if tot_s >= 50
            else (float(m.get("meanScore") or 0) / 10.0)
        )
        if mal_2026 > 0 and al_2026 > 0:
            cohort.append({
                "mal_id": mid,
                "en": it["en"],
                "year": int(ey),
                "early_reviews": early_revs,
                "target_2026": round(0.5 * mal_2026 + 0.5 * al_2026, 4),
            })

    return cohort


def _predict_oot_cohort(
    cohort: List[Dict[str, Any]],
    use_student_t: bool = True,
    use_exog_weights: bool = True,
    use_eb_shrinkage: bool = True,
    use_cooling: bool = True,
    prior_mean: float = 7.95,
) -> Tuple[List[float], List[float]]:
    preds: List[float] = []
    targets: List[float] = []
    for row in cohort:
        revs = row["early_reviews"]
        scores = [r["score"] for r in revs]
        if use_exog_weights:
            weights = [
                (1.0 + 0.25 * math.log1p(max(0, r["upvotes"])))
                * (1.15 if len(r["text"]) >= 300 else 1.0)
                * (0.25 if r["is_funny_dominated"] else 1.0)
                for r in revs
            ]
        else:
            weights = [1.0] * len(scores)

        if use_student_t:
            mu, _, kish_n, _ = estimate_weighted_student_t(scores, exogenous_weights=weights, nu=4.0)
            n_eff = kish_n if use_exog_weights else float(len(scores))
        else:
            mu = sum(s * w for s, w in zip(scores, weights, strict=True)) / max(1e-6, sum(weights))
            n_eff = float(len(scores))

        if use_cooling and mu > 8.40:
            mu = mu - 0.08 * (mu - 8.40)

        if use_eb_shrinkage:
            w_eb = n_eff / (n_eff + 7.0)
            mu = w_eb * mu + (1.0 - w_eb) * prior_mean

        preds.append(round(mu, 4))
        targets.append(row["target_2026"])
    return preds, targets


def _paired_bootstrap_ci(
    preds_a: List[float],
    preds_b: List[float],
    targets: List[float],
    n_boot: int = 1000,
    seed: int = 42,
) -> Dict[str, List[float]]:
    """1000-iteration paired bootstrap 95% CIs for delta RMSE and delta Spearman (a - b)."""
    n = len(targets)
    if n < 5:
        return {"delta_rmse_ci95": [0.0, 0.0], "delta_spearman_ci95": [0.0, 0.0]}
    rng = random.Random(seed)
    d_rmse: List[float] = []
    d_rho: List[float] = []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        pa = [preds_a[i] for i in idxs]
        pb = [preds_b[i] for i in idxs]
        tb = [targets[i] for i in idxs]
        d_rmse.append(_rmse(pa, tb) - _rmse(pb, tb))
        d_rho.append(_spearman_corr(pa, tb) - _spearman_corr(pb, tb))
    d_rmse.sort()
    d_rho.sort()
    lo = int(0.025 * n_boot)
    hi = int(0.975 * n_boot)
    return {
        "delta_rmse_ci95": [round(d_rmse[lo], 4), round(d_rmse[hi], 4)],
        "delta_spearman_ci95": [round(d_rho[lo], 4), round(d_rho[hi], 4)],
    }


def run_oot_ablation_study(year_min: int = 2019, year_max: int = 2022) -> Dict[str, Any]:
    """
    Runs Out-of-Time validation and module-by-module ablation study (strictly on early
    text reviews without ABSA leakage into scalar scores) with 1000x paired bootstrap CIs.
    """
    cohort = build_oot_cohort(year_min=year_min, year_max=year_max)
    configs = [
        ("baseline_raw_mean", dict(use_student_t=False, use_exog_weights=False, use_eb_shrinkage=False, use_cooling=False)),
        ("full_model", dict(use_student_t=True, use_exog_weights=True, use_eb_shrinkage=True, use_cooling=True)),
        ("without_student_t", dict(use_student_t=False, use_exog_weights=True, use_eb_shrinkage=True, use_cooling=True)),
        ("without_exog_weights", dict(use_student_t=True, use_exog_weights=False, use_eb_shrinkage=True, use_cooling=True)),
        ("without_eb_shrinkage", dict(use_student_t=True, use_exog_weights=True, use_eb_shrinkage=False, use_cooling=True)),
        ("without_cooling", dict(use_student_t=True, use_exog_weights=True, use_eb_shrinkage=True, use_cooling=False)),
    ]

    results: Dict[str, Any] = {
        "sample_size": len(cohort),
        "years": f"{year_min}-{year_max}",
        "benchmark_note": "Evaluates predictions from early post-finale MAL text reviews (endDate + 45d) against 2026 MAL+AniList consensus.",
        "variants": {},
    }
    pred_cache: Dict[str, List[float]] = {}
    targets_ref: List[float] = []
    for name, kwargs in configs:
        preds, targets = _predict_oot_cohort(cohort, **kwargs)
        pred_cache[name] = preds
        targets_ref = targets
        results["variants"][name] = {
            "rmse": _rmse(preds, targets),
            "mae": _mae(preds, targets),
            "spearman_rho": _spearman_corr(preds, targets),
        }

    base = results["variants"]["baseline_raw_mean"]
    full = results["variants"]["full_model"]
    results["rmse_improvement_pct"] = round((base["rmse"] - full["rmse"]) / max(1e-6, base["rmse"]) * 100.0, 1)
    results["spearman_gain"] = round(full["spearman_rho"] - base["spearman_rho"], 4)
    results["bootstrap_full_vs_baseline"] = _paired_bootstrap_ci(
        pred_cache["full_model"], pred_cache["baseline_raw_mean"], targets_ref, n_boot=1000
    )
    results["structural_validation"] = run_funnel_and_retention_validation()
    return results


def run_funnel_and_retention_validation() -> Dict[str, Any]:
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

    al_path = os.path.join(_BASE_DIR, "data", "anilist_metadata_cache.json")
    if not os.path.exists(al_path):
        return {}
    with open(al_path, encoding="utf-8") as f:
        cache = json.load(f)

    # 1. Funnel validation across direct and transitive prequel-root pairs
    raw_gaps: List[float] = []
    adj_gaps: List[float] = []
    high_raw_gaps: List[float] = []
    high_adj_gaps: List[float] = []
    for key, entry in cache.items():
        if not key.isdigit() or not isinstance(entry, dict):
            continue
        cur_sc = exact_anilist_score_from_cache(entry)
        cur_pop = int(entry.get("popularity") or 0)
        if not cur_sc or cur_pop < 5000:
            continue
        # Walk PREQUEL/PARENT BFS to find root S_1
        q = [str(r.get("id")) for r in (entry.get("relations") or []) if isinstance(r, dict) and r.get("relationType") in ("PREQUEL", "PARENT") and r.get("id")]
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
            disc, _ = calculate_sequel_funnel_discount(cur_pop, root_pop, alpha=0.18, is_sequel=True)
            gap = cur_sc - root_sc
            raw_gaps.append(gap)
            adj_gaps.append(gap - disc)
            if root_sc >= 7.80:
                high_raw_gaps.append(gap)
                high_adj_gaps.append(gap - disc)

    # 2. Retention excess correlation with quality across finished TV/OVA/ONA series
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
        "mean_sequel_bias_after_funnel": round(sum(adj_gaps) / max(1, len(adj_gaps)), 4),
        "high_rated_funnel_pairs": len(high_raw_gaps),
        "high_rated_bias_raw": round(sum(high_raw_gaps) / max(1, len(high_raw_gaps)), 4),
        "high_rated_bias_after_funnel": round(sum(high_adj_gaps) / max(1, len(high_adj_gaps)), 4),
        "retention_series_n": len(scores_list),
        "spearman_raw_cr_vs_score": _spearman_corr(raw_crs, scores_list),
        "spearman_excess_cr_vs_score": _spearman_corr(excess_crs, scores_list),
    }
