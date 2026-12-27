"""Deterministic unit tests for scripts/fetch_mal_reviews_direct.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import fetch_mal_reviews_direct as mod  # noqa: E402


def test_parse_mal_reviews_html_extracts_fields_and_reactions() -> None:
    reactions_json = json.dumps(
        {
            "icon": ["3", "4", "1"],
            "num": 6060,
            "count": ["1094", "241", "2685", "1767", "53", "201", "19"],
        }
    )
    html = f"""
    <html>
      <head><title>Frieren Reviews - MyAnimeList.net</title></head>
      <body>
        <div class="review-element" data-reactions='{reactions_json}'>
          <div class="username"><a href="/profile/Alice">Alice_99</a></div>
          <div class="update_at">Mar 24, 2024</div>
          <div class="tags">
            <div class="tag recommended">Recommended</div>
            <div class="tag">Well-written</div>
          </div>
          <div class="text">
            A contemplative fantasy masterpiece about grief and memory.
            <span class="js-hidden">The pacing and OST reinforce every quiet scene.</span>
            Read more
          </div>
          <div class="rating"><span class="num">10</span></div>
        </div>
        <div class="review-element">
          <div class="username"><a href="/profile/Bob">Bob_01</a></div>
          <div class="update_at">Jul 17, 2007</div>
          <div class="tags"><div class="tag">Preliminary</div></div>
          <div class="text">Strong finale arc with sharp character payoffs.</div>
          <div class="rating"><span class="num">9</span></div>
        </div>
        <div class="ml4 mb8"><a href="?p=2">More Reviews</a></div>
      </body>
    </html>
    """
    reviews, has_next, is_challenge = mod.parse_mal_reviews_html(html)
    assert is_challenge is False
    assert has_next is True
    assert len(reviews) == 2

    first = reviews[0]
    assert first["username"] == "Alice_99"
    assert first["date"] == "2024-03-24"
    assert first["score"] == 10.0
    assert first["source"] == "mal_direct"
    assert first["tags"] == ["Recommended", "Well-written"]
    assert "The pacing and OST reinforce every quiet scene." in first["text"]
    assert not first["text"].endswith("Read more")
    assert first["helpful_count"] == 6060
    assert first["reactions"] == {
        "nice": 1094,
        "love_it": 241,
        "funny": 2685,
        "confusing": 1767,
        "informative": 53,
        "well_written": 201,
        "creative": 19,
        "overall": 6060,
    }

    second = reviews[1]
    assert second["username"] == "Bob_01"
    assert second["date"] == "2007-07-17"
    assert second["score"] == 9.0
    assert second["helpful_count"] == 0
    assert second["reactions"] == {}
    assert second["tags"] == ["Preliminary"]


def test_parse_mal_reviews_html_detects_challenge_and_allows_word_in_review() -> None:
    challenge_html = "<html><head><title>Just a moment...</title></head><body>cf-challenge</body></html>"
    reviews, has_next, is_challenge = mod.parse_mal_reviews_html(challenge_html)
    assert is_challenge is True
    assert reviews == []
    assert has_next is False

    incapsula_html = "<html><body><script src='/_Incapsula_Resource?SWJIYLWA=1'></script></body></html>"
    assert mod.is_challenge_page(incapsula_html) is True

    legit_html = """
    <div class="review-element">
      <div class="username"><a>Reviewer</a></div>
      <div class="update_at">2026-01-10</div>
      <div class="text">Even a captcha joke in episode 4 made me laugh.</div>
      <div class="rating"><span class="num">8</span></div>
    </div>
    """
    reviews2, has_next2, is_challenge2 = mod.parse_mal_reviews_html(legit_html)
    assert is_challenge2 is False
    assert has_next2 is False
    assert len(reviews2) == 1
    assert reviews2[0]["date"] == "2026-01-10"


def test_funny_dominated_and_substantive_helpful_selection() -> None:
    from animetop.core.enricher_helpers import is_review_funny_dominated
    from build_absa_llm_cache import select_balanced_reviews

    meme_rev = {
        "score": 4.0,
        "text": "Meme review that went viral for jokes rather than analysis.",
        "helpful_count": 6060,
        "reactions": {
            "nice": 1094,
            "love_it": 241,
            "funny": 2685,
            "confusing": 1767,
            "informative": 53,
            "well_written": 201,
            "creative": 19,
            "overall": 6060,
        },
    }
    analytical_rev = {
        "score": 8.0,
        "text": "Thoughtful breakdown of pacing, direction, and leitmotifs.",
        "helpful_count": 1800,
        "reactions": {
            "nice": 900,
            "love_it": 300,
            "funny": 20,
            "confusing": 10,
            "informative": 350,
            "well_written": 200,
            "creative": 20,
            "overall": 1800,
        },
    }
    tiny_rev = {
        "score": 7.0,
        "text": "Tiny sample review with 1 funny reaction.",
        "helpful_count": 1,
        "reactions": {"funny": 1, "nice": 0, "overall": 1},
    }
    assert is_review_funny_dominated(meme_rev) is True
    assert is_review_funny_dominated(analytical_rev) is False
    assert is_review_funny_dominated(tiny_rev) is False
    assert is_review_funny_dominated({"is_funny_dominated": True}) is True

    filler = [
        {"score": 10.0, "text": f"Top praise review number {i} with solid details.", "helpful_count": 50}
        for i in range(2)
    ] + [
        {"score": 2.0, "text": f"Low critical review number {i} with flaws listed.", "helpful_count": 40}
        for i in range(2)
    ] + [
        {"score": 7.0, "text": f"Mid filler review number {i} discussing episodes.", "helpful_count": 10}
        for i in range(3)
    ]
    picked = select_balanced_reviews(filler + [meme_rev, analytical_rev])
    assert any("Thoughtful breakdown" in p for p in picked)
    assert not any("Meme review that went viral" in p for p in picked)


def test_attach_combined_reviews_prioritizes_mal_supp_and_marks_meme_copy(monkeypatch) -> None:
    from animetop.core import enricher_helpers as eh

    mal_meme = {
        "username": "Jokester",
        "score": 4.0,
        "date": "2024-03-24",
        "text": "Shared duplicate prefix review text about the fantasy world and pacing.",
        "helpful_count": 500,
        "reactions": {"funny": 300, "confusing": 100, "nice": 80, "overall": 480},
        "source": "mal_direct",
        "sort": "newest",
    }
    al_dup = {
        "username": "al:Someone",
        "score": 8.0,
        "date": "2024-04-01",
        "text": "Shared duplicate prefix review text about the fantasy world and pacing.",
        "source": "anilist",
    }
    al_unique = {
        "username": "al:Unique",
        "score": 9.0,
        "date": "2024-04-02",
        "text": "Unique AniList review praising music and background art.",
        "source": "anilist",
    }
    monkeypatch.setattr(eh, "_load_jikan_supplement_map_cached", lambda: {"999999": [mal_meme]})
    monkeypatch.setattr(
        eh,
        "_load_anilist_reviews_supplement_cached",
        lambda: {"reviews_by_mal": {"999999": [al_dup, al_unique]}},
    )

    item: dict = {"mal_id": 999999, "id": 999999}
    combined, scores, _extra, total = eh.attach_combined_reviews_detailed(item, {}, {}, "Test Anime")
    assert total == 2
    assert scores == [4.0, 9.0]
    assert combined[0]["source"] == "mal_direct"
    assert combined[0]["is_funny_dominated"] is True
    assert "is_funny_dominated" not in mal_meme
    assert combined[1]["source"] == "anilist"


def test_suggested_sort_excluded_from_quantitative_scoring(monkeypatch) -> None:
    from animetop.core import enricher_helpers as eh

    suggested_mal = {
        "username": "HotTake",
        "score": 2.0,
        "date": "2024-03-24",
        "text": "Polarizing suggested hot take review text.",
        "source": "mal_direct",
    }
    newest_mal = {
        "username": "ChronoUser",
        "score": 8.0,
        "date": "2026-10-01",
        "text": "Chronological unbiased newest review text.",
        "source": "mal_direct",
        "sort": "newest",
    }
    al_rev = {
        "username": "al:Viewer",
        "score": 9.0,
        "date": "2025-01-01",
        "text": "AniList viewer review text.",
        "source": "anilist",
    }
    assert eh.is_quantitative_review_sample(suggested_mal) is False
    assert eh.is_quantitative_review_sample(suggested_mal, complete_population=True) is True
    assert eh.is_quantitative_review_sample(newest_mal) is True
    assert eh.is_quantitative_review_sample(al_rev) is True

    monkeypatch.setattr(eh, "_load_mal_newest_map_cached", lambda: {})
    # 20 rows => incomplete page => suggested rows excluded
    monkeypatch.setattr(eh, "_load_jikan_supplement_map_cached", lambda: {"888888": [suggested_mal] * 19 + [newest_mal]})
    monkeypatch.setattr(eh, "_load_anilist_reviews_supplement_cached", lambda: {"reviews_by_mal": {"888888": [al_rev]}})
    item: dict = {"mal_id": 888888, "id": 888888}
    combined, scores, _extra, total = eh.attach_combined_reviews_detailed(item, {}, {}, "Bias Test")
    assert total == 2
    assert scores == [8.0, 9.0]
    assert [r["username"] for r in combined] == ["ChronoUser", "al:Viewer"]

    # <20 rows => complete MAL review population => kept cleanly
    monkeypatch.setattr(eh, "_load_jikan_supplement_map_cached", lambda: {"777777": [suggested_mal]})
    monkeypatch.setattr(eh, "_load_anilist_reviews_supplement_cached", lambda: {"reviews_by_mal": {}})
    item2: dict = {"mal_id": 777777, "id": 777777}
    combined2, scores2, _extra2, total2 = eh.attach_combined_reviews_detailed(item2, {}, {}, "Complete Pop")
    assert total2 == 1
    assert scores2 == [2.0]
    assert combined2[0]["username"] == "HotTake"


def test_eb_log_members_reactions_summary_and_poster_recovery(tmp_path: Path, monkeypatch) -> None:
    from animetop.core import cqi
    from animetop.core import enricher_helpers as eh

    assert cqi.compute_rev_eb_weight(5_000, k=3.0) == 0.0
    assert cqi.compute_rev_eb_weight(400_000, k=3.0) == 1.0
    w150 = cqi.compute_rev_eb_weight(150_000, k=3.0)
    assert 0.30 < w150 < 0.50

    res = cqi.calculate_cqi_honest(
        observed_platform_scores={"mal": 8.0, "anilist": 8.0},
        mal_score=8.0,
        review_mu=9.5,
        review_n_eff=20.0,
        review_shrink_k=3.0,
        members_root=5_000,
    )
    assert res["rev_shrink_w"] == 0.0
    assert res["rev_adj"] == 0.0
    assert res["rev_adj_raw"] > 0.0

    monkeypatch.setattr(
        eh,
        "_load_jikan_supplement_map_cached",
        lambda: {
            "55555": [
                {
                    "reactions": {
                        "nice": 10, "love_it": 2, "funny": 30, "confusing": 20,
                        "informative": 1, "well_written": 1, "creative": 0, "overall": 64,
                    }
                },
                {
                    "reactions": {
                        "nice": 20, "love_it": 5, "funny": 0, "confusing": 0,
                        "informative": 8, "well_written": 7, "creative": 2, "overall": 42,
                    }
                },
            ]
        },
    )
    summ = eh.summarize_mal_reactions(55555)
    assert summ is not None
    assert summ["overall"] == 106
    assert summ["meme_filtered"] == 1
    assert summ["reviews_with_rx"] == 2
    assert summ["buckets"]["well_written"] == 8

    # Poster auto-recovery from data/posters_archive/
    arch_dir = tmp_path / "data" / "posters_archive"
    pub_dir = tmp_path / "public" / "posters"
    arch_dir.mkdir(parents=True)
    pub_dir.mkdir(parents=True)
    (arch_dir / "998877.webp").write_bytes(b"RIFF" + b"0" * 800)
    monkeypatch.setattr(eh, "_BASE_DIR", str(tmp_path))
    item: dict = {"id": 998877, "poster": "/posters/998877.jpg"}
    eh.resolve_local_poster(item, copy_from_archive=False)
    assert item["poster"] == "/posters/998877.webp"
    assert not (pub_dir / "998877.webp").exists()
    eh.resolve_local_poster(item, copy_from_archive=True)
    assert (pub_dir / "998877.webp").exists()

