"""Regression tests verifying all P0/P1/P2 audit fixes while preserving curatorial soul."""

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

import animetop.core as core
from animetop.core.aspects import extract_aspect_profile_honest
from animetop.core.cqi import calculate_length_adjusted_retention
from animetop.core.deep_absa import DeepMultilingualABSA
from animetop.core.enricher_helpers import attach_combined_reviews_detailed
from animetop.core.kemeny_young import compute_kendall_w, kemeny_young_aggregate
from animetop.core.student_bayes import compute_robust_bayesian_summary
from animetop.generator.xml_exporter import generate_mal_xml


def test_core_all_exports_exist():
    for name in core.__all__:
        assert hasattr(core, name), f"Missing exported symbol in animetop.core: {name}"


def test_attach_combined_reviews_skips_empty_placeholder_and_aligns():
    item = {"id": 10190327, "mal_id": 61469, "en": "Steel Ball Run"}
    reviews_map = {
        10190327: {"id": 10190327, "reviews": [], "review_count": 0},
        61469: {
            "mal_id": 61469,
            "reviews": [
                {"username": "u1", "score": 9.0, "text": "Brilliant western race drama with incredible artwork."},
                {"username": "u2", "score": 8.0, "text": "Strong pacing and memorable main cast throughout."},
            ],
            "review_count": 2,
        },
    }
    hist_map = {
        "61469": {
            "reviews": [
                {"username": "u3", "score": 10.0, "text": "Classic historical manga adaptation masterpiece here."},
            ],
            "all_ratings": [10.0, 9.0, 7.0, 6.0],
            "total_parquet_reviews": 4,
        }
    }
    comb, comb_scores, extra_scores, total = attach_combined_reviews_detailed(item, reviews_map, hist_map, "Steel Ball Run")
    assert len(comb) == len(comb_scores) == 3
    assert len(extra_scores) == 3
    assert total == 6


def test_student_bayes_applies_centering_with_extra_scores_and_funny_not_outlier():
    revs = [
        {"username": "harsh", "text": "great direction", "is_funny_dominated": False},
        {"username": "harsh", "text": "amazing craft", "is_funny_dominated": False},
        {"username": "meme", "text": "lol", "is_funny_dominated": True},
    ]
    rb = {"global_mean": 7.5, "user_means": {"harsh": 6.0}}
    res = compute_robust_bayesian_summary(
        [8.5, 8.5, 8.5],
        reviews_data=revs,
        reviewer_baselines=rb,
        extra_scores=[8.5, 8.5],
    )
    assert res["centered_reviews_count"] == 2
    assert res["student_t_mean"] > 8.5
    # Funny review with exact consensus rating must NOT be flagged as rating outlier
    assert res["outlier_penalty_ratio"] == 0.0


def test_aspects_no_short_stem_false_positives():
    texts = [
        "The dragon flew over the castle near the flower field, flattering everyone. Goodbye!",
        "The dragon guarded the castle by the flower garden, flattering the crowd. Goodbye!",
        "The dragon burned the castle and flower beds, flattering the king. Goodbye!",
        "The dragon landed on the castle beside the flower gate, flattering us. Goodbye!",
        "The dragon slept in the castle under the flower tree, flattering all. Goodbye!",
        "The dragon roared at the castle over the flower ridge, flattering nobody. Goodbye!",
    ]
    prof = extract_aspect_profile_honest(texts, base_score=8.0, min_mentions=5)
    assert prof["mentions"]["pacing"] == 0
    assert prof["mentions"]["characters"] == 0


def test_deep_absa_word_boundaries_and_clause_scoped_irony():
    an = DeepMultilingualABSA()
    r = an.analyze_text("The hope stopped people who loved the plot")
    assert r["aspect_polarity"]["sound"] == 0.0
    r2 = an.analyze_text("Great animation, but 10/10 slideshow")
    assert r2["irony_detected"] is True
    assert r2["aspect_polarity"]["animation"] == 1.0


def test_kemeny_young_includes_anidb_and_kendall_w_common_subset():
    items = [
        {"id": "a", "mal_score": 8.0, "cultural": {"anilist": 8.0, "bangumi": 8.0, "anidb": 9.8}},
        {"id": "b", "mal_score": 8.2, "cultural": {"anilist": 8.2, "bangumi": 8.2, "anidb": 6.0}},
        {"id": "c", "mal_score": 8.5, "cultural": {"anilist": 8.5, "bangumi": 8.5}},
    ]
    res = kemeny_young_aggregate(items)
    assert "a" in res["ranks"] and "b" in res["ranks"] and "c" in res["ranks"]
    w = compute_kendall_w(["a", "b", "c"], {"mal": {"a": 8.0, "b": 8.2, "c": 8.5}, "anidb": {"a": 9.8, "b": 6.0}})
    assert 0.0 <= w <= 1.0


def test_xml_exporter_escapes_cdata_and_uses_mal_id_and_episodes():
    xml = generate_mal_xml([
        {"id": 999, "mal_id": 820, "en": "Bad ]]> Title", "category": "OVA", "episodes_total": 110, "cqi": 9.2, "rank": 1}
    ])
    assert "<series_animedb_id>820</series_animedb_id>" in xml
    assert "<series_episodes>110</series_episodes>" in xml
    assert "Bad  Title" in xml


def test_ongoing_low_completed_no_bonus():
    ret = calculate_length_adjusted_retention(
        completed=50, dropped=500, paused=100, current=20000, episodes_total=12, is_ongoing=True
    )
    assert ret["retention_adjustment"] <= 0.0


def test_cross_collection_zero_drift_invariants():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    coll_dir = os.path.join(base_dir, "public", "data", "collections")
    with open(os.path.join(coll_dir, "all_time_top100.json"), encoding="utf-8") as f:
        all_time = {
            (str(x.get("mal_id")), str(x.get("anilist_id"))): x
            for x in json.load(f)
        }
    checked = 0
    for fn in os.listdir(coll_dir):
        if not fn.endswith(".json") or fn == "all_time_top100.json":
            continue
        with open(os.path.join(coll_dir, fn), encoding="utf-8") as f:
            rows = json.load(f)
        for it in rows:
            key = (str(it.get("mal_id")), str(it.get("anilist_id")))
            if key in all_time:
                at = all_time[key]
                assert abs(float(it["cqi"]) - float(at["cqi"])) <= 0.005, (
                    f"CQI drift for {it['en']} between {fn} ({it['cqi']}) and all_time ({at['cqi']})"
                )
                for ax in ("plot", "animation", "sound", "characters", "pacing"):
                    v1 = (it.get("aspects") or {}).get(ax)
                    v2 = (at.get("aspects") or {}).get(ax)
                    if v1 is not None and v2 is not None:
                        assert abs(float(v1) - float(v2)) <= 0.02, (
                            f"Aspect {ax} drift for {it['en']} between {fn} ({v1}) and all_time ({v2})"
                        )
                checked += 1
    assert checked >= 100


def test_llm_absa_no_fake_10_mentions_and_filmarks_cleaned():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    at_path = os.path.join(base_dir, "public", "data", "collections", "all_time_top100.json")
    with open(at_path, encoding="utf-8") as f:
        items = json.load(f)
    llm_items = [x for x in items if x.get("absa_is_llm")]
    assert len(llm_items) >= 240
    for it in llm_items:
        for v in (it.get("aspect_mentions") or {}).values():
            assert v is None, f"Fake non-null mention count for LLM ABSA on {it['en']}: {v}"
    logh = next(x for x in items if x.get("mal_id") == 820)
    # Now backed by verified Filmarks detail match (銀河英雄伝説・本伝 第1期, 787 marks)
    assert logh["cultural"]["filmarks"] == 4.5


def test_funnel_deadzone_and_soft_cap():
    from animetop.core.franchise_dag import calculate_sequel_funnel_discount

    # Above deadzone_ratio=0.70 -> zero penalty
    d_hi, r_hi = calculate_sequel_funnel_discount(800_000, 1_000_000, alpha=0.10, is_sequel=True, max_discount=0.14, deadzone_ratio=0.70)
    assert d_hi == 0.0 and r_hi == 0.8

    # Deep funnel capped cleanly at 0.14 for soft presets
    d_deep, _ = calculate_sequel_funnel_discount(100_000, 1_000_000, alpha=0.10, is_sequel=True, max_discount=0.14, deadzone_ratio=0.70)
    assert d_deep == 0.14

    # Strict HoF (deadzone=1.0, alpha=0.18) still penalizes
    d_hof, _ = calculate_sequel_funnel_discount(800_000, 1_000_000, alpha=0.18, is_sequel=True, max_discount=0.35, deadzone_ratio=1.0)
    assert d_hof > 0.02


def test_filmarks_votes_gate_rejects_under_20_when_parsed():
    from animetop.core.enricher_helpers import resolve_observed_cross_platform_scores

    scores_low, obs_low, _ = resolve_observed_cross_platform_scores(
        {}, 8.0, filmarks_entry={"score": 4.9, "votes": 7}
    )
    assert scores_low["filmarks"] is None
    assert "filmarks" not in obs_low

    scores_ok, obs_ok, _ = resolve_observed_cross_platform_scores(
        {}, 8.0, filmarks_entry={"score": 4.2, "votes": 1500}
    )
    assert scores_ok["filmarks"] == 4.2
    assert "filmarks" in obs_ok


def test_tropes_inference_and_ru_title_resolution():
    from animetop.core.tropes import infer_tropes_from_item, resolve_ru_title

    tropes = infer_tropes_from_item(
        genres=["Action", "Fantasy", "Ecchi"],
        en_title="Overpowered Isekai Academy",
        synopsis="Reincarnated into another world with an overpowered cheat skill at a magic academy.",
        al_tags=["Isekai", "Harem", "Magic", "School"],
    )
    assert "isekai_cheat" in tropes
    assert "harem_fanservice" in tropes
    assert "magic_school" in tropes

    ru = resolve_ru_title(5114, "Fullmetal Alchemist: Brotherhood", "Fullmetal Alchemist: Brotherhood", ru_cache={"5114": "Стальной алхимик: Братство"})
    assert ru == "Стальной алхимик: Братство"


def test_reviews_first_preset_timeline_and_ru_titles_in_output():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    at_path = os.path.join(base_dir, "public", "data", "collections", "all_time_top100.json")
    with open(at_path, encoding="utf-8") as f:
        items = json.load(f)
    assert all("reviews_first" in (it.get("preset_scores") or {}) for it in items)
    with_tl = sum(1 for it in items if len(it.get("rating_timeline") or []) >= 2)
    assert with_tl >= 100, f"Expected >=100 All-Time titles with multi-year rating_timeline, got {with_tl}"
    with_ru = sum(1 for it in items if it.get("ru") and it["ru"].strip() != it.get("en", "").strip())
    assert with_ru >= 200, f"Expected >=200 All-Time titles with canonical RU title, got {with_ru}"
    with_tropes = sum(1 for it in items if len(it.get("tropes") or []) > 0)
    assert with_tropes >= 15, f"Expected >=15 All-Time titles with inferred tropes, got {with_tropes}"


def test_v14_classic_eras_tropes_and_global_catalog():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    coll_dir = os.path.join(base_dir, "public", "data", "collections")
    for fname, min_cnt in (("era_2010s.json", 50), ("era_2000s.json", 30), ("era_1980_1999.json", 20)):
        p = os.path.join(coll_dir, fname)
        assert os.path.exists(p), f"Missing classic era collection: {fname}"
        rows = json.load(open(p, encoding="utf-8"))
        assert len(rows) >= min_cnt, f"{fname}: expected >={min_cnt}, got {len(rows)}"

    cat = json.load(open(os.path.join(base_dir, "public", "data", "catalog_index.json"), encoding="utf-8"))
    with_ru = sum(1 for x in cat if x.get("ru") and any("\u0400" <= ch <= "\u04ff" for ch in x["ru"]))
    with_tropes = sum(1 for x in cat if len(x.get("tropes") or []) > 0)
    with_tags = sum(1 for x in cat if len(x.get("tags_top") or []) > 0)
    assert with_ru >= int(len(cat) * 0.92), f"Expected >=92% Cyrillic RU titles, got {with_ru}/{len(cat)}"
    assert with_tropes >= 250, f"Expected rich vibes/tropes across catalog, got {with_tropes}/{len(cat)}"
    assert with_tags >= 400, f"Expected AniList tags_top across catalog, got {with_tags}/{len(cat)}"


def test_zero_synthetic_legacy_reviews_anywhere():
    """Guardrail against regression of legacy hardcoded review names/templates in scripts, data, ABSA cache, or public."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    banned = ("SpinMaster99", "GyroGoggles", "MangaPurist_Diego", "famous pizza", "japanese traveler")
    for rel in (
        os.path.join("scripts", "apply_episodes_data_driven.py"),
        os.path.join("data", "full_aggregated_reviews.json"),
        os.path.join("data", "full_aggregated_reviews.json.gz"),
        os.path.join("data", "absa_llm_cache.json"),
        os.path.join("public", "data", "collections", "season_2026_summer.json"),
        os.path.join("public", "data", "collections", "all_time_top100.json"),
    ):
        fpath = os.path.join(base_dir, rel)
        if not os.path.exists(fpath):
            continue
        if fpath.endswith(".gz"):
            import gzip

            txt = gzip.open(fpath, "rt", encoding="utf-8", errors="ignore").read().lower()
        else:
            txt = open(fpath, encoding="utf-8", errors="ignore").read().lower()
        for token in banned:
            assert token.lower() not in txt, f"Banned synthetic review token '{token}' found in {rel}"


def test_oot_report_has_bootstrap_cis_and_honest_tradeoff():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rep = json.load(open(os.path.join(base_dir, "public", "data", "oot_ablation_report.json"), encoding="utf-8"))
    pp = rep.get("production_prior_oot") or {}
    assert "constant_mean_rmse" in pp and "rmse_delta_vs_loo_prior" in pp and "tradeoff_note" in pp
    ch = rep.get("connoisseur_holdout_benchmark") or {}
    b = (ch.get("all_titles") or {}).get("bootstrap_2000") or {}
    for k in ("west_plus_rev_vs_mal", "west_plus_rev_vs_west_avg", "mal_plus_rev_vs_mal", "west_plus_editorial_vs_mal"):
        assert k in b and "ci95_low" in b[k] and "ci95_high" in b[k], f"Missing bootstrap CI for {k}"
    assert "niche_under_400k" in ch and "editorial_note" in ch
