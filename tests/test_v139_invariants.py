"""Invariants for v1.39.0: gzipped review caches, load_json_or_gz helper, OG/poster sizing, arbitration lookup, and release post."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from animetop.core.io_utils import load_json_or_gz

BASE_DIR = Path(__file__).resolve().parent.parent


def test_load_json_or_gz_supports_gz_fallback(tmp_path: Path) -> None:
    raw = tmp_path / "sample.json"
    gz = tmp_path / "sample.json.gz"
    payload = {"ok": True, "n": 42}
    with gzip.open(gz, "wt", encoding="utf-8") as f:
        json.dump(payload, f)
    assert load_json_or_gz(raw) == payload
    assert load_json_or_gz(tmp_path / "missing.json", default=[]) == []


def test_redundant_uncompressed_review_caches_removed_and_gz_intact() -> None:
    data_dir = BASE_DIR / "data"
    for name in (
        "full_aggregated_reviews",
        "jikan_reviews_supplement",
        "mal_reviews_newest_cache",
        "reading_mal_reviews",
    ):
        assert not (data_dir / f"{name}.json").exists(), f"Redundant uncompressed {name}.json should be removed"
        gz_path = data_dir / f"{name}.json.gz"
        assert gz_path.exists() and gz_path.stat().st_size > 100_000, f"Missing valid {gz_path.name}"


def test_absa_arbitration_lookup_matches_report() -> None:
    report = json.loads((BASE_DIR / "public" / "data" / "absa_arbitration_report.json").read_text(encoding="utf-8"))
    lookup = json.loads((BASE_DIR / "public" / "data" / "absa_arbitration_lookup.json").read_text(encoding="utf-8"))
    assert len(lookup) >= report["anime_arbitrated"]
    for _mid, row in lookup.items():
        assert {"q", "g", "a", "m", "v"}.issubset(row.keys())
        assert row["v"] in {"gemini", "qwen", "tie"}


def test_v139_asset_compression_config_and_release_post() -> None:
    og_src = (BASE_DIR / "scripts" / "generate_og_cards.py").read_text(encoding="utf-8")
    assert ('(840, 441)' in og_src and '"q": 48' in og_src) or ('(960, 504)' in og_src and '"q": 52' in og_src)
    opt_src = (BASE_DIR / "scripts" / "optimize_dist_posters.py").read_text(encoding="utf-8")
    assert "w320q72" in opt_src and "320" in opt_src
    post = (BASE_DIR / "docs" / "RELEASE_POST_V140.md").read_text(encoding="utf-8")
    assert "17.8%" in post and "32.2%" in post and "KEEP_BALANCED_50_50" in post
