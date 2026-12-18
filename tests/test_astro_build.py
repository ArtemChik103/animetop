"""
Integration tests for Astro + Svelte 5 + Tailwind CSS static build.
Verifies bundle integrity, Svelte 5 island hydration, and presence of all CQI 4.0 data contracts.
"""

import os


def test_astro_dist_index_html_exists():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_html = os.path.join(base_dir, "dist", "index.html")
    assert os.path.exists(dist_html), "dist/index.html must exist after astro build"
    size = os.path.getsize(dist_html)
    assert size > 50000, "dist/index.html SSR bundle is unexpectedly tiny"
    assert size < 500000, f"dist/index.html SSR props bloated to {size} bytes"


def test_astro_dist_contains_cqi4_innovations():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_html = os.path.join(base_dir, "dist", "index.html")
    with open(dist_html, encoding="utf-8") as f:
        html = f.read()

    # Astro island markup + LCP poster preload
    assert "<astro-island" in html
    assert "App." in html
    assert 'rel="preload" as="image"' in html

    # Summer 2026 Core titles rendered in SSR table
    assert "Steel Ball Run" in html
    assert "Re:ZERO" in html
    assert "Bleach" in html

    # CQI 4.0 Mathematical concepts shipped in season JSON payload
    season_json = os.path.join(base_dir, "dist", "data", "collections", "season_2026_summer.json")
    with open(season_json, encoding="utf-8") as f:
        season_raw = f.read()
    # Honest CQI data schema checks (zero bloat)
    with open(season_json, encoding="utf-8") as f:
        season_raw = f.read()
    assert "cqi_rank" in season_raw
    assert "ci_95" in season_raw
    assert "sequel_info" in season_raw
    assert "score_histogram" in season_raw
    assert "observed_platforms" in season_raw
    assert "shap" in season_raw
    assert "bocpd_changepoint" not in season_raw
    assert "narrative_tda" not in season_raw


def test_export_assets_present_in_dist():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    xml_path = os.path.join(base_dir, "dist", "animetop_export.xml")
    json_path = os.path.join(base_dir, "dist", "animetop_export.json")

    assert os.path.exists(xml_path), "animetop_export.xml missing in dist"
    assert os.path.exists(json_path), "animetop_export.json missing in dist"


def test_astro_dist_contains_formula_modal():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_html = os.path.join(base_dir, "dist", "index.html")
    with open(dist_html, encoding="utf-8") as f:
        html = f.read()

    # The button is present in initial static SSR HTML
    assert "openFormulaBtn" in html
    assert "Методология CQI" in html

    # The FormulaModal client component is compiled into lazy split JS chunks
    astro_dir = os.path.join(base_dir, "dist", "_astro")
    js_files = [os.path.join(astro_dir, f) for f in os.listdir(astro_dir) if f.endswith(".js")]
    app_bundles = [p for p in js_files if os.path.basename(p).startswith("App.")]
    assert len(app_bundles) > 0, "App.*.js bundle missing in dist/_astro"

    all_js_content = "\n".join(open(p, encoding="utf-8", errors="ignore").read() for p in js_files)
    assert "Honest CQI" in all_js_content
    assert "onOpenFormula" in all_js_content
    # Ensure secondary views/modals are code-split out of the monolithic entry
    assert len(js_files) >= 5, f"Expected lazy code-split chunks in dist/_astro, found {len(js_files)}"


def test_astro_dist_contains_honest_cqi_features():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    season_json = os.path.join(base_dir, "dist", "data", "collections", "season_2026_summer.json")
    with open(season_json, encoding="utf-8") as f:
        season_raw = f.read()

    for key in ("cqi_rank", "ci_95", "sigma_age", "cooling_drift", "is_dpp_diverse_pick", "strategy_proof", "completion_ratio"):
        assert key in season_raw, f"Missing Honest CQI field '{key}' in dist Summer 2026 payload"

    for dead_key in ("evidential_uncertainty", "narrative_tda", "temporal_hypergraph", "aspect_copula", "abm_simulation"):
        assert dead_key not in season_raw, f"Dead math-washing field '{dead_key}' leaked into dist Summer 2026 payload"

    oot_report = os.path.join(base_dir, "dist", "data", "oot_ablation_report.json")
    assert os.path.exists(oot_report), "dist/data/oot_ablation_report.json missing"

    astro_dir = os.path.join(base_dir, "dist", "_astro")
    js_files = [os.path.join(astro_dir, f) for f in os.listdir(astro_dir) if f.endswith(".js")]
    bundle_content = "\n".join(open(p, encoding="utf-8", errors="ignore").read() for p in js_files)
    assert "1 запись на франшизу" in bundle_content
    assert "moulin_median" in bundle_content or "strategy_proof" in bundle_content


def test_dist_posters_pruned_and_favicon_present():
    import json

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_dir = os.path.join(base_dir, "dist")
    dist_posters_dir = os.path.join(dist_dir, "posters")
    public_posters_dir = os.path.join(base_dir, "public", "posters")

    assert os.path.exists(os.path.join(dist_dir, "favicon.svg")), "dist/favicon.svg must exist"
    assert not os.path.exists(
        os.path.join(dist_dir, "data", "anime_top50_enriched.json")
    ), "Duplicate dist/data/anime_top50_enriched.json should not be shipped"

    expected_posters = set()
    coll_dir = os.path.join(dist_dir, "data", "collections")
    for fname in os.listdir(coll_dir):
        if fname.endswith(".json"):
            with open(os.path.join(coll_dir, fname), encoding="utf-8") as f:
                for item in json.load(f):
                    poster = item.get("poster") or ""
                    if poster.startswith("posters/") or poster.startswith("/posters/"):
                        expected_posters.add(os.path.basename(poster))

    actual_dist_posters = set(os.listdir(dist_posters_dir))
    public_posters = set(os.listdir(public_posters_dir))

    assert expected_posters.issubset(actual_dist_posters)
    assert actual_dist_posters == expected_posters
    assert all(p.endswith(".webp") for p in actual_dist_posters), "Expected active dist/posters to be converted to .webp"
    assert len(public_posters) >= 2400
    assert len(actual_dist_posters) < 1000




