"""Invariants for v1.45.0: single llms.txt source, adaptation index dedup, decay OOT, 2027 adaptation t0, and dataset metadata."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_public_llms_txt_does_not_shadow_dynamic_endpoint() -> None:
    assert not (ROOT / "public" / "llms.txt").exists(), "public/llms.txt shadows src/pages/llms.txt.ts"
    dyn = ROOT / "src" / "pages" / "llms.txt.ts"
    assert dyn.exists()
    txt = dyn.read_text(encoding="utf-8")
    assert "studio_adaptation_index.json" in txt
    assert "rating_decay_report.json" in txt
    assert "reading_manifest.json" in txt


def test_studio_adaptation_index_invariants() -> None:
    p = ROOT / "public" / "data" / "studio_adaptation_index.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["total_paired_works"] >= 250
    seen_elev: set[str] = set()
    for row in d["studios"]:
        assert row["n"] >= 3
        ex_ids = [e["anime_mal_id"] for e in row["examples"]]
        assert len(ex_ids) == len(set(ex_ids)), f"Duplicate anime example in studio {row['name']}"
        seen_elev.update(ex_ids)
    assert len(seen_elev) >= 20


def test_rating_decay_oot_model_invariants() -> None:
    d = json.loads((ROOT / "public" / "data" / "rating_decay_report.json").read_text(encoding="utf-8"))
    m = d["oot_metrics"]
    assert d["total_eligible_titles"] >= 500
    assert d["oot_test_size"] >= 50
    assert m["ridge_rmse"] < m["zero_baseline_rmse"]
    assert m["no_mean_rev_rho"] is not None
    assert d["recent_forecasts_count"] >= 100


def test_adaptation_2027_t0_sha256_integrity() -> None:
    p_data = ROOT / "data" / "adaptation_2027_predictions_t0.json"
    p_pub = ROOT / "public" / "data" / "adaptation_2027_predictions_t0.json"
    assert p_data.exists() and p_pub.exists()
    d = json.loads(p_data.read_text(encoding="utf-8"))
    canon = json.dumps(d["items"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canon).hexdigest() == d["sha256"]
    assert d["matched_count"] == len(d["items"]) >= 8


def test_open_dataset_metadata_and_validation_reexports() -> None:
    assert (ROOT / "docs" / "DATASET_CARD.md").exists()
    assert (ROOT / "CITATION.cff").exists()
    from animetop.core.validation import (
        run_five_year_survival_validation,
        run_full_catalog_holdout_benchmark,
        run_pareto_sensitivity_analysis,
    )

    assert callable(run_full_catalog_holdout_benchmark)
    assert callable(run_pareto_sensitivity_analysis)
    assert callable(run_five_year_survival_validation)
