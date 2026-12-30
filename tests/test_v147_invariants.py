"""Invariants for v1.47.0: slimmed AnimeModal API split, cqi_models refactor, Reading mc_en lookup, README.en.md, Ext v2.16.0."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_cqi_models_split_and_reexports() -> None:
    from animetop.core import cqi, cqi_models

    for name in (
        "_fit_ols3",
        "_parse_histogram_buckets",
        "fit_passion_gateway_model",
        "compute_cohort_passion_scores",
        "fit_peak_10_curve",
        "compute_cohort_peak_intensity",
        "fit_passion_residual_norm",
        "fit_peak_intensity_norm",
    ):
        assert hasattr(cqi_models, name), f"Missing {name} in cqi_models"
        assert getattr(cqi, name) is getattr(cqi_models, name), f"{name} not re-exported by cqi"


def test_reading_lookup_contains_mc_en_and_ext_v216() -> None:
    rl = json.loads((ROOT / "public" / "data" / "reading_lookup.json").read_text(encoding="utf-8"))
    mc_count = sum(1 for row in (rl.get("items") or []) if row.get("mc_en"))
    assert mc_count >= 700, f"Expected >=700 mc_en entries in reading_lookup.json, got {mc_count}"
    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 18, 0)
    sw = (ROOT / "extension" / "service-worker.js").read_text(encoding="utf-8")
    assert "SCHEMA_VERSION = 18" in sw


def test_readme_en_and_publish_docs_exist() -> None:
    import re

    assert (ROOT / "README.en.md").exists()
    en = (ROOT / "README.en.md").read_text(encoding="utf-8")
    assert re.search(r"v1\.\d+", en) and "README.md" in en
    assert (ROOT / "src" / "components" / "LabResearchAccordions.astro").exists()
