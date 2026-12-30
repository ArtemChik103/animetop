"""Invariants for v1.46.0: de-confounded 2-4y decay, franchise-dedup adaptation index, sitemap/robots, retro-2026 OG/a11y/E2E, and Ext v2.15.0."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_rating_decay_deconfounded_clean_cohort() -> None:
    d = json.loads((ROOT / "public" / "data" / "rating_decay_report.json").read_text(encoding="utf-8"))
    assert d["cohort_basis"] == "fixed_horizon_2_4y_chronological_2006_2019"
    m = d["oot_metrics"]
    assert d["oot_test_size"] >= 100
    assert m["ridge_rmse"] < m["zero_baseline_rmse"]
    assert m["ridge_rmse"] < m["const_mean_rmse"]
    assert m["centered_spearman_rho"] > 0.2
    p20 = d["post_2020_mixed_sort_diagnostic"]
    assert p20["n"] > 0 and "sort=suggested" in p20["sort_confounding_note"]


def test_studio_adaptation_franchise_dedup_and_axes() -> None:
    d = json.loads((ROOT / "public" / "data" / "studio_adaptation_index.json").read_text(encoding="utf-8"))
    dedup = d["studios_franchise_dedup"]
    assert d["franchise_dedup_pairs"] < d["total_paired_works"]
    assert len(dedup) >= 15
    assert any(row.get("axis_dz") for row in dedup)


def test_seo_sitemap_robots_and_extension_v215() -> None:
    assert (ROOT / "src" / "pages" / "sitemap.xml.ts").exists()
    robots = (ROOT / "public" / "robots.txt").read_text(encoding="utf-8")
    assert "sitemap.xml" in robots
    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 18, 0)
    sw = (ROOT / "extension" / "service-worker.js").read_text(encoding="utf-8")
    assert "rating-decay-report.json" in sw
    us = (ROOT / "extension" / "animetop-honest-cqi.user.js").read_text(encoding="utf-8")
    assert mf["version"] in us and "cachedDecayLookup" in us
