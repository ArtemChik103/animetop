"""Invariants for v1.70.0: 1M->2M ABSA 3807, pre-2000 Bangumi & Filmarks rescues, studio source-selection bias + chart 25, RevAdjSensitivityPanel, Ext v2.24.0, release_charts_common split, normalized notebooks, 43 resources."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v170_east_rescues_and_absa_ensemble() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    assert bgm["45"]["bangumi_id"] == 2712
    assert "4664" not in bgm
    assert bgm["1095"]["bangumi_id"] == 9979
    assert bgm["324"]["bangumi_id"] == 8484
    assert bgm["185"]["bangumi_id"] == 8290
    assert bgm["2761"]["bangumi_id"] == 23304
    assert bgm["949"]["bangumi_id"] == 769
    assert bgm["1002"]["bangumi_id"] == 768
    assert bgm["531"]["bangumi_id"] == 5435

    fm = json.loads((ROOT / "data" / "filmarks_cache.json").read_text(encoding="utf-8"))
    assert fm["1030"]["votes"] >= 90000 and fm["1030"]["score"] > 0

    imp = json.loads((ROOT / "public" / "data" / "v170_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v170_audit_impact_v1"
    assert imp["ensemble_dual_model_titles"] >= 3807
    assert imp["newly_gained_bangumi_titles"] >= 14
    assert imp["newly_gained_filmarks_titles"] >= 1
    assert imp["newly_gained_anidb_titles"] == 0


def test_v170_source_selection_chart25_and_ui() -> None:
    ssb = json.loads((ROOT / "public" / "data" / "studio_source_selection_bias.json").read_text(encoding="utf-8"))
    assert ssb["schema"] == "studio_source_selection_bias_v1"
    assert ssb["bootstrap_iters"] == 2000
    assert len(ssb["source_quartiles"]) == 4
    assert ssb["studio_count_n_ge_4"] >= 15

    chart = ROOT / "docs" / "release_v140" / "25_v170_studio_source_selection.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    assert (ROOT / "src" / "components" / "RevAdjSensitivityPanel.astro").exists()
    lab = (ROOT / "src" / "components" / "LabPage.astro").read_text(encoding="utf-8")
    assert "RevAdjSensitivityPanel" in lab
    assert 'id="rev-adj-sensitivity"' in lab


def test_v170_extension_refactor_notebooks_and_bundle() -> None:
    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(p) for p in mf["version"].split(".")) >= (2, 24, 0)
    assert not re.search(r"\.(innerHTML|outerHTML|insertAdjacentHTML)\b", (ROOT / "extension" / "content.js").read_text(encoding="utf-8"))
    us = (ROOT / "extension" / "animetop-honest-cqi.user.js").read_text(encoding="utf-8")
    assert f"@version      {mf['version']}" in us

    assert (ROOT / "scripts" / "release_charts_common.py").exists()
    assert "from release_charts_common import" in (ROOT / "scripts" / "generate_release_charts.py").read_text(encoding="utf-8")

    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "studio-source-selection-bias.json" in astro
    assert "v170-audit-impact.json" in astro
    assert astro_only.count("\n") < 640

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "studio_source_selection_bias.json" in bundle
    assert "v170_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        d = json.loads((ROOT / nb).read_text(encoding="utf-8"))
        assert all(cell.get("id") for cell in d["cells"]), f"Missing cell id in {nb}"
        txt = json.dumps(d)
        assert "v170_audit_impact_report.json" in txt
        assert "studio_source_selection_bias.json" in txt
