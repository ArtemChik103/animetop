"""
Honest cross-corpus calibration audit between Reading Edition 5D ABSA and Anime 5D ABSA
(explaining and correcting the ~ -1.164 raw anime - source systematic offset on paired works).

Evaluates 3 strictly out-of-fold (5-fold CV) alignment methods on paired Reading->Anime titles:
  1. raw: raw (anime_axis - source_axis)
  2. mean_shift: removes global corpus offset (source + shift)
  3. affine_cv: per-axis linear map source -> anime scale
  4. z_aligned: within-corpus z-score difference (zero scale dependency)

Checks correlation with independent CQI Adaptation Delta (anime_cqi - source_cqi).
Outputs: public/data/reading_absa_cross_corpus_calibration.json
"""

from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent.parent
ANIME_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
OUT_PATH = BASE_DIR / "public" / "data" / "reading_absa_cross_corpus_calibration.json"

AXIS_PAIRS: List[Tuple[str, str]] = [
    ("plot", "plot"),
    ("characters", "characters"),
    ("pacing", "pacing"),
    ("art", "animation"),
]


def _get_sc(asp: Dict[str, Any], k: str) -> float | None:
    v = (asp or {}).get(k)
    if isinstance(v, dict):
        v = v.get("score")
    try:
        fv = float(v) if v is not None else None
        return fv if (fv is not None and fv > 0) else None
    except (TypeError, ValueError):
        return None


def _rho(a: List[float], b: List[float]) -> float:
    if len(a) < 10:
        return 0.0
    v = float(spearmanr(a, b).statistic)
    return round(v, 4) if np.isfinite(v) else 0.0


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    anime = json.loads(ANIME_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))
    an_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime}

    # Global corpus means/stds across ALL titles with ABSA (not just paired)
    src_stats: Dict[str, Tuple[float, float]] = {}
    an_stats: Dict[str, Tuple[float, float]] = {}
    for rk, ak in AXIS_PAIRS:
        sv = [v for r in reading if (v := _get_sc(r.get("aspects") or {}, rk)) is not None]
        av = [v for a in anime if (v := _get_sc(a.get("aspects") or {}, ak)) is not None]
        src_stats[rk] = (float(np.mean(sv)), float(np.std(sv)) or 1.0) if len(sv) >= 5 else (7.0, 1.0)
        an_stats[ak] = (float(np.mean(av)), float(np.std(av)) or 1.0) if len(av) >= 5 else (7.0, 1.0)

    paired: List[Dict[str, Any]] = []
    for r in reading:
        ad = r.get("anime_adaptation")
        if not isinstance(ad, dict) or not r.get("aspects"):
            continue
        an = an_by_mal.get(str(ad.get("mal_id") or ""))
        if not an or not an.get("aspects"):
            continue
        cqi_delta = r.get("adaptation_delta")
        if cqi_delta is None:
            ac = an.get("cqi_rank") or an.get("cqi")
            rc = r.get("cqi_rank") or r.get("cqi")
            cqi_delta = (float(ac) - float(rc)) if (ac and rc) else None
        if cqi_delta is None:
            continue
        axes_d = {}
        for rk, ak in AXIS_PAIRS:
            sv = _get_sc(r["aspects"], rk)
            av = _get_sc(an["aspects"], ak)
            if sv is not None and av is not None:
                axes_d[f"{ak}_vs_{rk}"] = (sv, av)
        if axes_d:
            paired.append({
                "id": str(r["id"]),
                "en": str(r.get("en") or ""),
                "cat": str(r.get("reading_category") or ""),
                "cqi_delta": float(cqi_delta),
                "axes": axes_d,
            })

    per_axis: Dict[str, Any] = {}
    all_raw_d: List[float] = []
    all_ms_d: List[float] = []
    all_z_d: List[float] = []
    all_cqi_d: List[float] = []

    for rk, ak in AXIS_PAIRS:
        key = f"{ak}_vs_{rk}"
        pts = [(p["axes"][key][0], p["axes"][key][1], p["cqi_delta"]) for p in paired if key in p["axes"]]
        if len(pts) < 20:
            continue
        s_arr = np.array([x[0] for x in pts], dtype=float)
        a_arr = np.array([x[1] for x in pts], dtype=float)
        c_arr = np.array([x[2] for x in pts], dtype=float)
        raw_bias = float(np.mean(a_arr - s_arr))
        raw_mae = float(np.mean(np.abs(a_arr - s_arr)))

        sub_idx = list(range(len(pts)))
        rng_a = random.Random(42)
        rng_a.shuffle(sub_idx)
        sub_folds = [sub_idx[i::5] for i in range(5)]
        ms_errs, aff_errs = [], []
        ms_signed, z_signed = [], []
        sm, ss = src_stats[rk]
        am, as_ = an_stats[ak]
        for fi in range(5):
            vs = set(sub_folds[fi])
            tr = [i for i in range(len(pts)) if i not in vs]
            bias_f = float(np.mean(a_arr[tr] - s_arr[tr]))
            slope, icpt = np.polyfit(s_arr[tr], a_arr[tr], 1)
            for i in sub_folds[fi]:
                d_ms = a_arr[i] - (s_arr[i] + bias_f)
                d_aff = a_arr[i] - (slope * s_arr[i] + icpt)
                d_z = ((a_arr[i] - am) / as_) - ((s_arr[i] - sm) / ss)
                ms_errs.append(abs(d_ms))
                aff_errs.append(abs(d_aff))
                ms_signed.append(float(d_ms))
                z_signed.append(float(d_z))
                all_raw_d.append(float(a_arr[i] - s_arr[i]))
                all_ms_d.append(float(d_ms))
                all_z_d.append(float(d_z))
                all_cqi_d.append(float(c_arr[i]))

        slope_full, icpt_full = np.polyfit(s_arr, a_arr, 1)
        per_axis[key] = {
            "n_pairs": len(pts),
            "source_corpus_mean": round(sm, 3),
            "anime_corpus_mean": round(am, 3),
            "corpus_offset_anime_minus_source": round(am - sm, 3),
            "paired_mean_anime_minus_source": round(raw_bias, 3),
            "raw_mae": round(raw_mae, 4),
            "oof_mean_shift_mae": round(float(np.mean(ms_errs)), 4),
            "oof_affine_mae": round(float(np.mean(aff_errs)), 4),
            "affine_slope": round(float(slope_full), 3),
            "affine_intercept": round(float(icpt_full), 3),
            "rho_raw_delta_vs_cqi_delta": _rho(list(a_arr - s_arr), list(c_arr)),
            "rho_z_delta_vs_cqi_delta": _rho([((a_arr[i] - am) / as_) - ((s_arr[i] - sm) / ss) for i in range(len(pts))], list(c_arr)),
        }

    # Global title-level comparison
    title_raw, title_ms, title_z, title_cqi = [], [], [], []
    global_offset = float(np.mean(all_raw_d)) if all_raw_d else 0.0
    for p in paired:
        rd_l, ms_l, zd_l = [], [], []
        for rk, ak in AXIS_PAIRS:
            key = f"{ak}_vs_{rk}"
            if key not in p["axes"]:
                continue
            sv, av = p["axes"][key]
            sm, ss = src_stats[rk]
            am, as_ = an_stats[ak]
            rd_l.append(av - sv)
            ms_l.append((av - sv) - global_offset)
            zd_l.append(((av - am) / as_) - ((sv - sm) / ss))
        if rd_l:
            title_raw.append(float(np.mean(rd_l)))
            title_ms.append(float(np.mean(ms_l)))
            title_z.append(float(np.mean(zd_l)))
            title_cqi.append(p["cqi_delta"])

    report = {
        "n_paired_titles": len(paired),
        "n_axis_observations": len(all_raw_d),
        "global_raw_offset_anime_minus_source": round(global_offset, 3),
        "global_mean_cqi_adaptation_delta": round(float(np.mean(title_cqi)), 3) if title_cqi else 0.0,
        "residual_unexplained_scale_bias": round(global_offset - (float(np.mean(title_cqi)) if title_cqi else 0.0), 3),
        "validity_vs_cqi_delta": {
            "rho_raw_axis_delta": _rho(title_raw, title_cqi),
            "rho_mean_shift_axis_delta": _rho(title_ms, title_cqi),
            "rho_within_corpus_z_delta": _rho(title_z, title_cqi),
            "mean_abs_error_raw_vs_cqi_delta": round(float(np.mean(np.abs(np.array(title_raw) - np.array(title_cqi)))), 3) if title_cqi else 0.0,
            "mean_abs_error_shifted_vs_cqi_delta": round(float(np.mean(np.abs(np.array(title_ms) - np.array(title_cqi)))), 3) if title_cqi else 0.0,
        },
        "per_axis": per_axis,
        "verdict": (
            "Raw Reading-vs-Anime ABSA scores contain a systematic rubric/corpus shift (~"
            f"{global_offset:+.2f} vs CQI Δ {float(np.mean(title_cqi)) if title_cqi else 0.0:+.2f}). "
            "Always interpret SourceVsAnime comparisons using within-corpus z-scores or mean-shifted deltas."
        ),
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] Cross-corpus ABSA calibration (n={len(paired)}): offset={global_offset:+.3f}, "
        f"CQI Δ={report['global_mean_cqi_adaptation_delta']:+.3f}, "
        f"ρ(raw)={report['validity_vs_cqi_delta']['rho_raw_axis_delta']} vs "
        f"ρ(z)={report['validity_vs_cqi_delta']['rho_within_corpus_z_delta']}"
    )


if __name__ == "__main__":
    main()
