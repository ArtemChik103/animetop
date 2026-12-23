"""
Detailed inter-model disagreement audit for blind 2-model 5D ABSA (Qwen vs Gemini 3.5 Flash Lite).
Breaks down agreement, MAE, Spearman rho, and bias across:
  - each of the 5 aspect axes (plot, animation, sound, characters, pacing)
  - top genres
  - release eras (<2010, 2010-2016, 2017-2020, 2021-2023, 2024-2026)
  - top tropes
Compares 3 calibration methods on 5-fold CV (zero target leakage):
  - raw (no alignment)
  - mean_shift (subtract per-axis bias)
  - affine_ols (a * gemini + b fitted on train fold)
Writes data/absa_disagreement_report.json and public/data/absa_disagreement_report.json.
"""

from __future__ import annotations

import json
import os
import random
import sys
from collections import defaultdict
from typing import Any, Dict, List

import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QWEN_PATH = os.path.join(BASE_DIR, "data", "absa_llm_cache.json")
GEM_PATH = os.path.join(BASE_DIR, "data", "absa_gemini_audit_cache.json")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "absa_disagreement_report.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "absa_disagreement_report.json")
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _rankdata(arr: np.ndarray) -> np.ndarray:
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(len(arr), dtype=float)
    s = arr[order]
    n = len(arr)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and s[j + 1] == s[i]:
            j += 1
        ranks[order[i : j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 5:
        return 0.0
    rx = _rankdata(x)
    ry = _rankdata(y)
    rx -= rx.mean()
    ry -= ry.mean()
    den = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    return round(float((rx * ry).sum() / den), 4) if den > 1e-12 else 0.0


def _bucket_era(year: Any) -> str:
    if not str(year or "").isdigit():
        return "Unknown"
    y = int(year)
    if y < 2010:
        return "<2010"
    if y <= 2016:
        return "2010-2016"
    if y <= 2020:
        return "2017-2020"
    if y <= 2023:
        return "2021-2023"
    return "2024-2026"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    qwen = json.load(open(QWEN_PATH, encoding="utf-8"))
    gem = json.load(open(GEM_PATH, encoding="utf-8"))
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
    cat_by_mid = {str(x.get("mal_id") or x.get("id")): x for x in catalog}

    pairs: List[Dict[str, Any]] = []
    archived_outside_catalog = 0
    for mid, q_ent in qwen.items():
        if not isinstance(q_ent, dict) or mid not in gem or not isinstance(gem[mid], dict):
            continue
        qa = q_ent.get("aspects") or {}
        ga = gem[mid] or {}
        qs, gs = [], []
        axis_map: Dict[str, tuple[float, float]] = {}
        for k in AXES:
            qv, gv = qa.get(k), ga.get(k)
            if qv is not None and gv is not None:
                qf, gf = float(qv), float(gv)
                qs.append(qf)
                gs.append(gf)
                axis_map[k] = (qf, gf)
        if not qs:
            continue
        meta = cat_by_mid.get(str(mid))
        if meta is None:
            archived_outside_catalog += 1
            continue
        pairs.append({
            "mal_id": str(mid),
            "en": str(meta.get("en") or mid),
            "year": meta.get("year"),
            "era": _bucket_era(meta.get("year")),
            "genres": list(meta.get("genres") or []),
            "tropes": list(meta.get("tropes") or []),
            "members": int(meta.get("members") or 0),
            "n_axes": len(axis_map),
            "mal_score": float(meta.get("mal_score") or 0.0),
            "q_mean": sum(qs) / len(qs),
            "g_mean": sum(gs) / len(gs),
            "axes": axis_map,
        })

    # Per-axis stats + 5-fold CV calibration comparison
    rng = random.Random(42)
    per_axis: List[Dict[str, Any]] = []
    for k in AXES:
        ap = [(p["axes"][k][0], p["axes"][k][1]) for p in pairs if k in p["axes"]]
        if len(ap) < 20:
            continue
        q_arr = np.array([a[0] for a in ap], dtype=float)
        g_arr = np.array([a[1] for a in ap], dtype=float)
        raw_mae = float(np.mean(np.abs(g_arr - q_arr)))
        bias = float(np.mean(g_arr - q_arr))

        idx = list(range(len(ap)))
        rng.shuffle(idx)
        folds = [idx[i::5] for i in range(5)]
        ms_err: List[float] = []
        aff_err: List[float] = []
        slopes: List[float] = []
        for fi in range(5):
            val_set = set(folds[fi])
            tr_i = [i for i in range(len(ap)) if i not in val_set]
            tr_q, tr_g = q_arr[tr_i], g_arr[tr_i]
            tr_bias = float(np.mean(tr_g - tr_q))
            # Affine OLS: q_hat = a * g + b
            a, b = np.polyfit(tr_g, tr_q, 1)
            slopes.append(float(a))
            for i in folds[fi]:
                ms_err.append(abs((g_arr[i] - tr_bias) - q_arr[i]))
                aff_pred = max(1.0, min(10.0, float(a) * g_arr[i] + float(b)))
                aff_err.append(abs(aff_pred - q_arr[i]))

        per_axis.append({
            "axis": k,
            "n": len(ap),
            "spearman": _spearman(q_arr, g_arr),
            "bias_gem_minus_qwen": round(bias, 4),
            "raw_mae": round(raw_mae, 4),
            "cv_mean_shift_mae": round(float(np.mean(ms_err)), 4),
            "cv_affine_mae": round(float(np.mean(aff_err)), 4),
            "affine_slope": round(float(np.mean(slopes)), 4),
        })

    # Overall mean-shift bias for slice breakdowns (aligned MAE)
    ov_bias = float(np.mean([p["g_mean"] - p["q_mean"] for p in pairs])) if pairs else 0.0

    def _group_stats(key_fn) -> List[Dict[str, Any]]:
        buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for p in pairs:
            for g in key_fn(p):
                buckets[g].append(p)
        rows = []
        for name, arr in buckets.items():
            if len(arr) < 20:
                continue
            qv = np.array([x["q_mean"] for x in arr], dtype=float)
            gv = np.array([x["g_mean"] for x in arr], dtype=float)
            rows.append({
                "label": name,
                "n": len(arr),
                "spearman": _spearman(qv, gv),
                "raw_mae": round(float(np.mean(np.abs(gv - qv))), 4),
                "aligned_mae": round(float(np.mean(np.abs((gv - ov_bias) - qv))), 4),
                "bias": round(float(np.mean(gv - qv)), 4),
                "qwen_std": round(float(np.std(qv)), 3),
                "gemini_std": round(float(np.std(gv)), 3),
                "mean_shared_axes": round(float(np.mean([x["n_axes"] for x in arr])), 2),
                "median_members": int(np.median([x["members"] for x in arr])),
            })
        return sorted(rows, key=lambda r: -r["aligned_mae"])

    by_genre = _group_stats(lambda p: p["genres"] or ["Other"])
    by_era = sorted(_group_stats(lambda p: [p["era"]]), key=lambda r: r["label"])
    by_trope = _group_stats(lambda p: p["tropes"][:6])[:14]

    # Top disagreements (after bias alignment)
    disagree_sorted = sorted(
        pairs,
        key=lambda p: abs((p["g_mean"] - ov_bias) - p["q_mean"]),
        reverse=True,
    )[:12]
    largest_gaps = [
        {
            "mal_id": p["mal_id"],
            "en": p["en"],
            "year": p["year"],
            "qwen_mean": round(p["q_mean"], 2),
            "gemini_mean": round(p["g_mean"], 2),
            "gemini_aligned": round(p["g_mean"] - ov_bias, 2),
            "abs_gap": round(abs((p["g_mean"] - ov_bias) - p["q_mean"]), 2),
        }
        for p in disagree_sorted
    ]

    report = {
        "n_pairs": len(pairs),
        "archived_outside_catalog": archived_outside_catalog,
        "overall_bias_gemini_minus_qwen": round(ov_bias, 4),
        "overall_spearman": _spearman(
            np.array([p["q_mean"] for p in pairs], dtype=float),
            np.array([p["g_mean"] for p in pairs], dtype=float),
        ),
        "overall_raw_mae": round(float(np.mean([abs(p["g_mean"] - p["q_mean"]) for p in pairs])), 4),
        "overall_aligned_mae": round(float(np.mean([abs((p["g_mean"] - ov_bias) - p["q_mean"]) for p in pairs])), 4),
        "per_axis": per_axis,
        "by_genre": by_genre[:16],
        "by_era": by_era,
        "by_trope": by_trope,
        "largest_gaps": largest_gaps,
    }

    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(
        f"[OK] ABSA disagreement audit (n={len(pairs)}): ρ={report['overall_spearman']}, "
        f"raw MAE={report['overall_raw_mae']}, aligned MAE={report['overall_aligned_mae']}, bias={ov_bias:+.3f}"
    )


if __name__ == "__main__":
    main()
