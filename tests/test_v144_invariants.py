"""Invariants for v1.44.0: decade inflation, charts 05-06, llms.txt, scripts index, Winter/Spring readiness, and compressed review caches."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
import verify_winter_2027_readiness as wr  # noqa: E402


def test_v144_decade_inflation_and_charts() -> None:
    rep = json.loads((BASE_DIR / "public" / "data" / "decade_inflation_report.json").read_text(encoding="utf-8"))
    assert rep["total_titles"] >= 3800
    assert len(rep["rows"]) == 7
    assert rep["mal_spread_decades"] > rep["cqi_spread_decades"]
    for fn in ("05_oof_routing_tradeoff.png", "06_decade_inflation.png"):
        p = BASE_DIR / "docs" / "release_v140" / fn
        assert p.is_file() and p.stat().st_size > 25_000, f"Missing/tiny chart: {p}"


def test_v144_llms_txt_scripts_index_and_ci_hooks() -> None:
    llms = (BASE_DIR / "src" / "pages" / "llms.txt.ts").read_text(encoding="utf-8")
    assert "api/v1/" in llms and "catalog.parquet" in llms and "Zero synthetic" in llms
    idx_md = (BASE_DIR / "docs" / "SCRIPTS_INDEX.md").read_text(encoding="utf-8")
    assert "# Scripts Inventory" in idx_md and "build_decade_inflation_report.py" in idx_md
    wf = (BASE_DIR / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "build_2026_retro_report.py" in wf
    assert "build_decade_inflation_report.py" in wf


def test_v144_winter_spring_2027_readiness_and_week2_rehearsal() -> None:
    hashes = wr.verify_frozen_baselines()
    assert hashes["winter_t0"]["matched"] and hashes["winter_v2_t0"]["matched"] and hashes["spring_t0"]["matched"]
    reh = wr.rehearse_week2_isolated()
    assert reh["t0"]["matched_titles"] >= 20 and reh["v2_t0"]["matched_titles"] >= 20
