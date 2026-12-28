"""Offline pytest guards for Reading Edition tabular exports, audits, and health matrix invariants."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_reading_csv_and_parquet_schema_and_parity() -> None:
    rc = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))
    with (PUB / "reading.csv").open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    csv_cols = list(rows[0].keys()) if rows else []

    assert len(rows) == len(rc)
    assert any(str(r.get("id", "")).startswith("wn_") for r in rows), "Web novel wn_* IDs must stay preserved"
    for col in ("cqi_rank", "cqi", "ref_score"):
        vals = [float(r[col]) for r in rows if r.get(col) not in ("", None)]
        assert len(vals) == len(rc)
        assert all(math.isfinite(v) for v in vals)

    pq_path = PUB / "reading.parquet"
    assert pq_path.exists() and pq_path.stat().st_size > 10_000

    try:
        import pandas as pd
    except ImportError:
        return

    df_pq = pd.read_parquet(pq_path)
    assert len(df_pq) == len(rc)
    assert csv_cols == list(df_pq.columns)
    assert df_pq["id"].dtype == object or str(df_pq["id"].dtype).startswith(("str", "string"))
    assert any(str(v).startswith("wn_") for v in df_pq["id"].tolist()), "Web novel wn_* IDs must stay preserved"
    for col in ("cqi_rank", "cqi", "ref_score"):
        vals_pq = df_pq[col].dropna()
        assert len(vals_pq) == len(rc)
        assert all(math.isfinite(float(v)) for v in vals_pq)


def test_reading_audits_invariants() -> None:
    abl = json.loads((PUB / "reading_rev_ablation_report.json").read_text(encoding="utf-8"))
    assert abl["n_titles"] >= 300
    assert abl["decision"] in ("PROMOTE_TO_READING_CQI", "KEEP_DIAGNOSTIC_ONLY")
    eb = abl["mal_plus_rev_eb_vs_mal"]
    assert eb["ci95_low"] <= eb["delta_rho"] <= eb["ci95_high"]

    rx = json.loads((PUB / "reading_reaction_weights_report.json").read_text(encoding="utf-8"))
    assert rx["n_titles_evaluated"] >= 300
    scheme_ids = {s["id"] for s in rx["schemes"]}
    assert {"uniform", "overall_helpful", "substantive_no_meme", "analysis_2x_no_meme", "funny_only"} <= scheme_ids

    bias = json.loads((PUB / "reading_mal_sort_bias_report.json").read_text(encoding="utf-8"))
    assert bias["n_paired_capped_titles"] >= 100
    assert bias["newest"]["std_vs_mal"] < bias["suggested"]["std_vs_mal"]


def test_data_health_matrix_under_3x_partition() -> None:
    dhm = json.loads((PUB / "data_health_matrix.json").read_text(encoding="utf-8"))
    assert dhm["modern_under_3x_count"] + dhm["universe_capped_count"] == dhm["under_3x_count"]
    assert dhm["collections_count"] == len(dhm["rows"])
    assert len(dhm["reading_rows"]) == 5
