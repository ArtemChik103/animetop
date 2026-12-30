"""
Full launch rehearsal for Winter 2027 auto-switch (2027-01-08) and v2_t0 lock (2027-01-15).
Runs strictly in isolated tmp_path / mocks — NEVER modifies frozen t0, v2_t0, spring_t0, summer_t0, or live caches.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import build_monday_cron_digest as digest_mod  # noqa: E402
import evaluate_adaptation_2027_predictions as adapt_ev  # noqa: E402
import fetch_winter_2027_live as live_mod  # noqa: E402
import verify_winter_2027_readiness as readiness_mod  # noqa: E402


def test_rehearse_winter_2027_live_switch_mocked(tmp_path: Path, monkeypatch) -> None:
    """Simulates 2027-01-08 live snapshot capture with mocked AniList/Shikimori responses."""
    t0 = json.loads((BASE_DIR / "data" / "winter_2027_predictions_t0.json").read_text(encoding="utf-8"))
    v2 = json.loads((BASE_DIR / "data" / "winter_2027_predictions_v2_t0.json").read_text(encoding="utf-8"))
    v2_by_al = {int(x["anilist_id"]): x for x in v2["items"] if x.get("anilist_id")}

    fake_al = {}
    fake_sh = {}
    for idx, it in enumerate(t0["items"][:12]):
        aid = int(it["anilist_id"])
        mid = int(it["mal_id"]) if it.get("mal_id") else 0
        pred = float((v2_by_al.get(aid) or {}).get("v2_expectation") or it.get("expectation_index") or 7.5)
        fake_al[aid] = {
            "id": aid,
            "idMal": mid,
            "status": "RELEASING",
            "averageScore": int(round(max(55, min(94, (pred + (0.12 if idx % 2 == 0 else -0.09)) * 10)))),
            "popularity": 50000 + idx * 1000,
            "nextAiringEpisode": {"episode": 2},
        }
        if mid:
            fake_sh[mid] = {
                "id": mid,
                "status": "ongoing",
                "score": f"{max(5.5, min(9.4, pred + (0.10 if idx % 2 == 0 else -0.07))):.2f}",
            }

    monkeypatch.setattr(live_mod, "_fetch_anilist", lambda _ids: fake_al)
    monkeypatch.setattr(live_mod, "_fetch_shikimori", lambda _ids: fake_sh)
    out_snap = tmp_path / "winter_2027_live_snapshot.json"
    monkeypatch.setattr(sys, "argv", ["fetch_winter_2027_live.py", "--out", str(out_snap)])

    live_mod.main()
    assert out_snap.exists()
    snap = json.loads(out_snap.read_text(encoding="utf-8"))
    assert snap["season"] == "winter_2027"
    assert snap["t0_sha256"] == t0["sha256"]
    assert snap["v2_t0_sha256"] == v2["sha256"]
    assert snap["rated_titles"] == 12
    assert snap["preview_metrics"] is not None
    assert snap["preview_metrics"]["v2_spearman"] is not None
    assert snap["preview_metrics"]["t0_kendall"] is not None


def test_rehearse_adaptation_2027_eval_transition() -> None:
    """Verifies adaptation_2027_eval transitions pending_airing -> completed without mutating frozen t0."""
    t0_path = BASE_DIR / "public" / "data" / "adaptation_2027_predictions_t0.json"
    doc = json.loads(t0_path.read_text(encoding="utf-8"))
    rep_pending = adapt_ev.evaluate(doc, {}, dry_run=True)
    assert rep_pending["status"] == "pending_airing"
    assert rep_pending["aired_pairs"] == 0
    assert rep_pending["t0_hash_valid_format"] is True

    fake_cat = {}
    for idx, it in enumerate(doc["items"]):
        mid = str(it["mal_id"])
        pred = float(it["predicted_anime_cqi"])
        fake_cat[mid] = {"mal_id": it["mal_id"], "cqi_rank": round(pred + (0.15 if idx % 2 == 0 else -0.10), 3)}
    rep_done = adapt_ev.evaluate(doc, fake_cat, dry_run=True)
    assert rep_done["status"] == "completed"
    assert rep_done["aired_pairs"] == rep_done["total_pairs"]
    assert rep_done["metrics"]["rmse"] is not None and rep_done["metrics"]["rmse"] < 0.25
    assert rep_done["metrics"]["mae"] is not None


def test_refresh_workflow_date_gates_and_feed_contract() -> None:
    """Ensures refresh-data.yml preserves 2027-01-08 switch and 2027-01-15 v2_t0 lock guards."""
    wf = (BASE_DIR / ".github" / "workflows" / "refresh-data.yml").read_text(encoding="utf-8")
    assert "20270108" in wf, "Missing automatic Winter 2027 live switch gate (20270108)"
    assert "20270115" in wf, "Missing v2_t0 permanent lock gate (20270115)"
    assert "fetch_winter_2027_live.py" in wf
    assert "evaluate_winter_2027_predictions.py" in wf
    assert "evaluate_adaptation_2027_predictions.py" in wf

    feed_src = (BASE_DIR / "src" / "pages" / "feed.xml.ts").read_text(encoding="utf-8")
    assert "Winter 2027 Checkpoint DONE:" in feed_src
    assert "Winter 2027 Live Pulse:" in feed_src
    assert "winter-2027.ics" in feed_src


def test_frozen_baselines_and_digest_schema() -> None:
    hashes = readiness_mod.verify_frozen_baselines()
    assert hashes["winter_t0"]["matched"] is True
    assert hashes["winter_v2_t0"]["matched"] is True
    assert hashes["spring_t0"]["matched"] is True
    if "summer_t0" in hashes:
        assert hashes["summer_t0"]["matched"] is True

    digest_path = BASE_DIR / "public" / "data" / "cron_health_digest.json"
    if digest_path.exists():
        d = json.loads(digest_path.read_text(encoding="utf-8"))
        assert d["baselines_ok"] is True
        assert d["countdown"]["winter_2027_auto_switch_date"] == "2027-01-08"
        assert d["countdown"]["winter_2027_season_start_date"] == "2027-01-15"
    assert callable(digest_mod.main)
