"""1-year recency & score decay audit for 2026 releases (read-only vs frozen retro_2026_final_snapshot)."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Dict, List

import numpy as np

from .common import OUT_DIR, boot_ci


def build_year_2026_1yr_decay(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    snap_path = OUT_DIR / "retro_2026_final_snapshot.json"
    snap_map: Dict[str, Dict[str, Any]] = {}
    if snap_path.exists():
        snap = json.loads(snap_path.read_text(encoding="utf-8"))
        rows = snap.get("items") or snap.get("top_titles") or snap.get("titles") or []
        if isinstance(rows, list):
            for r in rows:
                mid = str(r.get("mal_id") or r.get("id") or "")
                if mid:
                    snap_map[mid] = r

    y26 = [x for x in catalog if int(x.get("year") or 0) == 2026]
    trends = Counter(str(x.get("timeline_trend") or "flat") for x in y26)

    cqi_vals = np.array([float(x.get("cqi_rank") or x.get("cqi") or 0.0) for x in y26], dtype=float)
    mal_vals = np.array([float(x.get("mal_score") or 0.0) for x in y26], dtype=float)
    deltas = cqi_vals - mal_vals
    rev_vals = np.array([float(x.get("rev_adj") or 0.0) for x in y26], dtype=float)
    ew_vals = []
    for x in y26:
        cult = x.get("cultural") or {}
        if cult.get("z_east") is not None and cult.get("z_west") is not None:
            ew_vals.append(float(cult["z_east"]) - float(cult["z_west"]))
    ew_arr = np.array(ew_vals, dtype=float)

    by_fmt: Dict[str, Any] = {}
    for fmt in sorted({str(x.get("format_type") or "unknown") for x in y26}):
        sub = [x for x in y26 if str(x.get("format_type") or "unknown") == fmt]
        if len(sub) < 3:
            continue
        ds = np.array([float(x.get("cqi_rank") or 0.0) - float(x.get("mal_score") or 0.0) for x in sub])
        by_fmt[fmt] = {
            "n": len(sub),
            "mean_cqi": round(float(np.mean([float(x.get("cqi_rank") or 0.0) for x in sub])), 3),
            "mean_mal": round(float(np.mean([float(x.get("mal_score") or 0.0) for x in sub])), 3),
            "mean_delta": round(float(ds.mean()), 4),
            "mean_rev_adj": round(float(np.mean([float(x.get("rev_adj") or 0.0) for x in sub])), 4),
        }

    # Check delta vs frozen snapshot if overlap exists
    snap_diffs = []
    for x in y26:
        mid = str(x.get("mal_id") or x.get("id") or "")
        if mid in snap_map:
            sc = snap_map[mid].get("cqi_rank") or snap_map[mid].get("cqi")
            if sc is not None:
                snap_diffs.append(float(x.get("cqi_rank") or 0.0) - float(sc))

    top_risers = sorted(
        [x for x in y26 if x.get("delta") is not None],
        key=lambda x: float(x.get("delta") or 0.0),
        reverse=True,
    )[:6]
    top_drops = sorted(
        [x for x in y26 if x.get("delta") is not None],
        key=lambda x: float(x.get("delta") or 0.0),
    )[:6]

    return {
        "schema": "winter_2026_1yr_decay_v1",
        "generated_at": "2027-01-02",
        "checkpoint_note": "Read-only 2026 cohort audit on 2027-01-02 (frozen retro_2026_final_snapshot.json untouched).",
        "n_2026_titles": len(y26),
        "timeline_trends": dict(trends),
        "mean_cqi": round(float(cqi_vals.mean()), 4),
        "mean_mal": round(float(mal_vals.mean()), 4),
        "mean_delta_cqi_minus_mal": round(float(deltas.mean()), 4),
        "ci95_delta": boot_ci(deltas, iters=1500),
        "mean_rev_adj": round(float(rev_vals.mean()), 4),
        "mean_ew_gap": round(float(ew_arr.mean()), 4) if len(ew_arr) else None,
        "ew_n": int(len(ew_arr)),
        "snapshot_overlap_n": len(snap_diffs),
        "snapshot_mean_shift": round(float(np.mean(snap_diffs)), 4) if snap_diffs else None,
        "by_format": by_fmt,
        "top_cqi_lifts": [{"id": str(x.get("mal_id")), "en": str(x.get("en")), "delta": round(float(x.get("delta") or 0), 3), "cqi": round(float(x.get("cqi_rank") or 0), 3)} for x in top_risers],
        "top_cqi_drops": [{"id": str(x.get("mal_id")), "en": str(x.get("en")), "delta": round(float(x.get("delta") or 0), 3), "cqi": round(float(x.get("cqi_rank") or 0), 3)} for x in top_drops],
    }
