"""
Unit tests for CQI 2.0 mathematical model, Bayesian weights,
polarization index (sigma), and ranking monotonicity.
"""

import json
import os
import sys

# Ensure src is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from animetop.core.cqi import calculate_cqi_weights, calculate_sigma, calculate_trimmed_mean


def test_weights_sum_to_one():
    """Verify that W_mal + W_rev + W_appr == 1.0 for all sample sizes N."""
    for n in range(0, 1001, 5):
        w_mal, w_rev, w_appr = calculate_cqi_weights(n)
        total = round(w_mal + w_rev + w_appr, 4)
        assert total == 1.0, f"Weights sum {total} != 1.0 for N={n}"


def test_bayesian_growth():
    """Verify that review weight increases monotonically with N."""
    prev_w_rev = -1.0
    for n in [1, 2, 5, 10, 20, 50, 100]:
        _, w_rev, _ = calculate_cqi_weights(n)
        assert w_rev > prev_w_rev, f"W_rev did not grow: {w_rev} <= {prev_w_rev} at N={n}"
        prev_w_rev = w_rev


def test_cqi_monotonicity_top50():
    """Verify that the enriched dataset is strictly monotonic by CQI_rank descending."""
    data_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "anime_top50_enriched.json")
    )
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)

    assert len(data) == 50, f"Expected 50 anime items, got {len(data)}"

    prev_rank_score = float("inf")
    for i, item in enumerate(data, 1):
        rank_score = float(item.get("cqi_rank", item["cqi"]))
        cqi = float(item["cqi"])
        assert item["rank"] == i, f"Rank mismatch at index {i}: {item['rank']}"
        assert 1.0 <= cqi <= 10.0, f"Out-of-bounds CQI at rank #{i}: {cqi}"
        assert rank_score <= prev_rank_score + 1e-6, (
            f"Monotonicity violation at rank #{i}: {rank_score} > {prev_rank_score}"
        )
        prev_rank_score = rank_score


def test_sigma_consensus_thresholds():
    """Verify consensus classifications based on sigma standard deviation."""
    # High consensus: tightly clustered scores (e.g. 9, 9, 8, 9, 10)
    sig_high, status_high, type_high = calculate_sigma([9.0, 9.0, 8.5, 9.5, 9.0])
    assert sig_high <= 0.90
    assert type_high == "high"

    # Moderate consensus: moderate spread (e.g. 7, 8, 9, 10)
    sig_mid, status_mid, type_mid = calculate_sigma([7.0, 8.0, 9.0, 10.0])
    assert 0.90 < sig_mid <= 1.40
    assert type_mid == "mid"

    # Polarized: war of 10s and 1s
    sig_polar, status_polar, type_polar = calculate_sigma([1.0, 10.0, 1.0, 10.0])
    assert sig_polar > 1.40
    assert type_polar == "polar"


def test_trimmed_mean():
    """Verify that extreme 1/10 troll scores are properly trimmed."""
    scores_with_trolls = [1.0, 9.0, 9.0, 9.0, 10.0, 9.0, 9.5, 1.0]
    trimmed = calculate_trimmed_mean(scores_with_trolls, trim_ratio=0.25)
    assert trimmed >= 9.0, f"Trimmed mean {trimmed} was excessively depressed by trolls"
