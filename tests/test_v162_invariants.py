"""Invariants for v1.62.0: JP/CN native Bangumi backfill, shared worker pool, decay OOT no-mean-reversion ablation, API v1 schema guard, extension ZIP auto-cleanup."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v162_bangumi_jp_backfill_and_decay_ablation() -> None:
    rep = json.loads((ROOT / "data" / "bangumi_jp_native_backfill_report.json").read_text(encoding="utf-8"))
    assert rep["matched"] >= 35
    assert rep["stopped_reason"] == "completed"

    oot = json.loads((ROOT / "public" / "data" / "rating_decay_oot_2022_2023.json").read_text(encoding="utf-8"))
    c22 = oot["cohorts"]["new_2022_2023"]
    assert "no_mean_rev_rho_centered" in c22 and "early_mean_std" in c22


def test_v162_shared_pool_api_guard_and_docs() -> None:
    bc = (ROOT / "scripts" / "build_all_collections.py").read_text(encoding="utf-8")
    assert "shared_pool" in bc
    enr = (ROOT / "src" / "animetop" / "core" / "enricher.py").read_text(encoding="utf-8")
    assert "executor:" in enr
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "check_api_v1_schema.py" in ci
    pkg_ext = (ROOT / "scripts" / "package_extension.py").read_text(encoding="utf-8")
    assert "os.remove" in pkg_ext
    nb_txt = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert re.search(r"v1\.6[2-9]", nb_txt)
    assert "rating_decay_oot_2022_2023.json" in nb_txt
