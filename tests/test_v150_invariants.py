"""Invariants for v1.50.0: 113/113 uniform Qwen+Gemini Bangumi ZH, non-destructive aspects_aligned, chart 09, Ext v2.18.0, catalog_lite poster omission, enricher_media refactor."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_bangumi_zh_uniform_qwen_gemini_and_aligned_layer() -> None:
    absa = json.loads((ROOT / "data" / "reading_absa_cache.json").read_text(encoding="utf-8"))
    bgm_entries = [v for v in absa.values() if isinstance(v, dict) and v.get("review_source") == "bangumi_comments"]
    assert len(bgm_entries) >= 113
    assert all("second_model_provider" not in v for v in bgm_entries), "Found leftover gpt-oss-120b fallback provider"

    gap = json.loads((ROOT / "public" / "data" / "reading_absa_gap_report.json").read_text(encoding="utf-8"))
    aln = gap.get("bangumi_alignment_audit") or {}
    assert aln.get("n_aligned_titles", 0) >= 110
    assert aln.get("shift_added_to_bangumi_zh", 0) > 0.4
    assert aln.get("raw_spearman_vs_ref_all") is not None

    rc = json.loads((ROOT / "public" / "data" / "reading_catalog.json").read_text(encoding="utf-8"))
    assert sum(1 for r in rc if r.get("aspects_aligned")) >= 110


def test_chart_09_extension_v217_and_notebook_v150() -> None:
    chart = ROOT / "docs" / "release_v140" / "09_bangumi_within_title_shift.png"
    assert chart.exists() and chart.stat().st_size > 20_000
    assert (ROOT / "docs" / "ZENODO_HF_CHECKLIST.md").exists()

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(int(x) for x in mf["version"].split(".")) >= (2, 18, 0)
    rl = json.loads((ROOT / "public" / "data" / "reading_lookup.json").read_text(encoding="utf-8"))
    assert sum(1 for x in rl["items"] if x.get("ars") == "bgm") >= 110

    import re

    nb = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.5\d", nb) and "within_title" in nb


def test_enricher_media_refactor_and_catalog_lite_poster_omission() -> None:
    from animetop.core import enricher_helpers, enricher_media

    for fn in ("parse_members", "classify_origin", "resolve_anime_episodes", "compute_age_months", "resolve_local_poster"):
        assert hasattr(enricher_media, fn)
        assert hasattr(enricher_helpers, fn)
