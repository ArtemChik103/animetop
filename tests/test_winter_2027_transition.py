"""Unit test for Winter 2027 pending -> done checkpoint transition (isolated in tmp_path)."""

from __future__ import annotations

import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

import evaluate_winter_2027_predictions as ev  # noqa: E402


def test_winter_2027_pending_to_done_checkpoint_transition(tmp_path, monkeypatch) -> None:
    t0_p = tmp_path / "t0.json"
    v2_p = tmp_path / "v2_t0.json"
    actual_p = tmp_path / "season_2027_winter.json"
    rep_p = tmp_path / "eval_data.json"
    pub_rep_p = tmp_path / "eval_pub.json"

    t0_items = [
        {"anilist_id": 1001, "mal_id": 1001, "en": "Show A", "expectation_index": 8.4},
        {"anilist_id": 1002, "mal_id": 1002, "en": "Show B", "expectation_index": 7.8},
        {"anilist_id": 1003, "mal_id": 1003, "en": "Show C", "expectation_index": 7.2},
        {"anilist_id": 1004, "mal_id": 1004, "en": "Show D", "expectation_index": 8.9},
        {"anilist_id": 1005, "mal_id": 1005, "en": "Show E", "expectation_index": 6.9},
    ]
    v2_items = [
        {"anilist_id": 1001, "mal_id": 1001, "en": "Show A", "v2_expectation": 8.2},
        {"anilist_id": 1002, "mal_id": 1002, "en": "Show B", "v2_expectation": 7.7},
        {"anilist_id": 1003, "mal_id": 1003, "en": "Show C", "v2_expectation": 7.4},
        {"anilist_id": 1004, "mal_id": 1004, "en": "Show D", "v2_expectation": 8.5},
        {"anilist_id": 1005, "mal_id": 1005, "en": "Show E", "v2_expectation": 7.0},
    ]
    t0_p.write_text(json.dumps({"frozen_at": "2026-12-22", "sha256": "abc", "predicted_titles": 5, "items": t0_items}), encoding="utf-8")
    v2_p.write_text(json.dumps({"frozen_at": "2026-12-22", "sha256": "def", "predicted_titles": 5, "items": v2_items}), encoding="utf-8")

    monkeypatch.setattr(ev, "BASE_DIR", str(tmp_path))
    monkeypatch.setattr(ev, "T0_PATH", str(t0_p))
    monkeypatch.setattr(ev, "V2_T0_PATH", str(v2_p))
    monkeypatch.setattr(ev, "ACTUAL_PATH", str(actual_p))
    monkeypatch.setattr(ev, "REPORT_PATH", str(rep_p))
    monkeypatch.setattr(ev, "PUB_REPORT_PATH", str(pub_rep_p))

    # Phase 1: pending before season airs
    monkeypatch.setattr(sys, "argv", ["evaluate_winter_2027_predictions.py", "--checkpoint", "week2"])
    ev.main()
    rep_pending = json.loads(pub_rep_p.read_text(encoding="utf-8"))
    assert rep_pending["status"] == "pending_airing"
    assert all(c["status"] == "pending" for c in rep_pending["checkpoints"])

    # Phase 2: transition week2 -> done when actual season data arrives
    actual_items = [
        {"anilist_id": 1001, "mal_id": 1001, "en": "Show A", "cqi_rank": 8.3},
        {"anilist_id": 1002, "mal_id": 1002, "en": "Show B", "cqi_rank": 7.6},
        {"anilist_id": 1003, "mal_id": 1003, "en": "Show C", "cqi_rank": 7.5},
        {"anilist_id": 1004, "mal_id": 1004, "en": "Show D", "cqi_rank": 8.6},
        {"anilist_id": 1005, "mal_id": 1005, "en": "Show E", "cqi_rank": 7.1},
    ]
    actual_p.write_text(json.dumps(actual_items), encoding="utf-8")
    ev.main()
    rep_done = json.loads(pub_rep_p.read_text(encoding="utf-8"))
    assert rep_done["status"] == "evaluated"
    assert rep_done["matched_titles"] == 5
    assert rep_done["head_to_head"]["leader"] in ("t0", "v2_t0", "tie")
    by_id = {c["id"]: c for c in rep_done["checkpoints"]}
    assert by_id["week2"]["status"] == "done"
    assert by_id["week6"]["status"] == "pending"
    assert by_id["final"]["status"] == "pending"
    assert by_id["week2"]["v2_spearman_rho"] is not None

    # Phase 3: week6 evaluation preserves week2 snapshot immutably
    w2_orig = (tmp_path / "data" / "winter_2027_checkpoints" / "week2.json").read_text(encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["evaluate_winter_2027_predictions.py", "--checkpoint", "week6"])
    ev.main()
    w2_after = (tmp_path / "data" / "winter_2027_checkpoints" / "week2.json").read_text(encoding="utf-8")
    assert w2_orig == w2_after
    rep_w6 = json.loads(pub_rep_p.read_text(encoding="utf-8"))
    by_id6 = {c["id"]: c for c in rep_w6["checkpoints"]}
    assert by_id6["week2"]["status"] == "done"
    assert by_id6["week6"]["status"] == "done"
    assert by_id6["final"]["status"] == "pending"
