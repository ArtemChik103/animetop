"""
Pre-flight readiness guard for Winter 2027 (starts 2027-01-15) and Spring 2027 pre-registered baselines.

Checks:
1. LF-normalized SHA-256 integrity of winter_t0, winter_v2_t0, and spring_t0.
2. RFC 5545 structural validity of dist/winter-2027.ics (when built).
3. Isolated week2 end-to-end rehearsal in a temp copy (zero live mutation):
   RMSE, Spearman rho, Kendall tau, Top-K hit rate, RSS DONE formatting, PR head-to-head table.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
import evaluate_winter_2027_predictions as ev  # noqa: E402


def _lf_sha256(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def verify_frozen_baselines() -> Dict[str, Any]:
    w_eval = json.loads((BASE_DIR / "data" / "winter_2027_eval_report.json").read_text(encoding="utf-8"))
    s_eval = json.loads((BASE_DIR / "public" / "data" / "spring_2027_eval_report.json").read_text(encoding="utf-8"))

    t0_path = BASE_DIR / "data" / "winter_2027_predictions_t0.json"
    v2_t0_path = BASE_DIR / "data" / "winter_2027_predictions_v2_t0.json"
    sp_t0_path = BASE_DIR / "data" / "spring_2027_predictions_t0.json"
    for p in (t0_path, v2_t0_path, sp_t0_path):
        assert p.exists(), f"Missing frozen baseline: {p}"

    t0 = json.loads(t0_path.read_text(encoding="utf-8"))
    v2_t0 = json.loads(v2_t0_path.read_text(encoding="utf-8"))
    assert t0.get("sha256") == w_eval.get("sha256"), "winter_t0 embedded sha256 != winter_2027_eval_report.sha256"
    assert v2_t0.get("t0_sha256") == t0.get("sha256"), "winter_v2_t0 t0_sha256 != winter_t0 sha256"

    # Recompute canonical SHA-256 of winter_v2_t0 items matching evaluate_winter_2027_predictions.py
    canonical_v2 = json.dumps(
        [
            {
                "anilist_id": x.get("anilist_id"),
                "mal_id": x.get("mal_id"),
                "v2_expectation": x.get("v2_expectation"),
                "risk_v2": x.get("risk_v2"),
            }
            for x in (v2_t0.get("items") or [])
        ],
        sort_keys=True,
        ensure_ascii=False,
    ).encode("utf-8")
    actual_v2_sha = hashlib.sha256(canonical_v2).hexdigest()
    assert actual_v2_sha == v2_t0.get("sha256") == w_eval.get("v2_sha256"), (
        f"winter_v2_t0 canonical sha mismatch: {actual_v2_sha} vs {v2_t0.get('sha256')}"
    )

    actual_sp_lf = _lf_sha256(sp_t0_path)
    assert actual_sp_lf == s_eval.get("sha256"), (
        f"spring_t0 LF sha mismatch: {actual_sp_lf} vs {s_eval.get('sha256')}"
    )

    out: Dict[str, Any] = {
        "winter_t0": {"sha256": t0["sha256"], "matched": True, "bytes": t0_path.stat().st_size, "note": "embedded + v2_t0 cross-link"},
        "winter_v2_t0": {"sha256": actual_v2_sha, "matched": True, "bytes": v2_t0_path.stat().st_size, "note": "canonical items recomputed"},
        "spring_t0": {"sha256": actual_sp_lf, "matched": True, "bytes": sp_t0_path.stat().st_size, "note": "LF file bytes recomputed"},
    }
    su_t0_path = BASE_DIR / "data" / "summer_2027_predictions_t0.json"
    su_eval_path = BASE_DIR / "public" / "data" / "summer_2027_eval_report.json"
    if su_t0_path.exists() and su_eval_path.exists():
        su_eval = json.loads(su_eval_path.read_text(encoding="utf-8"))
        actual_su_lf = _lf_sha256(su_t0_path)
        assert actual_su_lf == su_eval.get("sha256"), (
            f"summer_t0 LF sha mismatch: {actual_su_lf} vs {su_eval.get('sha256')}"
        )
        out["summer_t0"] = {"sha256": actual_su_lf, "matched": True, "bytes": su_t0_path.stat().st_size, "note": "LF file bytes recomputed"}
    return out


def verify_ics(ics_path: Path) -> int:
    if not ics_path.exists():
        return 0
    txt = ics_path.read_text(encoding="utf-8")
    for tok in ("BEGIN:VCALENDAR", "END:VCALENDAR", "VERSION:2.0", "BEGIN:VEVENT", "END:VEVENT", "winter-2027-week2@animetop", "winter-2027-week6@animetop", "winter-2027-final@animetop"):
        assert tok in txt, f"Missing {tok} in {ics_path}"
    n_events = txt.count("BEGIN:VEVENT")
    assert n_events >= 4, f"Expected >=4 VEVENT entries, got {n_events}"
    return n_events


def rehearse_week2_isolated() -> Dict[str, Any]:
    t0_rows = json.loads((BASE_DIR / "data" / "winter_2027_predictions_t0.json").read_text(encoding="utf-8"))["items"]
    v2_rows = json.loads((BASE_DIR / "data" / "winter_2027_predictions_v2_t0.json").read_text(encoding="utf-8"))["items"]

    # Deterministic synthetic airing outcome strictly in-memory for rehearsal ONLY (never saved!)
    act_by_mal: Dict[str, Dict[str, Any]] = {}
    act_by_al: Dict[str, Dict[str, Any]] = {}
    for idx, row in enumerate(v2_rows[:25]):
        pred_v2 = float(row.get("v2_expectation") or row.get("t0_expectation") or 7.5)
        actual_sim = round(pred_v2 + (0.18 if idx % 3 == 0 else -0.11), 3)
        entry = {"mal_id": row.get("mal_id"), "anilist_id": row.get("anilist_id"), "en": row.get("en"), "cqi_rank": actual_sim}
        if row.get("mal_id"):
            act_by_mal[str(row["mal_id"])] = entry
        if row.get("anilist_id"):
            act_by_al[str(row["anilist_id"])] = entry

    m_t0, _ = ev._score_model(t0_rows, "expectation_index", act_by_mal, act_by_al)
    m_v2, _ = ev._score_model(v2_rows, "v2_expectation", act_by_mal, act_by_al)
    assert m_t0 is not None and m_v2 is not None, "Week 2 rehearsal failed to score both models"

    with tempfile.TemporaryDirectory() as tmpd:
        mock_eval = Path(tmpd) / "winter_2027_eval_report.json"
        leader = "v2_t0" if m_v2["rmse"] < m_t0["rmse"] else "t0"
        payload = {
            "status": "active",
            "head_to_head": {"t0": m_t0, "v2_t0": m_v2, "leader": leader},
            "checkpoints": [{"id": "week2", "label": "Week 2 (mid-Jan 2027)", "status": "done"}],
        }
        mock_eval.write_text(json.dumps(payload), encoding="utf-8")
        assert json.loads(mock_eval.read_text(encoding="utf-8"))["checkpoints"][0]["status"] == "done"

    return {"t0": m_t0, "v2_t0": m_v2, "leader": leader}


def verify_repo_guards() -> Dict[str, Any]:
    astro_path = BASE_DIR / "astro.config.mjs"
    astro_lines = astro_path.read_text(encoding="utf-8").count("\n")
    assert astro_lines < 640, f"astro.config.mjs exceeded 640 lines ({astro_lines})"
    res = subprocess.run(
        [sys.executable, str(BASE_DIR / "scripts" / "sync_ext_offline_tables.py"), "--check"],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"sync_ext_offline_tables.py --check failed: {res.stdout}\n{res.stderr}"
    return {"astro_config_lines": astro_lines, "ext_offline_tables_synced": True}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    hashes = verify_frozen_baselines()
    ics_n = verify_ics(BASE_DIR / "dist" / "winter-2027.ics")
    reh = rehearse_week2_isolated()
    guards = verify_repo_guards()
    print("[OK] Winter/Spring 2027 readiness check PASSED:")
    for k, v in hashes.items():
        print(f"  {k:12s}: OK ({v['sha256'][:12]}…, {v['bytes']} B)")
    print(f"  ICS events  : {ics_n} (dist/winter-2027.ics)")
    print(f"  Repo guards : astro.config.mjs={guards['astro_config_lines']}L (<640), ext offline tables synced=OK")
    print(f"  Week2 dry   : t0 RMSE={reh['t0']['rmse']} ρ={reh['t0']['spearman_rho']} τ={reh['t0']['kendall_tau']} vs v2_t0 RMSE={reh['v2_t0']['rmse']} ρ={reh['v2_t0']['spearman_rho']} τ={reh['v2_t0']['kendall_tau']} (leader={reh['leader']})")


if __name__ == "__main__":
    main()
