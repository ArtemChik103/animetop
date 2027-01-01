"""Invariants for v1.71.0: Bangumi mismatch repairs & blockbuster recoveries (3408 unique), genre_adaptation_matrix + chart 26, StudioSourceSelectionPanel, DuckDB presets, 45 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v171_bangumi_repairs_and_blockbusters() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    assert len(bgm) >= 3408
    # Repaired collisions
    assert bgm["9488"]["bangumi_id"] == 29413
    assert bgm["37348"]["bangumi_id"] == 238004
    assert bgm["31733"]["bangumi_id"] == 147683
    assert bgm["17875"]["bangumi_id"] == 65565
    assert bgm["13267"]["bangumi_id"] == 46703
    assert bgm["10378"]["bangumi_id"] == 18004
    assert bgm["39355"]["bangumi_id"] == 276051
    assert bgm["18523"]["bangumi_id"] == 69165
    assert bgm["39565"]["bangumi_id"] == 278429
    assert "43683" not in bgm
    assert "10020" not in bgm
    assert "2303" not in bgm
    # Blockbuster recoveries
    assert bgm["42203"]["bangumi_id"] == 316247
    assert bgm["11577"]["bangumi_id"] == 23119
    assert bgm["11981"]["bangumi_id"] == 44693
    assert bgm["51367"]["bangumi_id"] == 375913
    assert bgm["15051"]["bangumi_id"] == 49294

    imp = json.loads((ROOT / "public" / "data" / "v171_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v171_audit_impact_v1"
    assert imp["newly_gained_bangumi_titles"] >= 28
    assert imp["repaired_bangumi_collisions"] >= 9
    assert imp["newly_gained_anidb_titles"] == 0


def test_v171_genre_matrix_chart26_and_ui() -> None:
    gm = json.loads((ROOT / "public" / "data" / "genre_adaptation_matrix.json").read_text(encoding="utf-8"))
    assert gm["schema"] == "genre_adaptation_matrix_v1"
    assert gm["bootstrap_iters"] == 2000
    assert len(gm["by_genre"]) >= 15
    assert len(gm["by_source_category"]) >= 4

    chart = ROOT / "docs" / "release_v140" / "26_v171_genre_adaptation_matrix.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    assert (ROOT / "src" / "components" / "StudioSourceSelectionPanel.astro").exists()
    lab = (ROOT / "src" / "components" / "LabPage.astro").read_text(encoding="utf-8")
    assert "StudioSourceSelectionPanel" in lab
    assert 'id="studio-source-selection"' in lab

    duck = (ROOT / "src" / "components" / "DuckDbSandbox.svelte").read_text(encoding="utf-8") + "\n" + (ROOT / "src" / "utils" / "duckDbPresets.js").read_text(encoding="utf-8")
    assert "pre2000_classic_gaps" in duck
    assert "studio_adaptation_pairs" in duck


def test_v171_api_workflow_bundle_and_notebooks() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "genre-adaptation-matrix.json" in astro
    assert "v171-audit-impact.json" in astro
    assert astro_only.count("\n") < 650

    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_genre_adaptation_matrix.py" in wf

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "genre_adaptation_matrix.json" in bundle
    assert "v171_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        d = json.loads((ROOT / nb).read_text(encoding="utf-8"))
        assert all(cell.get("id") for cell in d["cells"])
        txt = json.dumps(d)
        assert "v171_audit_impact_report.json" in txt
        assert "genre_adaptation_matrix.json" in txt
