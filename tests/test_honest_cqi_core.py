"""
Unit and empirical regression tests for Honest CQI (the 6 data-grounded pillars
and Out-of-Time validation / ablation guarantees).
"""

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from animetop.core.aspects import calibrate_cohort_aspects, extract_aspect_profile_honest
from animetop.core.cqi import (
    calculate_cqi_honest,
    calculate_histogram_war_metrics,
    calculate_length_adjusted_retention,
    calculate_temporal_recency_shrinkage,
    expected_completion_baseline,
)
from animetop.core.cultural import aggregate_cross_platform_zero_drift
from animetop.core.edt import apply_cohort_edt_quantiles
from animetop.core.franchise_dag import calculate_sequel_funnel_discount
from animetop.core.student_bayes import estimate_weighted_student_t


def test_zero_drift_calibration_observed_only():
    """Observed platforms must calibrate with zero artificial drift and without fabricating missing ones."""
    from animetop.core.cultural import get_global_reference_stats

    ref = get_global_reference_stats()
    al_shift = ref["median"]["anilist"] - ref["median"]["mal"]
    sample = [
        {"mal": 9.10 - 0.12 * i, "anilist": (9.10 - 0.12 * i) + al_shift}
        for i in range(25)
    ]
    sample[3] = {"mal": 8.70}
    sample[10] = {"mal": 7.90, "anilist": 7.90 + al_shift, "bangumi": ref["median"]["bangumi"] + (7.90 - ref["median"]["mal"])}

    outs = [aggregate_cross_platform_zero_drift(s, total_votes=5000) for s in sample]
    deltas = [res["calibrated_base"] - s["mal"] for res, s in zip(outs, sample, strict=True)]
    mean_delta = sum(deltas) / len(deltas)
    assert abs(mean_delta) < 0.10, f"Calibration drifted systematically: {mean_delta}"
    assert outs[3]["observed_platforms"] == ["mal"]
    assert "anilist" in outs[3]["missing_platforms"]
    assert outs[10]["observed_platforms"] == ["mal", "anilist", "bangumi"]


def test_franchise_funnel_attrition_formula():
    """Deep sequels with narrowed audience receive positive funnel discount; S1 receives 0."""
    disc_s1, ratio_s1 = calculate_sequel_funnel_discount(1_000_000, 1_000_000, is_sequel=False)
    assert disc_s1 == 0.0 and ratio_s1 == 1.0

    # Gintama S4-like funnel: 250k of 1M root viewers -> alpha * ln(4) ≈ 0.14 at alpha=0.10 (cap 0.18)
    disc_s4, ratio_s4 = calculate_sequel_funnel_discount(250_000, 1_000_000, alpha=0.10, is_sequel=True, max_discount=0.18)
    assert 0.10 <= disc_s4 <= 0.18, f"Unexpected funnel discount {disc_s4}"
    assert abs(ratio_s4 - 0.25) < 1e-6

    # Spin-off / reboot with gentler alpha stays bounded
    disc_spinoff, _ = calculate_sequel_funnel_discount(600_000, 1_000_000, alpha=0.06, is_sequel=True, max_discount=0.18)
    assert disc_spinoff < 0.05


def test_temporal_recency_shrinkage():
    """Fresh releases receive wider uncertainty and conservative ranking score vs established classics."""
    fresh = calculate_temporal_recency_shrinkage(9.00, age_months=2.0, is_ongoing=True, total_votes=5000)
    classic = calculate_temporal_recency_shrinkage(9.00, age_months=96.0, is_ongoing=False, total_votes=5000)
    assert fresh["sigma_age"] > classic["sigma_age"]
    assert fresh["cqi_rank"] < classic["cqi_rank"]
    assert (fresh["ci_95"][1] - fresh["ci_95"][0]) > (classic["ci_95"][1] - classic["ci_95"][0])


def test_length_adjusted_retention_distinguishes_formats():
    """Long 110-ep series uses long/mega baseline (~81-83%), not film baseline (98%)."""
    logh_ret = calculate_length_adjusted_retention(
        completed=80000,
        dropped=10000,
        paused=10000,
        current=2000,
        episodes_total=110,
        format_type="ova",
    )
    assert logh_ret["is_estimated"] is False
    assert logh_ret["length_bucket"] == "mega_80plus"
    assert logh_ret["expected_baseline"] < 0.85

    # Smooth completion curve must have no discrete jump between 80 and 81 episodes
    cr80 = expected_completion_baseline(80, "tv_series")
    cr81 = expected_completion_baseline(81, "tv_series")
    cr1000 = expected_completion_baseline(1000, "tv_series")
    assert abs(cr80 - cr81) < 0.002
    assert cr1000 < cr81 < expected_completion_baseline(12, "tv_series") < expected_completion_baseline(1, "movie")


def test_kish_effective_sample_size_exogenous():
    """Exogenous weights must not inflate Kish n_eff in Student-t IRLS."""
    scores = [9.0, 9.2, 8.8, 1.0, 9.1, 8.9]
    weights = [2.0, 1.5, 1.2, 0.2, 1.8, 1.0]
    mu, sigma, kish_n, _eff_w = estimate_weighted_student_t(scores, weights)
    assert 0.0 < kish_n <= float(len(scores))
    # Outlier 1.0 must be heavily downweighted so location stays near 9.0
    assert mu > 8.7 and sigma > 0.0


def test_honest_absa_title_stripping_and_missingness():
    """Title words (like 'Sound' in 'Sound! Euphonium') must not create fake aspect mentions; <5 -> None."""
    reviews = [
        "Sound! Euphonium 3 was an emotional roller coaster and Kumiko grew so much.",
        "Watching Sound! Euphonium 3 every week made me cry at the finale.",
    ]
    prof = extract_aspect_profile_honest(
        reviews,
        base_score=8.5,
        min_mentions=5,
        title="Sound! Euphonium 3",
    )
    assert prof["aspects"]["sound"] is None
    assert prof["mentions"]["sound"] < 5

    # Cohort calibration preserves None and per-title contrast
    c1 = {"cqi": 8.9, "aspects": {"plot": 9.2, "animation": 7.5, "sound": None, "characters": 8.8, "pacing": None}}
    c2 = {"cqi": 8.0, "aspects": {"plot": 7.8, "animation": 9.1, "sound": 8.0, "characters": 8.1, "pacing": 7.9}}
    calibrate_cohort_aspects([c1, c2])
    assert c1["aspects"]["sound"] is None
    assert c1["aspects"]["plot"] > c1["aspects"]["animation"]
    assert c2["aspects"]["animation"] > c2["aspects"]["plot"]


def test_histogram_war_strict_and_edt_top_quantile():
    """Classics with narrow high scores must NOT trigger WAR; EDT badge stays <= 16% of cohort."""
    calm_hist = {100: 4000, 90: 5000, 80: 3000, 70: 800, 10: 30}
    war_calm = calculate_histogram_war_metrics(score_distribution=calm_hist)
    assert war_calm["review_bombing"] is False

    brigaded_hist = {100: 3500, 90: 3500, 80: 1500, 10: 700}
    war_brig = calculate_histogram_war_metrics(score_distribution=brigaded_hist)
    assert war_brig["review_bombing"] is True

    # MAL 1..10 scale MUST preserve key '10' as 10/10 (not collapse 10//10 == 1)
    calm_mal = {str(k): v for k, v in [(10, 4500), (9, 3000), (8, 1500), (7, 700), (6, 200), (5, 50), (4, 20), (3, 10), (2, 10), (1, 10)]}
    war_calm_mal = calculate_histogram_war_metrics(score_distribution=calm_hist, mal_score_distribution=calm_mal)
    assert war_calm_mal["review_bombing"] is False
    assert war_calm_mal["mal_p_1"] < 0.005

    bombed_mal = {str(k): v for k, v in [(10, 4800), (9, 2700), (8, 1400), (7, 500), (6, 150), (5, 70), (4, 30), (3, 15), (2, 20), (1, 300)]}
    war_mal = calculate_histogram_war_metrics(score_distribution=calm_hist, mal_score_distribution=bombed_mal)
    assert war_mal["review_bombing"] is True
    assert war_mal["histogram_platform"] == "MAL"
    # WAR flag must NOT change scoring_total_votes rule (always max observed histogram, no double-counting)
    assert war_calm_mal["scoring_total_votes"] == max(sum(calm_hist.values()), sum(calm_mal.values()))
    assert war_mal["scoring_total_votes"] == max(sum(calm_hist.values()), sum(bombed_mal.values()))
    # Largest histogram governs scoring_std regardless of WAR
    assert war_calm_mal["scoring_std"] == war_calm_mal["std"]

    cohort = [
        {"mal_score": 8.0 + 0.05 * i, "cqi": 8.0 + (0.08 * i if i >= 22 else 0.04 * i), "members": 200000}
        for i in range(25)
    ]
    apply_cohort_edt_quantiles(cohort, top_fraction=0.12)
    triumphs = [x for x in cohort if "триумф" in x["edt"]["status_badge"].lower()]
    assert len(triumphs) <= 4


def test_end_to_end_cqi_honest_bounded():
    """calculate_cqi_honest stays inside [1.0, 10.0] and avoids ceiling compression at top."""
    res = calculate_cqi_honest(
        observed_platform_scores={"mal": 9.24, "anilist": 9.10},
        mal_score=9.24,
        age_months=33.0,
        is_ongoing=False,
    )
    assert 9.00 <= res["cqi"] <= 9.50
    assert res["cqi_rank"] <= res["cqi"]


def test_oot_ablation_report_exists_and_shows_lift():
    """Out-of-Time 2019-2022 -> 2026 validation report must demonstrate genuine RMSE & Spearman lift."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    report_path = os.path.join(base_dir, "data", "oot_ablation_report.json")
    assert os.path.exists(report_path), "data/oot_ablation_report.json missing"
    with open(report_path, encoding="utf-8") as f:
        report = json.load(f)

    assert report["sample_size"] >= 100
    assert report["rmse_improvement_pct"] >= 30.0
    assert report["spearman_gain"] >= 0.05
    variants = report["variants"]
    assert variants["full_model"]["rmse"] < variants["baseline_raw_mean"]["rmse"]
    assert variants["full_model"]["spearman_rho"] > variants["baseline_raw_mean"]["spearman_rho"]
    boot = report.get("bootstrap_full_vs_baseline") or {}
    assert boot.get("delta_rmse_ci95", [0, 0])[1] < 0.0
    assert boot.get("delta_spearman_ci95", [0, 0])[0] > 0.0


def test_top100_calibrated_sanity_invariants():
    """Verify Top-100 eliminates Slam Dunk GEM, positive-delta negative EDT, and animation bias."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    top100_path = os.path.join(base_dir, "public", "data", "collections", "all_time_top100.json")
    with open(top100_path, encoding="utf-8") as f:
        top100 = json.load(f)

    gems = [x["en"].lower() for x in top100 if x.get("is_hidden_gem")]
    assert not any("slam dunk" in g for g in gems)

    for it in top100:
        if "ниже ожиданий" in (it.get("edt", {}).get("status_badge") or "").lower():
            assert float(it["delta"]) < 0.0

    # Animation must not dominate >= 60% of Top-100 slice after per-axis Z-norm
    top100_slice = top100[:100]
    anim_top = sum(
        1
        for x in top100_slice
        if x.get("aspects", {}).get("animation") is not None
        and x["aspects"]["animation"] >= max(
            v for k, v in x["aspects"].items() if k != "pacing" and v is not None
        )
    )
    assert anim_top < 55, f"Animation axis skew persisted: {anim_top}/100"

    # WAR must fire selectively across MAL+AniList histograms (not 0 and not false-positive flooded)
    wars = [x["en"].lower() for x in top100_slice if x.get("is_review_bombed")]
    assert 2 <= len(wars) <= 15, f"Unexpected WAR count in Top-100: {len(wars)} ({wars})"
    assert not any("spirited away" in w or "rakugo" in w for w in wars)

    # Full BFS must reach Bakemonogatari root for Owarimonogatari S2 (gentle deadzone_ratio=0.70 yields ~0.067)
    owari = next(x for x in top100 if "owarimonogatari second season" in x["en"].lower())
    assert owari["sequel_info"]["depth"] >= 6
    assert "bakemonogatari" in owari["sequel_info"]["root_title"].lower()
    assert owari["sequel_info"]["discount"] >= 0.05
    # All 3 interactive presets must exist on every Top-100 title with distinct ranking behavior
    assert {"curator", "critics", "hall_of_fame"} <= set((owari.get("preset_scores") or {}).keys())

    # Long-running RELEASING veterans (One Piece 1999) must NOT get fresh-release uncertainty or hourglass
    for it in top100:
        if it["en"].lower() == "one piece":
            assert float(it["age_months"]) >= 120.0
            assert float(it["sigma_age"]) == 0.0
            assert abs(float(it["cqi"]) - float(it["cqi_rank"])) < 0.03

    # v1.2 signals must be present on Top-100 items
    assert any(float(x.get("niche_adj") or 0.0) > 0.05 for x in top100)
    assert any(float(x.get("peak_adj") or 0.0) > 0.05 for x in top100)


def test_v12_veteran_ongoing_and_niche_lift_and_reviewer_centering():
    """Verify One Piece veteran ongoing has zero sigma_age, niche lift uses root audience, and author centering works."""
    from animetop.core.cqi import calculate_niche_lift
    from animetop.core.student_bayes import compute_robust_bayesian_summary

    op = calculate_temporal_recency_shrinkage(
        point_score=8.85,
        age_months=326.0,
        is_ongoing=True,
        total_votes=1_500_000,
        episodes_aired=1122,
    )
    assert op["sigma_age"] == 0.0
    assert op["cooling_drift"] == 0.0
    assert abs(op["mu_cooled"] - op["cqi_rank"]) < 0.01

    # Blockbuster franchise (>700k root) gets 0 niche lift even for a small late season
    assert calculate_niche_lift(1_200_000, 9.0, 50_000, gamma=0.28) == 0.0
    # Weak niche title gets ~0 lift
    assert calculate_niche_lift(60_000, 7.6, 15_000, gamma=0.28) == 0.0
    # High-craft cult classic (LoGH / Ping Pong / Joe 2) gets meaningful lift
    lift = calculate_niche_lift(120_000, 8.75, 40_000, gamma=0.28)
    assert 0.12 <= lift <= 0.28
    # Chinese donghua with huge domestic Bangumi audience (or missing Bangumi) must NOT get fake niche lift
    assert calculate_niche_lift(12_000, 8.7, 30_000, gamma=0.28, bgm_votes=0, is_donghua=True) == 0.0
    assert calculate_niche_lift(120_000, 8.7, 40_000, gamma=0.28, bgm_votes=12_000, kappa_bgm=73.0) == 0.0

    # Asymmetric connoisseur weight must NEVER raise weight of Western side when z_conn < z_west (no d*tanh(d)>=0 bug)
    res_lower = aggregate_cross_platform_zero_drift(
        {"mal": 9.20, "anilist": 9.10, "bangumi": 7.40},
        west_weight=0.35,
        east_weight=0.65,
        asymmetric_connoisseur=True,
    )
    assert res_lower["east_share"] == 0.65
    res_higher = aggregate_cross_platform_zero_drift(
        {"mal": 7.80, "anilist": 7.70, "bangumi": 9.00},
        west_weight=0.35,
        east_weight=0.65,
        asymmetric_connoisseur=True,
    )
    assert res_higher["east_share"] > 0.65

    # Unified curatorial tanh cap keeps stacked boosters strictly inside (-C_max, +C_max)
    capped = calculate_cqi_honest(
        {"mal": 8.60, "anilist": 8.60},
        mal_score=8.60,
        passion_adj=0.18,
        peak_adj=0.18,
        niche_adj=0.25,
        curatorial_cap=0.36,
    )
    assert abs(capped["curatorial_adj"]) < 0.36
    assert capped["curatorial_compression"] < 0.0

    # Reviewer Mean-Centering rewards shows praised by harsh veterans over generous fans
    revs_harsh = [{"username": "harsh", "text": "great direction"}] * 3
    revs_kind = [{"username": "kind", "text": "fun watch"}] * 3
    rb = {"global_mean": 7.5, "user_means": {"harsh": 6.0, "kind": 9.0}}
    s_harsh = compute_robust_bayesian_summary([8.0, 8.0, 8.0], reviews_data=revs_harsh, reviewer_baselines=rb)
    s_kind = compute_robust_bayesian_summary([8.0, 8.0, 8.0], reviews_data=revs_kind, reviewer_baselines=rb)
    assert s_harsh["student_t_mean"] > s_kind["student_t_mean"]
    assert s_harsh["centered_reviews_count"] == 3
