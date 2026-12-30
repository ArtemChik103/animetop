"""
Integration tests for Astro + Svelte 5 + Tailwind CSS static build.
Verifies bundle integrity, Svelte 5 island hydration, and presence of all CQI 4.0 data contracts.
"""

import json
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

    # Honest CQI fields in slim collections_lite JSON + lazy modal-only fields in /api/v1/anime/{id}.json
    season_json = os.path.join(base_dir, "dist", "data", "collections_lite", "season_2026_summer.json")
    with open(season_json, encoding="utf-8") as f:
        season_raw = f.read()
    assert "cqi_rank" in season_raw
    assert "ci_95" in season_raw
    assert "sequel_info" in season_raw
    assert "observed_platforms" in season_raw
    assert "bocpd_changepoint" not in season_raw
    assert "narrative_tda" not in season_raw
    # Heavy modal-only fields are served lazily via /api/v1/anime/{id}.json
    sample_detail = os.path.join(base_dir, "dist", "api", "v1", "anime", "5114.json")
    with open(sample_detail, encoding="utf-8") as f:
        detail_raw = f.read()
    assert "score_histogram" in detail_raw
    assert "shap" in detail_raw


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

    # The button is present in initial static SSR HTML (EN root default, RU at /ru/)
    assert "openFormulaBtn" in html
    assert "Methodology" in html
    ru_html = open(os.path.join(base_dir, "dist", "ru", "index.html"), encoding="utf-8").read()
    assert "Методология CQI" in ru_html

    # The FormulaModal client component is compiled into lazy split JS chunks
    astro_dir = os.path.join(base_dir, "dist", "_astro")
    js_files = [os.path.join(astro_dir, f) for f in os.listdir(astro_dir) if f.endswith(".js")]
    app_bundles = [p for p in js_files if os.path.basename(p).startswith("App.")]
    assert len(app_bundles) > 0, "App.*.js bundle missing in dist/_astro"

    all_js_content = "\n".join(open(p, encoding="utf-8", errors="ignore").read() for p in js_files)
    assert "Honest CQI" in all_js_content
    assert "onOpenFormula" in all_js_content
    # Ensure secondary views/modals are code-split out of the monolithic entry and stay slim
    assert len(js_files) >= 5, f"Expected lazy code-split chunks in dist/_astro, found {len(js_files)}"
    modal_chunks = [p for p in js_files if os.path.basename(p).startswith("AnimeModal")]
    assert modal_chunks, "AnimeModal*.js chunk missing in dist/_astro"
    for mp in modal_chunks:
        sz = os.path.getsize(mp)
        assert sz < 180_000, f"AnimeModal chunk bloated to {sz} bytes (expected < 180 KB after lazy API split)"
    oversized = [(os.path.basename(p), os.path.getsize(p)) for p in js_files if os.path.getsize(p) >= 180_000]
    assert not oversized, f"Oversized JS chunks in dist/_astro (>=180 KB): {oversized}"


def test_astro_dist_contains_honest_cqi_features():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    season_json = os.path.join(base_dir, "dist", "data", "collections_lite", "season_2026_summer.json")
    with open(season_json, encoding="utf-8") as f:
        season_raw = f.read()

    for key in ("cqi_rank", "ci_95", "sigma_age", "cooling_drift", "is_dpp_diverse_pick", "completion_ratio"):
        assert key in season_raw, f"Missing Honest CQI field '{key}' in dist Summer 2026 lite payload"
    # Verify strategy_proof stays intact in public source collection / API detail
    src_summer = os.path.join(base_dir, "public", "data", "collections", "season_2026_summer.json")
    with open(src_summer, encoding="utf-8") as f:
        assert "strategy_proof" in f.read()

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
    coll_dir = os.path.join(dist_dir, "data", "collections_lite")
    assert not os.path.exists(os.path.join(dist_dir, "data", "collections")), "Duplicate dist/data/collections/ must be stripped"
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
    # Active public posters remain available after archiving unused candidate JPGs (#13)
    assert len(public_posters) >= 500
    assert len(actual_dist_posters) < 4000


def test_static_seo_anime_pages_generated():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_dir = os.path.join(base_dir, "dist")
    anime_dir = os.path.join(dist_dir, "anime")
    assert os.path.isdir(anime_dir), "dist/anime directory must exist after astro build"
    pages = [
        d for d in os.listdir(anime_dir)
        if os.path.isfile(os.path.join(anime_dir, d, "index.html"))
    ]
    assert len(pages) >= 500, f"Expected >=500 static SEO /anime/[id] pages, got {len(pages)}"
    sample_html = open(os.path.join(anime_dir, "820", "index.html"), encoding="utf-8").read()
    assert 'property="og:title"' in sample_html
    assert 'property="og:description"' in sample_html
    assert 'property="og:image"' in sample_html
    assert 'application/ld+json' in sample_html
    assert 'AggregateRating' in sample_html
    assert ".webp" in sample_html
    assert "Legend of the Galactic Heroes" in sample_html
    assert "Similar" in sample_html
    ru_sample_html = open(os.path.join(dist_dir, "ru", "anime", "820", "index.html"), encoding="utf-8").read()
    assert "Легенда о героях Галактики" in ru_sample_html
    assert "Похожие по 5D-профилю" in ru_sample_html

    # Check global catalog, franchises, creators, lab, embed, badge, RSS feed, sitemap, robots, and PWA manifest/SW
    assert os.path.isfile(os.path.join(dist_dir, "catalog", "index.html"))
    cat_size = os.path.getsize(os.path.join(dist_dir, "catalog", "index.html"))
    assert cat_size < 700_000, f"Expected lean /catalog/ HTML (<700 KB), got {cat_size} bytes"
    assert os.path.isfile(os.path.join(dist_dir, "franchises", "index.html"))
    fr_size = os.path.getsize(os.path.join(dist_dir, "franchises", "index.html"))
    assert fr_size < 300_000, f"Expected slim /franchises/ HTML (<300 KB, down from 824 KB), got {fr_size} bytes"
    assert os.path.isfile(os.path.join(dist_dir, "data", "franchises_index.json"))
    assert os.path.isfile(os.path.join(dist_dir, "creators", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "lab", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "versus", "index.html"))
    assert os.path.getsize(os.path.join(dist_dir, "versus", "index.html")) < 150_000, "Expected slim /versus/ HTML"
    assert os.path.isfile(os.path.join(dist_dir, "tierlist", "index.html"))
    assert os.path.getsize(os.path.join(dist_dir, "tierlist", "index.html")) < 150_000, "Expected slim /tierlist/ HTML"
    assert os.path.isfile(os.path.join(dist_dir, "explore", "index.html"))
    assert os.path.getsize(os.path.join(dist_dir, "explore", "index.html")) < 150_000, "Expected slim /explore/ HTML"
    assert os.path.isfile(os.path.join(dist_dir, "index.html"))
    assert 'lang="en"' in open(os.path.join(dist_dir, "index.html"), encoding="utf-8").read()
    assert os.path.isfile(os.path.join(dist_dir, "ru", "index.html"))
    assert 'lang="ru"' in open(os.path.join(dist_dir, "ru", "index.html"), encoding="utf-8").read()
    assert os.path.isfile(os.path.join(dist_dir, "en", "index.html"))
    assert 'http-equiv="refresh"' in open(os.path.join(dist_dir, "en", "index.html"), encoding="utf-8").read()
    assert os.path.isfile(os.path.join(dist_dir, "ru", "catalog", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "ru", "anime", "820", "index.html"))
    for hub in ("franchises", "creators", "lab", "versus", "tierlist", "explore", "developers"):
        p_en = os.path.join(dist_dir, hub, "index.html")
        p_ru = os.path.join(dist_dir, "ru", hub, "index.html")
        p_redir = os.path.join(dist_dir, "en", hub, "index.html")
        assert os.path.isfile(p_en) and 'lang="en"' in open(p_en, encoding="utf-8").read(), f"/{hub}/ must declare lang='en'"
        assert os.path.isfile(p_ru) and 'lang="ru"' in open(p_ru, encoding="utf-8").read(), f"/ru/{hub}/ must declare lang='ru'"
        assert os.path.isfile(p_redir) and 'http-equiv="refresh"' in open(p_redir, encoding="utf-8").read(), f"Missing /en/{hub}/ redirect"
    assert os.path.isfile(os.path.join(dist_dir, "developers", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "privacy", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "ru", "privacy", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "insights", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "ru", "insights", "index.html"))
    assert 'lang="en"' in open(os.path.join(dist_dir, "insights", "index.html"), encoding="utf-8").read()
    assert 'lang="ru"' in open(os.path.join(dist_dir, "ru", "insights", "index.html"), encoding="utf-8").read()
    assert 'lang="en"' in open(os.path.join(dist_dir, "privacy", "index.html"), encoding="utf-8").read()
    assert 'lang="ru"' in open(os.path.join(dist_dir, "ru", "privacy", "index.html"), encoding="utf-8").read()
    assert os.path.isfile(os.path.join(dist_dir, "llms.txt"))
    assert "Honest CQI" in open(os.path.join(dist_dir, "llms.txt"), encoding="utf-8").read()
    assert os.path.isfile(os.path.join(base_dir, "src", "data", "liveFormulaStats.js"))
    assert os.path.isfile(os.path.join(dist_dir, "embed", "820", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "en", "embed", "820", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "og", "reading.jpg"))
    assert os.path.isdir(os.path.join(dist_dir, "og", "reading"))
    assert os.path.isfile(os.path.join(dist_dir, "badge", "820.svg"))
    assert os.path.isfile(os.path.join(dist_dir, "feed.xml"))
    assert os.path.isfile(os.path.join(dist_dir, "feed-gems.xml"))
    assert os.path.isfile(os.path.join(dist_dir, "data", "staff_search.json"))
    assert os.path.isfile(os.path.join(dist_dir, "sitemap.xml"))
    assert os.path.isfile(os.path.join(dist_dir, "robots.txt"))
    assert os.path.isfile(os.path.join(dist_dir, "manifest.webmanifest"))
    assert os.path.isfile(os.path.join(dist_dir, "sw.js"))
    cat_lite = os.path.join(dist_dir, "data", "catalog_lite.json")
    assert os.path.isfile(cat_lite) and os.path.getsize(cat_lite) < 3_850_000, "catalog_lite.json missing or bloated"
    cat_text = os.path.join(dist_dir, "data", "catalog_text.json")
    assert os.path.isfile(cat_text) and os.path.getsize(cat_text) < 2_500_000, "catalog_text.json missing or bloated"
    search_idx = os.path.join(dist_dir, "data", "search_index.json")
    assert os.path.isfile(search_idx) and os.path.getsize(search_idx) < 1_200_000, "search_index.json missing or bloated"
    assert os.path.isfile(os.path.join(dist_dir, "reading", "creators", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "en", "reading", "creators", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "reading", "embed", "31706", "index.html"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "retro-2026.json"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "reading-creators.json"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "winter-2027-lookup.json"))
    for new_route in ("reading", "dna", "winter-2027"):
        en_r = os.path.join(dist_dir, new_route, "index.html")
        ru_r = os.path.join(dist_dir, "ru", new_route, "index.html")
        assert os.path.isfile(en_r) and 'lang="en"' in open(en_r, encoding="utf-8").read(), f"Missing/bad /{new_route}/"
        assert os.path.isfile(ru_r) and 'lang="ru"' in open(ru_r, encoding="utf-8").read(), f"Missing/bad /ru/{new_route}/"
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "reading.json"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "reading-summary.json"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "openapi.json"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "catalog.csv"))
    assert os.path.isfile(os.path.join(dist_dir, "api", "v1", "catalog.parquet"))
    for themed_file in (
        "movies_top50.json",
        "niche_gems_top50.json",
        "donghua_top30.json",
        "short_gems.json",
        "psych_mystery.json",
        "scifi_cyberpunk.json",
        "sports_top.json",
        "iyashikei_top.json",
    ):
        assert os.path.isfile(os.path.join(dist_dir, "data", "collections_lite", themed_file)), f"Missing {themed_file}"
    assert os.path.isfile(os.path.join(dist_dir, "data", "collections_lite", "year_2019.json"))
    manifest_data = json.load(open(os.path.join(dist_dir, "data", "collections_manifest.json"), encoding="utf-8"))
    assert len(manifest_data) >= 24, f"Expected >=24 collections, got {len(manifest_data)}"
    # Verify pure themed shelves & zero MV/promo leaks
    iya_top = json.load(open(os.path.join(dist_dir, "data", "collections_lite", "iyashikei_top.json"), encoding="utf-8"))
    assert all("Sports" not in (x.get("genres") or []) and "Action" not in (x.get("genres") or []) for x in iya_top[:10])
    # Ensure build-time-only 9+ MB catalog_index.json is stripped from deployed dist/data/
    assert not os.path.exists(os.path.join(dist_dir, "data", "catalog_index.json")), "catalog_index.json should not be deployed in dist/data/"
    cat_lite = json.load(open(os.path.join(dist_dir, "data", "catalog_lite.json"), encoding="utf-8"))
    assert all("ct" in x and "confidence_score" in x for x in cat_lite[:20])
    assert all(str(x.get("mal_id") or x.get("id")) not in {"55016", "42984", "60988", "10204080", "58477"} for x in cat_lite)
    home_html = open(os.path.join(dist_dir, "index.html"), encoding="utf-8").read()
    assert 'rel="canonical"' in home_html and 'property="og:url"' in home_html and 'hreflang="en"' in home_html
    sm = open(os.path.join(dist_dir, "sitemap.xml"), encoding="utf-8").read()
    for path_seg in ("/ru/", "/catalog/", "/ru/catalog/", "/reading/", "/ru/reading/", "/reading/30002/", "/retro-2026/", "/ru/retro-2026/", "/dna/", "/ru/dna/", "/winter-2027/", "/ru/winter-2027/", "/insights/", "/ru/insights/", "/franchises/", "/creators/", "/lab/", "/versus/", "/tierlist/", "/explore/", "/developers/", "/privacy/", "/ru/privacy/", "/anime/820/", "/ru/anime/820/"):
        assert path_seg in sm, f"{path_seg} missing from sitemap.xml"
    # Ensure zero dead .jpg poster refs and zero double base prefixes in built HTML/JS/JSON
    import re
    for check_rel in (
        "index.html",
        os.path.join("catalog", "index.html"),
        os.path.join("franchises", "index.html"),
        os.path.join("versus", "index.html"),
        os.path.join("developers", "index.html"),
        os.path.join("anime", "820", "index.html"),
    ):
        txt = open(os.path.join(dist_dir, check_rel), encoding="utf-8").read()
        assert "/animetop/animetop/" not in txt, f"Double base prefix found in {check_rel}"
        assert not re.search(r"/posters/\d+\.jpg", txt), f"Dead .jpg poster ref found in {check_rel}"

    # Check Static JSON API v1 endpoints
    api_dir = os.path.join(dist_dir, "api", "v1")
    for fname in ("index.json", "catalog.json", "top50.json", "lookup.json", "anilist-lookup.json", "east-lookup.json", "summary.json"):
        assert os.path.isfile(os.path.join(api_dir, fname)), f"Missing API v1 endpoint: {fname}"
    pkg_version = json.load(open(os.path.join(base_dir, "package.json"), encoding="utf-8")).get("version")
    summary_data = json.load(open(os.path.join(api_dir, "summary.json"), encoding="utf-8"))
    assert summary_data.get("version") == pkg_version and summary_data.get("titles_count", 0) >= 950
    openapi_data = json.load(open(os.path.join(api_dir, "openapi.json"), encoding="utf-8"))
    assert openapi_data.get("info", {}).get("version") == pkg_version
    east_l = json.load(open(os.path.join(api_dir, "east-lookup.json"), encoding="utf-8"))
    assert len(east_l.get("bangumi") or {}) >= 400
    assert len(east_l.get("anidb") or {}) >= 350
    assert len(east_l.get("filmarks") or {}) >= 300
    assert os.path.isfile(os.path.join(api_dir, "anime", "820.json"))
    lookup = json.load(open(os.path.join(api_dir, "lookup.json"), encoding="utf-8"))
    assert "820" in lookup and "cqi" in lookup["820"] and "ps" in lookup["820"]
    al_lookup = json.load(open(os.path.join(api_dir, "anilist-lookup.json"), encoding="utf-8"))
    assert len(al_lookup) >= len(lookup) - 5, f"Expected near-100% AniList->MAL mappings, got {len(al_lookup)}/{len(lookup)}"
    assert al_lookup.get("154587") == "52991"  # Frieren AniList -> MAL

    # Check generated 840x441 OpenGraph cards (JPG section banners + WebP per-title cards)
    og_dir = os.path.join(dist_dir, "og")
    for fname in ("home.jpg", "catalog.jpg", "franchises.jpg", "820.webp"):
        p = os.path.join(og_dir, fname)
        assert os.path.isfile(p) and os.path.getsize(p) > 8_000, f"Missing or tiny OG card: {fname}"




