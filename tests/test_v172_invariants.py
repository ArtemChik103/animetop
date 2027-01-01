"""Invariants for v1.72.0: East-West 60-year flip audit + chart 27, Bangumi wave (+12 -> 3420 unique), GenreAdaptationMatrixPanel, fetch_mal_reviews_direct gzip fix, Filmarks year guard, 47 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v172_bangumi_wave_and_guards() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    assert len(bgm) >= 3420
    assert bgm["54703"]["bangumi_id"] == 424242
    assert bgm["53127"]["bangumi_id"] == 402128
    assert bgm["11977"]["bangumi_id"] == 25833
    assert bgm["11553"]["bangumi_id"] == 29139
    assert bgm["36286"]["bangumi_id"] == 225462
    assert bgm["22777"]["bangumi_id"] == 97045
    assert bgm["51318"]["bangumi_id"] == 375541
    assert bgm["57466"]["bangumi_id"] == 469104

    imp = json.loads((ROOT / "public" / "data" / "v172_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v172_audit_impact_v1"
    assert imp["newly_gained_bangumi_titles"] >= 10
    assert imp["newly_gained_anidb_titles"] == 0

    src = (ROOT / "scripts" / "fetch_mal_reviews_direct.py").read_text(encoding="utf-8")
    assert "compress_gz=True" in src


def test_v172_ew_flip_chart27_and_ui() -> None:
    ew = json.loads((ROOT / "public" / "data" / "east_west_decade_shift.json").read_text(encoding="utf-8"))
    assert ew["schema"] == "east_west_decade_shift_v1"
    assert ew["bootstrap_iters"] == 2000
    assert len(ew["by_decade"]) == 7
    assert ew["shift_2020s_vs_1990s_all"]["diff"] < -0.5

    chart = ROOT / "docs" / "release_v140" / "27_v172_east_west_decade_flip.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    assert (ROOT / "src" / "components" / "GenreAdaptationMatrixPanel.astro").exists()
    lab = (ROOT / "src" / "components" / "LabPage.astro").read_text(encoding="utf-8")
    assert "GenreAdaptationMatrixPanel" in lab
    assert 'id="genre-adaptation-matrix"' in lab


def test_v172_api_workflow_bundle_and_notebooks() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "east-west-decade-shift.json" in astro
    assert "v172-audit-impact.json" in astro
    assert astro_only.count("\n") < 660

    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_east_west_decade_shift.py" in wf

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "east_west_decade_shift.json" in bundle
    assert "v172_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        d = json.loads((ROOT / nb).read_text(encoding="utf-8"))
        assert all(cell.get("id") for cell in d["cells"])
        txt = json.dumps(d)
        assert "v172_audit_impact_report.json" in txt
        assert "east_west_decade_shift.json" in txt
