"""Preset weighting configurations for Honest CQI scoring lenses."""

from __future__ import annotations

from typing import Any, Dict

PRESET_CONFIGS: Dict[str, Dict[str, Any]] = {
    "curator": {
        "west_weight": 0.35, "east_weight": 0.65, "asymmetric": True,
        "passion_scale": 1.00, "peak_scale": 1.00, "niche_gamma": 0.28, "curatorial_cap": 0.36,
        "review_max_w": 0.28, "review_eb_k": 7.0, "review_cap": 0.30, "review_shrink_k": 3.0,
        "k_rank": 0.40, "cool_factor": 0.08,
    },
    "critics": {
        "west_weight": 0.25, "east_weight": 0.75, "asymmetric": True,
        "passion_scale": 1.22, "peak_scale": 1.22, "niche_gamma": 0.32, "curatorial_cap": 0.42,
        "review_max_w": 0.38, "review_eb_k": 6.0, "review_cap": 0.38, "review_shrink_k": 1.5,
        "k_rank": 0.30, "cool_factor": 0.05,
    },
    "reviews_first": {
        "west_weight": 0.40, "east_weight": 0.60, "asymmetric": True,
        "passion_scale": 0.85, "peak_scale": 0.85, "niche_gamma": 0.24, "curatorial_cap": 0.30,
        "review_max_w": 0.58, "review_eb_k": 4.0, "review_cap": 0.60, "review_shrink_k": 0.0,
        "k_rank": 0.35, "cool_factor": 0.06,
    },
    "hall_of_fame": {
        "west_weight": 0.50, "east_weight": 0.50, "asymmetric": False,
        "passion_scale": 0.0, "peak_scale": 0.0, "niche_gamma": 0.0, "curatorial_cap": 0.0,
        "review_max_w": 0.14, "review_eb_k": 16.0, "review_cap": 0.18, "review_shrink_k": 3.0,
        "k_rank": 1.25, "cool_factor": 0.14,
    },
}
