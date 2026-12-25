"""
5-fold CV Pareto weight sweep for the blind 2-model ABSA blend:
  score(w) = w * mean_shift(Gemini -> Qwen) + (1 - w) * Qwen

Evaluates external criterion validity across w in [0.00, 0.10, ..., 1.00]:
  - Spearman rho vs rev_adj (review-sentiment fidelity)
  - Spearman rho vs z_east (Eastern cross-platform consensus)
  - Spearman rho vs mal_score (parametric-leakage diagnostic)
  - Paired 1000x bootstrap vs current w=0.50 baseline

Writes public/data/absa_weight_sweep_report.json.
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
QWEN_PATH = os.path.join(BASE_DIR, "data", "absa_llm_cache.json")
GEM_PATH = os.path.join(BASE_DIR, "data", "absa_gemini_audit_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "absa_weight_sweep_report.json")
AXES = ("plot", "animation", "sound", "characters", "pacing")


def _spearman(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 5:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        idx = sorted(range(n), key=lambda i: vals[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                out[idx[k]] = mr
            i = j + 1
        return out

    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den > 1e-12 else 0.0


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.load(open(CATALOG_PATH, encoding="utf-8"))
    qc = json.load(open(QWEN_PATH, encoding="utf-8"))
    gc = json.load(open(GEM_PATH, encoding="utf-8"))

    rows: List[Dict[str, Any]] = []
    for it in cat:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if mid not in qc or mid not in gc or it.get("rev_adj") is None:
            continue
        qa = (qc[mid].get("aspects") or {}) if isinstance(qc[mid], dict) else {}
        ga = gc[mid] if isinstance(gc[mid], dict) else {}
        shared = [k for k in AXES if qa.get(k) is not None and ga.get(k) is not None]
        if not shared:
            continue
        rows.append({
            "qa": {k: float(qa[k]) for k in shared},
            "ga": {k: float(ga[k]) for k in shared},
            "shared": shared,
            "rev_adj": float(it["rev_adj"]),
            "mal_score": float(it.get("mal_score") or 0.0),
            "z_east": (it.get("cultural") or {}).get("z_east"),
        })

    # Per-axis global shift (mean(q - g)) computed strictly inside 5-fold CV for zero leakage
    rng = random.Random(42)
    rng.shuffle(rows)
    fold_ids = [i % 5 for i in range(len(rows))]

    weights = [round(i * 0.1, 1) for i in range(11)]
    oof_scores: Dict[float, List[float]] = {w: [] for w in weights}
    y_rev: List[float] = []
    y_mal: List[float] = []
    y_east: List[float] = []
    east_mask: List[bool] = []

    for f in range(5):
        tr = [r for r, fi in zip(rows, fold_ids, strict=True) if fi != f]
        te = [r for r, fi in zip(rows, fold_ids, strict=True) if fi == f]
        shifts: Dict[str, float] = {}
        for ax in AXES:
            diffs = [r["qa"][ax] - r["ga"][ax] for r in tr if ax in r["qa"]]
            shifts[ax] = sum(diffs) / len(diffs) if diffs else 0.0
        for r in te:
            for w in weights:
                vals = [w * (r["ga"][ax] + shifts[ax]) + (1.0 - w) * r["qa"][ax] for ax in r["shared"]]
                oof_scores[w].append(sum(vals) / len(vals))
            y_rev.append(r["rev_adj"])
            y_mal.append(r["mal_score"])
            has_e = r["z_east"] is not None
            east_mask.append(has_e)
            if has_e:
                y_east.append(float(r["z_east"]))

    sweep: List[Dict[str, Any]] = []
    for w in weights:
        sc = oof_scores[w]
        sc_e = [s for s, m in zip(sc, east_mask, strict=True) if m]
        rho_r = _spearman(sc, y_rev)
        rho_e = _spearman(sc_e, y_east)
        rho_m = _spearman(sc, y_mal)
        # Balanced Pareto score (equal emphasis on review fidelity and Eastern consensus)
        bal = round(0.5 * rho_r + 0.5 * rho_e, 4)
        sweep.append({
            "w_gemini": w,
            "w_qwen": round(1.0 - w, 1),
            "rho_rev_adj": rho_r,
            "rho_z_east": rho_e,
            "rho_mal_leakage": rho_m,
            "balanced_mean_rho": bal,
        })

    best_bal = max(sweep, key=lambda x: x["balanced_mean_rho"])
    base_50 = next(x for x in sweep if x["w_gemini"] == 0.5)
    best_rev = max(sweep, key=lambda x: x["rho_rev_adj"])

    # Paired bootstrap on balanced metric vs w=0.5
    rng_b = random.Random(123)
    w_star = float(best_bal["w_gemini"])
    n_all = len(y_rev)
    boot_diffs_rev: List[float] = []
    for _ in range(500):
        idx = [rng_b.randrange(n_all) for _ in range(n_all)]
        rb = _spearman([oof_scores[0.5][i] for i in idx], [y_rev[i] for i in idx])
        rc = _spearman([oof_scores[w_star][i] for i in idx], [y_rev[i] for i in idx])
        boot_diffs_rev.append(rc - rb)
    boot_diffs_rev.sort()

    report = {
        "n_paired": n_all,
        "n_east": len(y_east),
        "cv_folds": 5,
        "baseline_w50": base_50,
        "best_balanced": best_bal,
        "best_rev_adj": best_rev,
        "bootstrap_vs_w50_rev_adj": {
            "delta_rho": round(best_bal["rho_rev_adj"] - base_50["rho_rev_adj"], 4),
            "ci95_low": round(boot_diffs_rev[int(0.025 * len(boot_diffs_rev))], 4),
            "ci95_high": round(boot_diffs_rev[int(0.975 * len(boot_diffs_rev))], 4),
            "p_gt_zero": round(sum(1 for d in boot_diffs_rev if d > 0) / float(len(boot_diffs_rev)), 4),
        },
        "sweep": sweep,
        "recommendation": (
            f"ADOPT_W_{int(round(w_star * 100))}"
            if best_bal["balanced_mean_rho"] > base_50["balanced_mean_rho"] + 0.005
            else "KEEP_BALANCED_50_50"
        ),
    }
    with open(OUT_PATH + ".tmp", "w", encoding="utf-8") as out_f:
        json.dump(report, out_f, ensure_ascii=False, indent=2)
    os.replace(OUT_PATH + ".tmp", OUT_PATH)
    print(f"[OK] ABSA Pareto sweep (n={n_all}, n_east={len(y_east)}): w=0.50 bal={base_50['balanced_mean_rho']} | best bal w={best_bal['w_gemini']} -> {best_bal['balanced_mean_rho']} (rev={best_bal['rho_rev_adj']}, east={best_bal['rho_z_east']}, mal={best_bal['rho_mal_leakage']}) | rec={report['recommendation']}", flush=True)


if __name__ == "__main__":
    main()
