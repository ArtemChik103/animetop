"""Invariants for v1.48.0: Bangumi Reading ABSA + dedup, Adaptation 2027 evaluator, Zenodo/HF bundle, enricher_scoring refactor."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_reading_bangumi_absa_audit_and_dedup() -> None:
    dedup = json.loads((ROOT / "data" / "reading_bangumi_dedup_report.json").read_text(encoding="utf-8"))
    assert dedup["collisions_audited"] >= 30 and dedup["entries_removed"] >= 30
    audit = json.loads((ROOT / "public" / "data" / "reading_bangumi_absa_audit.json").read_text(encoding="utf-8"))
    assert audit["bangumi_paired_2m"] >= 65
    assert audit["external_validity"]["spearman_vs_bgm_score"] > 0.65
    assert audit["inter_model_2m"]["spearman_rho"] > 0.75


def test_adaptation_2027_eval_and_zenodo() -> None:
    ev = json.loads((ROOT / "public" / "data" / "adaptation_2027_eval_report.json").read_text(encoding="utf-8"))
    assert ev["total_pairs"] == 12 and ev["t0_hash_valid_format"] is True
    assert (ROOT / ".zenodo.json").exists()
    zen = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    assert zen["license"] == "cc-by-4.0" and zen["upload_type"] == "dataset"


def test_enricher_scoring_refactor_wired() -> None:
    from animetop.core import enricher_scoring

    assert hasattr(enricher_scoring, "apply_zero_drift_presets")
    src = (ROOT / "src" / "animetop" / "core" / "enricher.py").read_text(encoding="utf-8")
    assert "apply_zero_drift_presets(" in src
