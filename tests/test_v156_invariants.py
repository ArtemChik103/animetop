"""Invariants for v1.56.0: length_format_report, charts 13-14, DuckDB share/markdown upgrades, astro-island externalization, and 21-resource bundle."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_length_format_report_schema() -> None:
    rep = json.loads((ROOT / "public" / "data" / "length_format_report.json").read_text(encoding="utf-8"))
    assert rep["schema"] == "length_format_effect_v1"
    assert rep["total_titles"] >= 3800
    assert len(rep["by_length_bucket"]) == 7
    assert len(rep["tv_episodes_by_decade"]) == 7
    svs = rep["standalone_vs_sequel"]
    assert svs["standalone"]["delta_mean"] > 0
    assert svs["sequel"]["delta_mean"] < 0
    assert svs["standalone"]["n"] + svs["sequel"]["n"] == rep["total_titles"]


def test_v156_charts_bundle_and_notebook() -> None:
    for fname in ("13_reading_vs_anime_trends.png", "14_length_and_format_effect.png"):
        p = ROOT / "docs" / "release_v140" / fname
        assert p.exists() and p.stat().st_size > 20_000

    assert (ROOT / "docs" / "store" / "habr_cover_780x440.png").exists()
    assert (ROOT / "docs" / "PUBLISH_PACK_V156.md").exists()

    bundle_src = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "length_format_report.json" in bundle_src
    dp_path = ROOT / "dist_dataset" / "datapackage.json"
    if dp_path.exists():
        dp = json.loads(dp_path.read_text(encoding="utf-8"))
        assert re.match(r"^1\.(5[6-9]|[6-9]\d)\.\d+$", dp["version"])
        assert len(dp["resources"]) >= 21

    nb_raw = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.56", nb_raw)
    assert "length_format_report.json" in nb_raw
