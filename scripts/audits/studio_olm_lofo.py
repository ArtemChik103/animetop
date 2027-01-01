"""Leave-one-franchise-out (LOFO) & winsorized audit of significant studio premiums (OLM, TMS, Toei, bones)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any, Dict, List

import numpy as np

from .common import era_bucket, fmt_bucket, norm_p, ols_hc3, zscore

TARGET_STUDIOS = ("OLM", "TMS Entertainment", "Toei Animation", "bones")


def _fit_studio_coef(rows: List[Dict[str, Any]], studio: str, winsor: bool = False) -> Dict[str, Any]:
    n = len(rows)
    y = np.array([r["delta"] for r in rows], dtype=float)
    if winsor:
        lo, hi = np.percentile(y, [2.5, 97.5])
        y = np.clip(y, lo, hi)
    cols = [np.ones(n)]
    for e in ("2000s", "2010s", "2020s"):
        cols.append(np.array([1.0 if r["era"] == e else 0.0 for r in rows]))
    for f in ("movie", "ova", "ona", "long_running"):
        cols.append(np.array([1.0 if r["fmt"] == f else 0.0 for r in rows]))
    cols.append(np.array([r["is_seq"] for r in rows]))
    cols.append(zscore(np.array([r["log_mem"] for r in rows])))
    obs_arr = np.array([r["obs"] for r in rows])
    cols.append(obs_arr - obs_arr.mean())
    for eb in ("cour_14_26", "long_27_52", "mega_53plus", "single"):
        cols.append(np.array([1.0 if r["ep_b"] == eb else 0.0 for r in rows]))
    cols.append(np.array([1.0 if r["studio"] == studio else 0.0 for r in rows]))
    X = np.column_stack(cols)
    b, se, _, _ = ols_hc3(X, y)
    coef = float(b[-1])
    s = float(se[-1])
    z = coef / s if s > 1e-9 else 0.0
    return {"coef": round(coef, 4), "se": round(s, 4), "p": round(norm_p(z), 4), "sig": bool(norm_p(z) < 0.05)}


def _ep_b(ep: int) -> str:
    if ep <= 1:
        return "single"
    if ep <= 13:
        return "cour_1_13"
    if ep <= 26:
        return "cour_14_26"
    if ep <= 52:
        return "long_27_52"
    return "mega_53plus"


def build_studio_olm_lofo_audit(catalog: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for it in catalog:
        cqi = float(it.get("cqi_rank") or it.get("cqi") or 0.0)
        mal = float(it.get("mal_score") or 0.0)
        yr = int(it.get("year") or 0)
        if not (cqi and mal and yr > 0):
            continue
        seq = it.get("sequel_info") or {}
        fid = str(seq.get("franchise_id") or it.get("mal_id") or it.get("id") or "")
        rows.append({
            "id": str(it.get("mal_id") or it.get("id") or ""),
            "en": str(it.get("en") or ""),
            "studio": str(it.get("studio") or "Unknown").strip(),
            "fid": fid,
            "delta": cqi - mal,
            "era": era_bucket(yr),
            "fmt": fmt_bucket(str(it.get("format_type") or "")),
            "ep_b": _ep_b(int(it.get("episodes") or 12)),
            "is_seq": 1.0 if seq.get("is_sequel") else 0.0,
            "log_mem": math.log10(max(100, int(it.get("members") or 100))),
            "obs": float(len((it.get("cultural") or {}).get("observed_platforms") or [])),
            "has_bgm": "bangumi" in ((it.get("cultural") or {}).get("observed_platforms") or []),
            "has_adb": "anidb" in ((it.get("cultural") or {}).get("observed_platforms") or []),
        })

    studios_out = []
    for st in TARGET_STUDIOS:
        st_rows = [r for r in rows if r["studio"] == st]
        if len(st_rows) < 15:
            continue
        base = _fit_studio_coef(rows, st, winsor=False)
        win = _fit_studio_coef(rows, st, winsor=True)

        # Group by franchise to find the biggest leverage franchise
        by_fid: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for r in st_rows:
            by_fid[r["fid"]].append(r)
        top_fr = sorted(by_fid.items(), key=lambda kv: -len(kv[1]))[:5]
        lofo_runs = []
        for fid, items in top_fr:
            lead_name = min(items, key=lambda x: len(x["en"]))["en"]
            dropped = [r for r in rows if not (r["studio"] == st and r["fid"] == fid)]
            fit = _fit_studio_coef(dropped, st, winsor=False)
            lofo_runs.append({
                "franchise_id": fid,
                "label": lead_name,
                "dropped_n": len(items),
                "mean_delta_dropped": round(float(np.mean([x["delta"] for x in items])), 3),
                "coef_without": fit["coef"],
                "p_without": fit["p"],
                "still_sig": fit["sig"],
            })

        # Biggest single-title drivers inside the studio
        top_pos = sorted(st_rows, key=lambda r: -r["delta"])[:4]
        top_neg = sorted(st_rows, key=lambda r: r["delta"])[:4]
        era_mix = dict(Counter(r["era"] for r in st_rows))
        studios_out.append({
            "studio": st,
            "n": len(st_rows),
            "raw_mean_delta": round(float(np.mean([r["delta"] for r in st_rows])), 4),
            "median_delta": round(float(np.median([r["delta"] for r in st_rows])), 4),
            "bgm_coverage_pct": round(float(np.mean([100.0 if r["has_bgm"] else 0.0 for r in st_rows])), 1),
            "anidb_coverage_pct": round(float(np.mean([100.0 if r["has_adb"] else 0.0 for r in st_rows])), 1),
            "era_mix": era_mix,
            "base_hc3": base,
            "winsorized_2p5_97p5": win,
            "lofo_top_franchises": lofo_runs,
            "top_positive_titles": [{"id": r["id"], "en": r["en"], "delta": round(r["delta"], 3), "era": r["era"]} for r in top_pos],
            "top_negative_titles": [{"id": r["id"], "en": r["en"], "delta": round(r["delta"], 3), "era": r["era"]} for r in top_neg],
        })

    olm = next((s for s in studios_out if s["studio"] == "OLM"), None)
    olm_note = ""
    if olm:
        worst_lofo = min(olm["lofo_top_franchises"], key=lambda x: x["coef_without"])
        olm_note = (
            f"OLM (n={olm['n']}) base={olm['base_hc3']['coef']:+.3f} (p={olm['base_hc3']['p']}), "
            f"winsorized={olm['winsorized_2p5_97p5']['coef']:+.3f}, "
            f"even dropping '{worst_lofo['label']}' (n={worst_lofo['dropped_n']}) keeps {worst_lofo['coef_without']:+.3f} "
            f"(still_sig={worst_lofo['still_sig']})."
        )
    return {
        "schema": "studio_olm_lofo_audit_v1",
        "generated_at": "2027-01-02",
        "studios": studios_out,
        "verdict": olm_note,
    }
