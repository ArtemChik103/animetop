"""Unit tests for CLI commands and scraper/parser modules."""

import argparse
import json
import os
import subprocess
import sys

from animetop.cli import cmd_export
from animetop.scraper.anilist_client import AniListClient
from animetop.scraper.bangumi_client import BangumiClient
from animetop.scraper.filmarks_parser import FilmarksParser
from animetop.scraper.review_parser import ReviewParser
from animetop.scraper.season_parser import SeasonParser


def test_cli_help_and_export_commands(tmp_path):
    src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
    env = {**os.environ, "PYTHONPATH": src_dir}
    proc = subprocess.run(
        [sys.executable, "-m", "animetop.cli", "--help"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert "AnimeTop" in proc.stdout
    assert "export" in proc.stdout

    sample = [
        {
            "id": 1001,
            "en": "Sample Show",
            "title": "Sample Show",
            "cqi": 8.912,
            "mal_score": 8.75,
            "rank": 1,
            "episodes_total": 12,
        }
    ]
    in_json = tmp_path / "sample.json"
    in_json.write_text(json.dumps(sample), encoding="utf-8")

    out_xml = tmp_path / "out.xml"
    cmd_export(argparse.Namespace(format="xml", data=str(in_json), output=str(out_xml)))
    xml_text = out_xml.read_text(encoding="utf-8")
    assert "<series_animedb_id>1001</series_animedb_id>" in xml_text
    assert "<my_score>0</my_score>" in xml_text
    assert "CQI: 8.912" in xml_text

    out_json = tmp_path / "out.json"
    cmd_export(argparse.Namespace(format="json", data=str(in_json), output=str(out_json)))
    assert json.loads(out_json.read_text(encoding="utf-8"))[0]["en"] == "Sample Show"


def test_review_and_season_parsers():
    reviews = [
        {"score": 1, "text": "Delayed again because of production delay hiatus"},
        {"score": 9, "text": "Outstanding character writing and direction throughout the season."},
    ]
    assert ReviewParser.is_schedule_biased(reviews[0]["text"], 1.0) is True
    assert ReviewParser.is_schedule_biased(reviews[1]["text"], 9.0) is False
    sanitized = ReviewParser.sanitize_reviews(reviews)
    assert len(sanitized) == 1
    assert ReviewParser.extract_scores(sanitized) == [9.0]

    html = """
    <div class="anime-seasonal-by-category">
      <div class="anime-header">TV (New)</div>
      <div class="seasonal-anime">
        <div class="title"><a href="https://myanimelist.net/anime/61316/ReZERO_4">Re:Zero kara Hajimeru</a></div>
        <span class="score">9.11</span>
        <span class="member">320K</span>
        <div class="info">Currently Airing (19/24 eps)</div>
        <span class="genre"><a>Drama</a></span>
        <span class="producer"><a>White Fox</a></span>
        <div class="synopsis">Subaru continues the journey.</div>
      </div>
    </div>
    """
    parsed = SeasonParser.parse_html(html)
    assert len(parsed) == 1
    assert parsed[0]["id"] == 61316
    assert parsed[0]["members"] == 320000
    assert parsed[0]["genres"] == ["Drama"]


def test_cross_platform_clients_parsing():
    anilist_raw = {
        "id": 21,
        "averageScore": 89,
        "popularity": 125000,
        "favourites": 9500,
        "reviews": {
            "pageInfo": {"total": 1},
            "nodes": [{"score": 90, "rating": 42, "summary": "Great", "body": "Solid arc", "user": {"name": "Alice"}}],
        },
    }
    al = AniListClient.parse_media_reviews(anilist_raw)
    assert al["score"] == 8.9
    assert al["reviews"][0]["user"] == "Alice"

    bgm_raw = {
        "total": 1,
        "data": [{"rate": 9, "comment": "神作 剧情紧凑", "user": {"nickname": "BgmUser"}}],
    }
    bgm = BangumiClient.parse_comments(bgm_raw, subject_id=42)
    assert bgm["reviews"][0]["score"] == 9.0
    assert "Шедевр" in bgm["reviews"][0]["text_ru"]

    fm_html = """
    <div class="p-mark">
      <span class="c-user-name">TokyoViewer</span>
      <span class="c-rating__score">4.7</span>
      <p class="p-mark__review">作画神でラストが最高でした</p>
    </div>
    """
    fm = FilmarksParser.parse_reviews_html(fm_html)
    assert len(fm) == 1
    assert fm[0]["score"] == 9.4
    assert "Божественная сакуга" in fm[0]["text_ru"]


def test_static_handler_gzip_and_cache_headers(tmp_path):
    import functools
    import gzip
    import threading
    import urllib.request

    from animetop.cli import _ReusableThreadingHTTPServer, _StaticDashboardHandler

    astro_dir = tmp_path / "_astro"
    astro_dir.mkdir()
    payload = "console.log('animetop');\n" * 120
    (astro_dir / "App.hash123.js").write_bytes(payload.encode("utf-8"))

    handler = functools.partial(_StaticDashboardHandler, directory=str(tmp_path))
    server = _ReusableThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/_astro/App.hash123.js",
            headers={"Accept-Encoding": "gzip"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            assert resp.headers.get("Content-Encoding") == "gzip"
            assert "immutable" in (resp.headers.get("Cache-Control") or "")
            assert "javascript" in (resp.headers.get("Content-Type") or "")
            decompressed = gzip.decompress(resp.read()).decode("utf-8")
            assert decompressed == payload
    finally:
        server.shutdown()
        server.server_close()
