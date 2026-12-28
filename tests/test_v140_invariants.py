"""Invariants for v1.40.0: CI hygiene, Winter 2027 readiness, boundary_truncation, CSV.GZ, release charts, and Lab matrices."""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def test_v140_workflow_node24_and_refresh_sync() -> None:
    rel = (BASE_DIR / ".github" / "workflows" / "release-extension.yml").read_text(encoding="utf-8")
    assert "actions/upload-artifact@v4" not in rel
    assert "actions/upload-artifact@v7" in rel
    ref = (BASE_DIR / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    for sc in ("build_absa_ensemble.py", "run_absa_weight_sweep.py", "audit_absa_v2.py"):
        assert sc in ref, f"Missing {sc} in refresh-data.yml"


def test_v140_data_health_matrix_boundary_and_winter_postmortem() -> None:
    dhm = json.loads((BASE_DIR / "public" / "data" / "data_health_matrix.json").read_text(encoding="utf-8"))
    assert "boundary_truncated_count" in dhm
    assert isinstance(dhm.get("boundary_truncated_collections"), list)
    assert (BASE_DIR / "docs" / "WINTER_2027_POSTMORTEM_TEMPLATE.md").is_file()


def test_v140_pr_summary_handles_head_to_head_table() -> None:
    src = (BASE_DIR / "scripts" / "generate_pr_summary.py").read_text(encoding="utf-8")
    assert "Head-to-head leader" in src and "| `v2_t0` (EB) |" in src


def test_v140_release_charts_and_lab_exports() -> None:
    cdir = BASE_DIR / "docs" / "release_v140"
    for name in ("01_mal_sort_bias.png", "02_absa_3m_arbitration.png", "03_reading_vs_anime_z.png"):
        p = cdir / name
        assert p.is_file() and p.stat().st_size > 20_000, f"Missing or tiny chart: {p}"
    arb = json.loads((BASE_DIR / "public" / "data" / "absa_arbitration_list.json").read_text(encoding="utf-8"))
    assert len(arb) >= 300
    sens = json.loads((BASE_DIR / "public" / "data" / "ranking_sensitivity_matrix.json").read_text(encoding="utf-8"))
    assert sens["top_k"] == 100 and len(sens["matrix"]) == 6
    # Verify uncompressed mal_reviews_top500.csv replaced by .csv.gz if present locally
    csv_raw = BASE_DIR / "data" / "mal_reviews_top500.csv"
    csv_gz = BASE_DIR / "data" / "mal_reviews_top500.csv.gz"
    if csv_gz.exists():
        assert not csv_raw.exists() and csv_gz.stat().st_size > 1_000_000
