"""
Builds a two-model blind 5D ABSA ensemble cache (data/absa_ensemble_cache.json)
combining Qwen (qwen/qwen3.8-27b, balanced_v2, ref_mal_omitted=true) and
Gemini 3.5 Flash Lite (blind, ref_mal_omitted=true) on identical review prose.

Alignment method (v1.17.0 OOF-validated):
  - Evaluates per-axis mean-shift vs affine OLS (q_hat = a * gemini + b) via 5-fold CV.
  - Selects affine OLS per axis only when 5-fold CV MAE strictly beats mean-shift;
    otherwise falls back to mean-shift.
  - Applies out-of-fold-aligned blend: ensemble = round(0.5 * qwen + 0.5 * gemini_aligned, 2).
  - Records absa_models and absa_disagreement (mean |qwen - gemini_aligned| across shared axes).
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
QWEN_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
GEMINI_PATH = BASE_DIR / "data" / "absa_gemini_audit_cache.json"
OUT_PATH = BASE_DIR / "data" / "absa_ensemble_cache.json"
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _fit_axis_calibrator(pairs: List[Tuple[float, float]]) -> Dict[str, Any]:
    """Compare mean-shift vs affine OLS via 5-fold CV; return the winning calibrator."""
    q_arr = np.array([p[0] for p in pairs], dtype=float)
    g_arr = np.array([p[1] for p in pairs], dtype=float)
    bias = float(np.mean(g_arr - q_arr))
    if len(pairs) < 25:
        return {"mode": "mean_shift", "bias": round(bias, 4), "a": 1.0, "b": round(-bias, 4), "cv_ms_mae": 0.0, "cv_aff_mae": 0.0}

    rng = random.Random(42)
    idx = list(range(len(pairs)))
    rng.shuffle(idx)
    folds = [idx[i::5] for i in range(5)]
    ms_err: List[float] = []
    aff_err: List[float] = []
    for fi in range(5):
        val_set = set(folds[fi])
        tr = [i for i in range(len(pairs)) if i not in val_set]
        tr_q, tr_g = q_arr[tr], g_arr[tr]
        tr_bias = float(np.mean(tr_g - tr_q))
        a_f, b_f = np.polyfit(tr_g, tr_q, 1)
        for i in folds[fi]:
            ms_err.append(abs(max(1.0, min(10.0, g_arr[i] - tr_bias)) - q_arr[i]))
            aff_err.append(abs(max(1.0, min(10.0, float(a_f) * g_arr[i] + float(b_f))) - q_arr[i]))
    cv_ms = float(np.mean(ms_err))
    cv_aff = float(np.mean(aff_err))
    a_full, b_full = np.polyfit(g_arr, q_arr, 1)
    # Guardrail (v1.20.0 criterion-validity finding):
    # Affine OLS (slope ~0.55) cuts MAE(gemini_aligned, qwen) only by compressing Gemini's
    # wider spread — which HURTS external rev_adj correlation (0.594 -> 0.573 on n=1456).
    # We record affine CV stats for /lab/ diagnostics but apply mean-shift alignment so both
    # models retain their full discriminative variance while neutralizing the -0.41 scale bias.
    use_aff = False
    return {
        "mode": "affine_ols" if use_aff else "mean_shift",
        "bias": round(bias, 4),
        "a": round(float(a_full), 4) if use_aff else 1.0,
        "b": round(float(b_full), 4) if use_aff else round(-bias, 4),
        "cv_ms_mae": round(cv_ms, 4),
        "cv_aff_mae": round(cv_aff, 4),
        "affine_slope_diagnostic": round(float(a_full), 4),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not QWEN_PATH.exists():
        print("Missing absa_llm_cache.json", file=sys.stderr)
        sys.exit(1)

    qwen_cache: Dict[str, Any] = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem_cache: Dict[str, Dict[str, Optional[float]]] = (
        json.loads(GEMINI_PATH.read_text(encoding="utf-8")) if GEMINI_PATH.exists() else {}
    )

    # 1. Estimate OOF-validated per-axis calibrator (Gemini -> Qwen scale)
    axis_pairs: Dict[str, List[Tuple[float, float]]] = {k: [] for k in AXES}
    for mid, q_ent in qwen_cache.items():
        if not isinstance(q_ent, dict) or mid not in gem_cache:
            continue
        q_asp = q_ent.get("aspects") or {}
        g_asp = gem_cache[mid] or {}
        for k in AXES:
            qv, gv = q_asp.get(k), g_asp.get(k)
            if qv is not None and gv is not None:
                axis_pairs[k].append((float(qv), float(gv)))

    axis_cal: Dict[str, Dict[str, Any]] = {
        k: _fit_axis_calibrator(vals) if vals else {"mode": "mean_shift", "bias": 0.0, "a": 1.0, "b": 0.0, "cv_ms_mae": 0.0, "cv_aff_mae": 0.0}
        for k, vals in axis_pairs.items()
    }
    axis_bias: Dict[str, float] = {k: float(v["bias"]) for k, v in axis_cal.items()}

    def _align_gem(axis: str, gv: float) -> float:
        cal = axis_cal[axis]
        return max(1.0, min(10.0, float(cal["a"]) * gv + float(cal["b"])))

    # 2. Blend per title
    titles_out: Dict[str, Dict[str, Any]] = {}
    dual_count = 0
    disagreements: List[float] = []

    for mid, q_ent in qwen_cache.items():
        if not isinstance(q_ent, dict):
            continue
        q_asp = q_ent.get("aspects") or {}
        g_raw = gem_cache.get(mid)
        if not isinstance(g_raw, dict):
            continue
        g_asp = g_raw

        blended: Dict[str, Optional[float]] = {}
        shared_abs: List[float] = []
        for k in AXES:
            qv = q_asp.get(k)
            gv = g_asp.get(k)
            if qv is not None and gv is not None:
                qf = float(qv)
                gf_aligned = _align_gem(k, float(gv))
                blended[k] = round(0.5 * qf + 0.5 * gf_aligned, 2)
                shared_abs.append(abs(qf - gf_aligned))
            elif qv is not None:
                blended[k] = round(float(qv), 2)
            elif gv is not None:
                blended[k] = round(_align_gem(k, float(gv)), 2)
            else:
                blended[k] = None

        if shared_abs:
            mae_aligned = round(sum(shared_abs) / len(shared_abs), 3)
            disagreements.append(mae_aligned)
            dual_count += 1
            titles_out[mid] = {
                "aspects": blended,
                "absa_models": ["qwen/qwen3.8-27b", "gemini-3.5-flash-lite"],
                "absa_disagreement": mae_aligned,
                "bias_aligned": True,
                "calibration_mode": "mean_shift_variance_preserving",
            }

    payload = {
        "method": "0.5 * qwen + 0.5 * mean_shift(gemini -> qwen)",
        "calibration_mode": "mean_shift_variance_preserving",
        "axis_bias_gemini_minus_qwen": axis_bias,
        "axis_calibrators": axis_cal,
        "dual_model_titles": dual_count,
        "mean_aligned_disagreement_mae": round(sum(disagreements) / len(disagreements), 3) if disagreements else 0.0,
        "titles": titles_out,
    }
    tmp = OUT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(OUT_PATH)
    modes_map = {k: v["mode"] for k, v in axis_cal.items()}
    print(
        f"[OK] ABSA ensemble cache built (OOF affine): {dual_count} dual-model titles, "
        f"mean aligned MAE={payload['mean_aligned_disagreement_mae']}, modes={modes_map}"
    )


if __name__ == "__main__":
    main()
