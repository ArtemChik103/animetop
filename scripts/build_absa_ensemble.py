"""
Builds a two-model blind 5D ABSA ensemble cache (data/absa_ensemble_cache.json)
combining Qwen (qwen/qwen3.8-27b, balanced_v2, ref_mal_omitted=true) and
Gemini 3.5 Flash Lite (blind, ref_mal_omitted=true) on identical review prose.

Alignment method:
  - Per-axis mean shift: bias_axis = mean(gemini_axis - qwen_axis) over all matched pairs.
  - gemini_aligned_axis = clip(1.0, 10.0, gemini_axis - bias_axis).
  - ensemble_axis = round(0.5 * qwen_axis + 0.5 * gemini_aligned_axis, 2) when both exist,
    otherwise uses the available model value.
  - Records absa_models and absa_disagreement (mean |qwen - gemini_aligned| across shared axes).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
QWEN_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
GEMINI_PATH = BASE_DIR / "data" / "absa_gemini_audit_cache.json"
OUT_PATH = BASE_DIR / "data" / "absa_ensemble_cache.json"
AXES = ("plot", "animation", "sound", "characters", "pacing")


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

    # 1. Estimate per-axis calibration bias (Gemini - Qwen) over blind matched pairs
    diffs: Dict[str, List[float]] = {k: [] for k in AXES}
    for mid, q_ent in qwen_cache.items():
        if not isinstance(q_ent, dict) or mid not in gem_cache:
            continue
        q_asp = q_ent.get("aspects") or {}
        g_asp = gem_cache[mid] or {}
        for k in AXES:
            qv, gv = q_asp.get(k), g_asp.get(k)
            if qv is not None and gv is not None:
                diffs[k].append(float(gv) - float(qv))

    axis_bias: Dict[str, float] = {
        k: round(sum(vals) / len(vals), 4) if vals else 0.0 for k, vals in diffs.items()
    }

    # 2. Blend per title
    titles_out: Dict[str, Dict[str, Any]] = {}
    dual_count = 0
    disagreements: List[float] = []

    for mid, q_ent in qwen_cache.items():
        if not isinstance(q_ent, dict):
            continue
        q_asp = q_ent.get("aspects") or {}
        g_asp = gem_cache.get(mid)
        if not isinstance(g_asp, dict):
            continue

        blended: Dict[str, Optional[float]] = {}
        shared_abs: List[float] = []
        for k in AXES:
            qv = q_asp.get(k)
            gv = g_asp.get(k)
            if qv is not None and gv is not None:
                qf = float(qv)
                gf_aligned = max(1.0, min(10.0, float(gv) - axis_bias[k]))
                blended[k] = round(0.5 * qf + 0.5 * gf_aligned, 2)
                shared_abs.append(abs(qf - gf_aligned))
            elif qv is not None:
                blended[k] = round(float(qv), 2)
            elif gv is not None:
                blended[k] = round(max(1.0, min(10.0, float(gv) - axis_bias[k])), 2)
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
            }

    payload = {
        "method": "0.5 * qwen + 0.5 * (gemini - per_axis_bias)",
        "axis_bias_gemini_minus_qwen": axis_bias,
        "dual_model_titles": dual_count,
        "mean_aligned_disagreement_mae": round(sum(disagreements) / len(disagreements), 3) if disagreements else 0.0,
        "titles": titles_out,
    }
    tmp = OUT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(OUT_PATH)
    print(
        f"[OK] ABSA ensemble cache built: {dual_count} dual-model titles, "
        f"mean aligned MAE={payload['mean_aligned_disagreement_mae']}, bias={axis_bias}"
    )


if __name__ == "__main__":
    main()
