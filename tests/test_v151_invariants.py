"""Invariants for v1.51.0: 100% Filmarks check, Bangumi n=60 Kruskal-Wallis audit, 2026 Final Snapshot, Release Open Dataset workflow, data cache minification, validation_diagnostics refactor."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_bangumi_within_title_n60_kruskal_wallis() -> None:
    wt = json.loads((ROOT / "public" / "data" / "reading_bangumi_within_title_audit.json").read_text(encoding="utf-8"))
    assert wt["n_pairs"] == 60
    kw = wt.get("kruskal_wallis_by_category") or {}
    assert "h_statistic" in kw and "p_value" in kw and kw.get("verdict") in ("GLOBAL_SHIFT_CONSISTENT", "FORMAT_SPECIFIC_SHIFT")
    assert len(kw.get("pairwise_bootstrap_ci95") or []) == 10


def test_retro_2026_final_snapshot_and_release_dataset_workflow() -> None:
    snap = json.loads((ROOT / "public" / "data" / "retro_2026_final_snapshot.json").read_text(encoding="utf-8"))
    assert snap["year_2026_count"] >= 90
    assert len(snap["year_2026_top10"]) == 10
    assert re.fullmatch(r"[0-9a-f]{64}", snap["snapshot_sha256"])
    assert re.fullmatch(r"[0-9a-f]{64}", snap["retro_report_sha256"])

    wf = (ROOT / ".github" / "workflows" / "release-dataset.yml").read_text(encoding="utf-8")
    assert "build_open_dataset_bundle.py" in wf and "animetop-dataset-" in wf and "SHA256SUMS-" in wf


def test_data_caches_minified_and_validation_diagnostics_refactor() -> None:
    for rel, max_bytes in (
        ("data/absa_llm_cache.json", 4_400_000),
        ("data/absa_ensemble_cache.json", 1_050_000),
        ("data/rating_timeline_cache.json", 1_550_000),
        ("data/reading_absa_cache.json", 700_000),
    ):
        assert (ROOT / rel).stat().st_size < max_bytes, f"{rel} grew unminified"

    from animetop.core import validation, validation_diagnostics

    assert hasattr(validation_diagnostics, "run_curatorial_lens_metrics")
    assert hasattr(validation_diagnostics, "run_funnel_and_retention_validation")
    assert hasattr(validation, "run_curatorial_lens_metrics")
    assert hasattr(validation, "run_funnel_and_retention_validation")
