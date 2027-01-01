"""Invariants for v1.69.0: minified Filmarks & collections_manifest caches, Lab bias panel, DuckDB presets, rev_adj sensitivity + chart 24, v169 audit impact, notebooks, 41 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v169_caches_minified_and_east_ceilings() -> None:
    fm_bytes = (ROOT / "data" / "filmarks_cache.json").read_bytes()
    assert fm_bytes.count(b"\n") == 0, "data/filmarks_cache.json must stay minified"
    assert "separators=" in (ROOT / "scripts" / "dedup_filmarks_cache.py").read_text(encoding="utf-8")

    cm_bytes = (ROOT / "public" / "data" / "collections_manifest.json").read_bytes()
    assert cm_bytes.count(b"\n") == 0, "public/data/collections_manifest.json must stay minified"
    assert "pretty=False" in (ROOT / "scripts" / "build_all_collections.py").read_text(encoding="utf-8")

    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    assert bgm.get("6209", {}).get("bangumi_id") == 709477
    assert bgm.get("6209", {}).get("score", 0) > 0

    imp = json.loads((ROOT / "public" / "data" / "v169_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v169_audit_impact_v1"
    assert imp["ensemble_dual_model_titles"] >= 3803
    assert imp["newly_gained_anidb_titles"] == 0
    assert "500: banned" in imp["anidb_canary_note"]


def test_v169_sensitivity_chart24_and_ui() -> None:
    rev = json.loads((ROOT / "public" / "data" / "rev_sensitivity_and_classic_gaps.json").read_text(encoding="utf-8"))
    assert rev["schema"] == "rev_sensitivity_and_classic_gaps_v1"
    assert set(rev["by_era"].keys()) == {"pre_2001", "2001_2009", "2010_2019", "2020_2026"}
    assert 0.85 <= rev["overall"]["spearman_rho"] <= 1.0
    assert len(rev["classic_pre2000_missing_top50"]) == 50

    chart = ROOT / "docs" / "release_v140" / "24_v169_rev_sensitivity_and_classic_gaps.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    assert (ROOT / "src" / "components" / "MissingPlatformBiasPanel.astro").exists()
    lab = (ROOT / "src" / "components" / "LabPage.astro").read_text(encoding="utf-8")
    assert "MissingPlatformBiasPanel" in lab
    assert 'id="missing-platform-bias"' in lab

    duck = (ROOT / "src" / "components" / "DuckDbSandbox.svelte").read_text(encoding="utf-8") + "\n" + (ROOT / "src" / "utils" / "duckDbPresets.js").read_text(encoding="utf-8")
    assert "missing_platform_ci" in duck
    assert "divisive_2020_2026" in duck
    assert "observed_platforms" in duck


def test_v169_api_workflow_bundle_and_notebooks() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "v169-audit-impact.json" in astro
    assert "rev-sensitivity-classic-gaps.json" in astro
    assert astro_only.count("\n") < 640

    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_classic_gap_and_rev_sensitivity.py" in wf

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "rev_sensitivity_and_classic_gaps.json" in bundle
    assert "v169_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        txt = (ROOT / nb).read_text(encoding="utf-8")
        assert "v169_audit_impact_report.json" in txt
        assert "rev_sensitivity_and_classic_gaps.json" in txt
