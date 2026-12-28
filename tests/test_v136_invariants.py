"""Offline pytest guards for v1.36.0: AniDB aid dedup, Spring 2027 t0 SHA-256, conformal & disagreement audits."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
DATA = ROOT / "data"

sys.path.insert(0, str(ROOT / "scripts"))
import fetch_anidb_cache  # noqa: E402


def test_anidb_filter_pending_targets_deduplicates_aids() -> None:
    targets = [
        {"mal_id": 1, "title": "A"},
        {"mal_id": 2, "title": "B (dup aid of cached)"},
        {"mal_id": 3, "title": "C"},
        {"mal_id": 4, "title": "D (dup aid of C)"},
    ]
    mapping = {1: 100, 2: 200, 3: 300, 4: 300}
    cache = {"99": {"anidb_id": 200, "score": 8.0, "votes": 100}}
    out = fetch_anidb_cache.filter_pending_targets(targets, mapping, cache, limit=10)
    assert [t["mal_id"] for t in out] == [1, 3]


def test_spring_2027_t0_sha256_integrity() -> None:
    frozen = DATA / "spring_2027_predictions_t0.json"
    pub = PUB / "spring_2027_predictions_t0.json"
    ev = json.loads((PUB / "spring_2027_eval_report.json").read_text(encoding="utf-8"))
    assert frozen.exists() and pub.exists()
    frozen_lf = frozen.read_bytes().replace(b"\r\n", b"\n")
    pub_lf = pub.read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha256(frozen_lf).hexdigest()
    assert digest == ev["sha256"]
    assert hashlib.sha256(pub_lf).hexdigest() == digest
    assert ev["predicted_titles"] >= 35


def test_conformal_and_disagreement_root_cause_invariants() -> None:
    conf = json.loads((PUB / "conformal_calibration_report.json").read_text(encoding="utf-8"))
    assert conf["n_titles"] >= 2500
    assert 0.85 <= conf["overall"]["cov_90_oof"] <= 0.95
    assert 0.90 <= conf["overall"]["cov_95_oof"] <= 0.99
    assert len(conf["reliability_curve"]) == 6

    drc = json.loads((PUB / "absa_disagreement_root_cause.json").read_text(encoding="utf-8"))
    assert drc["anime"]["distribution"]["n"] >= 3000
    assert drc["reading"]["distribution"]["n"] >= 600
    assert {"all", "mae_lte_1_5", "mae_lte_1_0"} <= set(drc["anime"]["validity_ablation"].keys())
