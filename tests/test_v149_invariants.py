"""Invariants for v1.49.0: Bangumi search backfill, within-title shift audit, reading_text split, raw cache minification, AnimeDetailSections refactor."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_bangumi_search_backfill_and_audit() -> None:
    rep = json.loads((ROOT / "data" / "reading_bangumi_search_report.json").read_text(encoding="utf-8"))
    assert rep["matched"] >= 120 and rep["stopped_reason"] == "completed"
    audit = json.loads((ROOT / "public" / "data" / "reading_bangumi_absa_audit.json").read_text(encoding="utf-8"))
    assert audit["bangumi_entries_total"] >= 110
    assert audit["bangumi_paired_2m"] >= 105
    assert audit["external_validity"]["spearman_vs_bgm_score"] > 0.65
    assert audit["inter_model_2m"]["spearman_rho"] > 0.75


def test_bangumi_within_title_shift_audit() -> None:
    wt = json.loads((ROOT / "public" / "data" / "reading_bangumi_within_title_audit.json").read_text(encoding="utf-8"))
    assert wt["n_pairs"] >= 35
    lo, hi = wt["ci95_shift"]
    assert lo < wt["within_title_shift_bgm_minus_mal_al"] < hi < 0.0
    assert wt["oof_mae"]["mean_shift"] < wt["oof_mae"]["raw"]
    assert wt["spearman_bgm_vs_mal_al_absa"] > 0.4


def test_reading_lite_slimmed_and_raw_cache_minified() -> None:
    lite_path = ROOT / "public" / "data" / "reading_lite.json"
    text_path = ROOT / "public" / "data" / "reading_text.json"
    raw_path = ROOT / "data" / "reading_raw_cache.json"
    assert lite_path.stat().st_size < 780_000, f"reading_lite.json grew too large: {lite_path.stat().st_size}"
    assert text_path.exists() and text_path.stat().st_size > 100_000
    assert raw_path.stat().st_size < 3_000_000, f"reading_raw_cache.json unminified: {raw_path.stat().st_size}"
    rows = json.loads(lite_path.read_text(encoding="utf-8"))
    assert sum(1 for r in rows if r.get("ars") == "bgm") >= 110
    assert all("why_loved" not in r and "why_loved_en" not in r for r in rows)
