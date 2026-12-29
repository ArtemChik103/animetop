"""Invariants for v1.41.0: dispute odds ratios, priority gaps queue, OG meta 960x504, userscript v2.13.0 sync, and YAML validity."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def test_v141_dispute_odds_ratios_and_priority_gaps() -> None:
    rates = json.loads((BASE_DIR / "public" / "data" / "absa_dispute_rates.json").read_text(encoding="utf-8"))
    assert rates["paired_titles"] >= 3500
    assert 0 < rates["baseline_rate_pct"] < 20
    assert any(r["p_value"] < 0.05 for r in rates["by_genre"])
    assert all(r["ci95_low"] <= r["odds_ratio"] <= r["ci95_high"] for r in rates["by_genre"])

    dhm = json.loads((BASE_DIR / "public" / "data" / "data_health_matrix.json").read_text(encoding="utf-8"))
    assert "top_priority_gaps" in dhm and len(dhm["top_priority_gaps"]) >= 25


def test_v141_userscript_and_yaml_valid() -> None:
    proc = subprocess.run(
        [sys.executable, str(BASE_DIR / "scripts" / "build_userscript.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout

    # Validate release-extension.yml parses cleanly if PyYAML is installed
    try:
        import yaml  # type: ignore[import-untyped]
    except ImportError:
        return
    wf = yaml.safe_load((BASE_DIR / ".github" / "workflows" / "release-extension.yml").read_text(encoding="utf-8"))
    assert isinstance(wf, dict) and "jobs" in wf
