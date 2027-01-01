"""Invariants for v1.74.0: Reading status/EW shift + chart 29, SSR EastWestAbsaDriversPanel, +2 DuckDB presets, Ext v2.25.0, App boot helpers, 51 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v174_reading_audit_and_chart29() -> None:
    d = json.loads((ROOT / "public" / "data" / "reading_status_and_decade_shift.json").read_text(encoding="utf-8"))
    assert d["schema"] == "reading_status_and_decade_shift_v1"
    assert d["bootstrap_iters"] == 2000
    assert d["ew_shift_2020s_vs_1990s"]["significant_95"] is True
    assert d["releasing_minus_finished"]["manga_only_cqi_rank"]["significant_95"] is False

    chart = ROOT / "docs" / "release_v140" / "29_v174_reading_status_and_ew.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    imp = json.loads((ROOT / "public" / "data" / "v174_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v174_audit_impact_v1"
    assert imp["newly_gained_anidb_titles"] == 0


def test_v174_ui_presets_ext_and_refactor() -> None:
    assert (ROOT / "src" / "components" / "EastWestAbsaDriversPanel.astro").exists()
    lab = (ROOT / "src" / "components" / "LabPage.astro").read_text(encoding="utf-8")
    assert "EastWestAbsaDriversPanel" in lab
    assert 'id="east-west-absa-drivers"' in lab

    dd = (ROOT / "src" / "components" / "DuckDbSandbox.svelte").read_text(encoding="utf-8") + "\n" + (ROOT / "src" / "utils" / "duckDbPresets.js").read_text(encoding="utf-8")
    assert "id: 'ew_absa_era_compare'" in dd
    assert "id: 'reading_status_bias'" in dd

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(p) for p in mf["version"].split(".")) >= (2, 25, 0)
    assert "innerHTML" not in (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    assert "innerHTML" not in (ROOT / "extension" / "popup" / "popup.js").read_text(encoding="utf-8")

    assert (ROOT / "src" / "utils" / "appBootHelpers.js").exists()


def test_v174_api_workflow_bundle_and_notebooks() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "reading-status-and-decade-shift.json" in astro
    assert "v174-audit-impact.json" in astro
    assert astro_only.count("\n") < 680

    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_reading_status_and_decade_shift.py" in wf

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "reading_status_and_decade_shift.json" in bundle
    assert "v174_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        d = json.loads((ROOT / nb).read_text(encoding="utf-8"))
        assert all(cell.get("id") for cell in d["cells"])
        txt = json.dumps(d)
        assert "reading_status_and_decade_shift.json" in txt
        assert "v174_audit_impact_report.json" in txt
