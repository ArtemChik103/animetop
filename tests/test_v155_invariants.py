"""Invariants for v1.55.0: Reading vs Anime inflation contrast, Studio x Genre specialization, Most Divisive report, charts 11-12, 20-resource bundle, and notebook."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v155_scientific_reports_schemas() -> None:
    inf = json.loads((ROOT / "public" / "data" / "reading_vs_anime_inflation_report.json").read_text(encoding="utf-8"))
    assert inf["schema"] == "reading_vs_anime_inflation_v1"
    assert inf["reading_total_dated"] >= 1000
    assert len(inf["reading_rows"]) == 5 and len(inf["anime_rows"]) == 7
    comp = inf["comparable_1990s_to_2020s"]
    assert comp["anilist"]["anime_1990s_to_2020s"] is not None
    assert comp["anilist"]["reading_1990s_to_2020s"] is not None
    assert comp["bangumi"]["anime_1990s_to_2020s"] > 0
    assert comp["bangumi"]["reading_1990s_to_2020s"] < 0
    assert comp["cqi"]["anime_1990s_to_2020s"] > 0
    assert comp["cqi"]["reading_1990s_to_2020s"] < 0

    spec = json.loads((ROOT / "public" / "data" / "studio_genre_specialization.json").read_text(encoding="utf-8"))
    assert spec["schema"] == "studio_genre_specialization_v1"
    assert spec["studios_count"] >= 70 and spec["pairs_count"] >= 700
    assert len(spec["studios"]) == spec["studios_count"]

    div = json.loads((ROOT / "public" / "data" / "most_divisive_report.json").read_text(encoding="utf-8"))
    assert div["schema"] == "most_divisive_v1"
    assert div["notable_count"] >= 1800
    assert len(div["east_cult_classics"]) >= 10
    assert len(div["west_favored_outliers"]) >= 10
    assert len(div["most_divisive_overall"]) >= 10


def test_v155_charts_bundle_and_notebook() -> None:
    for fname in ("11_studio_genre_specialization.png", "12_most_divisive_1960_2026.png"):
        p = ROOT / "docs" / "release_v140" / fname
        assert p.exists() and p.stat().st_size > 20_000

    bundle_src = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    for fname in (
        "reading_vs_anime_inflation_report.json",
        "studio_genre_specialization.json",
        "most_divisive_report.json",
    ):
        assert fname in bundle_src
    dp_path = ROOT / "dist_dataset" / "datapackage.json"
    if dp_path.exists():
        dp = json.loads(dp_path.read_text(encoding="utf-8"))
        assert re.match(r"^1\.(5\d|[6-9]\d)\.\d+$", dp["version"])
        assert len(dp["resources"]) >= 20

    assert (ROOT / "docs" / "PUBLISH_PACK_V155.md").exists()
    nb_raw = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.5\d", nb_raw)
    assert "reading_vs_anime_inflation_report.json" in nb_raw
    assert "studio_genre_specialization.json" in nb_raw
    assert "most_divisive_report.json" in nb_raw
