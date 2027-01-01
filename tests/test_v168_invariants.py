"""Invariants for v1.68.0: Filmarks 2020-2026 tail (+6, 59807 reverted), 3800 ABSA ensemble, missing-platform bias audit + chart 23, Retro 2026 Post-Audit Diff UI, emit_api_v1 split, notebooks, 39 resources."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v168_filmarks_tail_and_absa_3800() -> None:
    imp = json.loads((ROOT / "public" / "data" / "v168_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v168_audit_impact_v1"
    assert imp["ensemble_dual_model_titles"] >= 3800
    assert imp["newly_gained_filmarks_titles"] >= 6
    assert imp["newly_gained_anidb_titles"] == 0

    fm = json.loads((ROOT / "data" / "filmarks_cache.json").read_text(encoding="utf-8"))
    for mid in ("57993", "58915", "60159", "62518", "59688", "59980"):
        assert mid in fm and float(fm[mid]["score"]) > 0 and int(fm[mid]["votes"]) > 0
    assert fm.get("59807", {}).get("miss") is True

    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    pc = json.loads((ROOT / "data" / "pros_cons_en_cache.json").read_text(encoding="utf-8"))
    assert all(str(x["mal_id"]) in pc for x in cat)


def test_v168_bias_audit_chart23_and_ui_diff() -> None:
    mpb = json.loads((ROOT / "public" / "data" / "missing_platform_bias_report.json").read_text(encoding="utf-8"))
    assert mpb["schema"] == "missing_platform_bias_v1"
    assert mpb["bootstrap_iters"] == 2000
    assert set(mpb["by_obs_count"].keys()) == {"2", "3", "4", "5"}
    assert len(mpb["per_platform_missing_impact"]) == 3

    chart = ROOT / "docs" / "release_v140" / "23_v168_missing_platform_bias.png"
    assert chart.exists() and chart.stat().st_size > 25_000

    retro_page = (ROOT / "src" / "components" / "Retro2026Page.astro").read_text(encoding="utf-8")
    assert "Retro2026PostAuditDiff" in retro_page
    assert (ROOT / "src" / "components" / "Retro2026PostAuditDiff.astro").exists()


def test_v168_api_emitter_minified_notebooks_and_bundle() -> None:
    assert (ROOT / "scripts" / "emit_api_v1.mjs").exists()
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert "emitApiV1" in astro
    assert "missing-platform-bias.json" in astro
    assert "v168-audit-impact.json" in astro
    assert astro_only.count("\n") < 640

    for fn in (
        "studio_genre_specialization.json",
        "reading_creators_report.json",
        "studio_adaptation_index.json",
        "data_health_matrix.json",
    ):
        assert (ROOT / "public" / "data" / fn).read_text(encoding="utf-8").count("\n") == 0, f"public/data/{fn} not minified"

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "missing_platform_bias_report.json" in bundle
    assert "v168_audit_impact_report.json" in bundle

    for nb in ("notebooks/animetop_honest_cqi_eda.ipynb", "notebooks/reproduce_honest_cqi.ipynb"):
        txt = (ROOT / nb).read_text(encoding="utf-8")
        assert "v167_audit_impact_report.json" in txt
        assert "v168_audit_impact_report.json" in txt
        assert "missing_platform_bias_report.json" in txt
