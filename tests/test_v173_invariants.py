"""Invariants for v1.73.0: East-West ABSA drivers + chart 28, SSR EastWestDecadeShiftPanel, +2 DuckDB presets, mobile E2E requestfailed log, release_charts_part2 refactor, 49 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v173_ew_absa_drivers_and_chart28() -> None:
    d = json.loads((ROOT / "public" / "data" / "east_west_absa_drivers.json").read_text(encoding="utf-8"))
    assert d["schema"] == "east_west_absa_drivers_v1"
    assert d["bootstrap_iters"] == 2000
    assert len(d["by_era"]) == 5
    assert set(d["shift_2020s_vs_pre2000"].keys()) == {"plot", "animation", "sound", "characters", "pacing"}

    chart = ROOT / "docs" / "release_v140" / "28_v173_east_west_absa_drivers.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    imp = json.loads((ROOT / "public" / "data" / "v173_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v173_audit_impact_v1"
    assert imp["newly_gained_anidb_titles"] == 0


def test_v173_ui_presets_e2e_and_refactor() -> None:
    assert (ROOT / "src" / "components" / "EastWestDecadeShiftPanel.astro").exists()
    lab = (ROOT / "src" / "components" / "LabPage.astro").read_text(encoding="utf-8")
    assert "EastWestDecadeShiftPanel" in lab
    assert 'id="east-west-decade-shift"' in lab

    dd = (ROOT / "src" / "components" / "DuckDbSandbox.svelte").read_text(encoding="utf-8") + "\n" + (ROOT / "src" / "utils" / "duckDbPresets.js").read_text(encoding="utf-8")
    assert "id: 'ew_flip_by_decade'" in dd
    assert "id: 'genre_adaptation_delta'" in dd

    e2e = (ROOT / "tests" / "test_browser_e2e.py").read_text(encoding="utf-8")
    assert 'page.on(\n            "requestfailed"' in e2e or '"requestfailed"' in e2e

    rc1 = ROOT / "scripts" / "generate_release_charts.py"
    rc2 = ROOT / "scripts" / "release_charts_part2.py"
    assert rc2.exists()
    assert len(rc1.read_text(encoding="utf-8").splitlines()) < 650


def test_v173_api_workflow_bundle_and_notebooks() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "east-west-absa-drivers.json" in astro
    assert "v173-audit-impact.json" in astro
    assert astro_only.count("\n") < 670

    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_east_west_absa_drivers.py" in wf

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "east_west_absa_drivers.json" in bundle
    assert "v173_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        d = json.loads((ROOT / nb).read_text(encoding="utf-8"))
        assert all(cell.get("id") for cell in d["cells"])
        txt = json.dumps(d)
        assert "east_west_absa_drivers.json" in txt
        assert "v173_audit_impact_report.json" in txt
