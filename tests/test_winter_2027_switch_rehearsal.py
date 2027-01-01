"""Pre-flight rehearsal verifying all v1.75–v1.79 audit modules and frozen baselines survive Winter 2027 switch."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"

EXPECTED_FROZEN_PATHS = (
    "data/winter_2027_predictions_t0.json",
    "data/winter_2027_predictions_v2_t0.json",
    "data/spring_2027_predictions_t0.json",
    "data/summer_2027_predictions_t0.json",
    "data/adaptation_2027_predictions_t0.json",
    "public/data/spring_2027_predictions_t0.json",
    "public/data/summer_2027_predictions_t0.json",
    "public/data/adaptation_2027_predictions_t0.json",
    "public/data/retro_2026_final_snapshot.json",
)


def _sha256_all() -> dict[str, str]:
    return {
        rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        for rel in EXPECTED_FROZEN_PATHS
    }


def test_winter_2027_switch_rehearsal_v179() -> None:
    before = _sha256_all()
    for fn, digest in before.items():
        assert len(digest) == 64, f"Invalid SHA-256 for {fn}"

    # Verify weekly refresh workflow includes all v1.75-v1.79 audit scripts
    wf = (ROOT / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    for script in (
        "build_controlled_audits.py",
        "build_v176_audits.py",
        "build_v177_audits.py",
        "build_v178_audits.py",
        "build_v179_audits.py",
    ):
        assert script in wf, f"{script} missing from refresh-data.yml"

    # Verify CI includes extension table sync drift guard
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "sync_ext_offline_tables.py --check" in ci

    # Verify readiness check passes without mutating frozen baselines
    res = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_winter_2027_readiness.py")],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr or res.stdout
    after = _sha256_all()
    assert after == before

    # Verify cron digest agrees with all 4 frozen baseline hashes
    digest = json.loads((PUB / "cron_health_digest.json").read_text(encoding="utf-8"))
    assert digest["baselines_ok"] is True
