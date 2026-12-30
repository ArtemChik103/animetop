"""
Build ABSA 5D Aspect Impact Decomposition Report from strictly observed catalog data.
Fits standardized Ridge regression (lambda=1.0) with 5-fold CV R^2 and bootstrap 95% CIs
to quantify how Plot, Animation, Sound, Characters, and Pacing relate to:
  1. East - West Z-score gap (observed cultural disagreement)
  2. Delta vs MAL (cqi_rank - mal_score)
  3. 2-4Y aging drift estimate (from rating_decay_report.json, clearly labeled)
Writes public/data/absa_impact_report.json.
"""

from __future__ import annotations

import json
import math
import random
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "absa_impact_report.json"
ASPECTS = ["plot", "animation", "sound", "characters", "pacing"]


def _solve_linear(a: List[List[float]], b: List[float]) -> List[float]:
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        diag = m[col][col]
        if abs(diag) < 1e-12:
            diag = 1e-12
        for j in range(col, n + 1):
            m[col][j] /= diag
        for r in range(n):
            if r != col:
                fac = m[r][col]
                for j in range(col, n + 1):
                    m[r][j] -= fac * m[col][j]
    return [m[i][n] for i in range(n)]


def _ridge_fit(xs: List[List[float]], ys: List[float], lam: float = 1.0) -> Tuple[float, List[float]]:
    n = len(xs)
    p = len(xs[0])
    mx = [sum(xs[i][j] for i in range(n)) / n for j in range(p)]
    my = sum(ys) / n
    xtx = [[0.0] * p for _ in range(p)]
    xty = [0.0] * p
    for i in range(n):
        dx = [xs[i][j] - mx[j] for j in range(p)]
        dy = ys[i] - my
        for j in range(p):
            xty[j] += dx[j] * dy
            for k in range(p):
                xtx[j][k] += dx[j] * dx[k]
    for j in range(p):
        xtx[j][j] += lam
    coef = _solve_linear(xtx, xty)
    intercept = my - sum(coef[j] * mx[j] for j in range(p))
    return intercept, coef


def _rank_list(vals: List[float]) -> List[float]:
    idx = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[idx[j + 1]] == vals[idx[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[idx[k]] = avg_r
        i = j + 1
    return ranks


def _pearson(a: List[float], b: List[float]) -> float:
    n = len(a)
    if n < 3:
        return 0.0
    ma = sum(a) / n
    mb = sum(b) / n
    num = sum((a[i] - ma) * (b[i] - mb) for i in range(n))
    da = math.sqrt(sum((a[i] - ma) ** 2 for i in range(n)))
    db = math.sqrt(sum((b[i] - mb) ** 2 for i in range(n)))
    return num / (da * db) if (da > 1e-12 and db > 1e-12) else 0.0


def _spearman(a: List[float], b: List[float]) -> float:
    return _pearson(_rank_list(a), _rank_list(b))


def _analyze_target(
    rows: List[Tuple[List[float], float]],
    target_id: str,
    label: str,
    is_model_target: bool,
    lam: float = 1.0,
    n_boot: int = 400,
    seed: int = 42,
) -> Optional[Dict[str, Any]]:
    if len(rows) < 40:
        return None
    xs_raw = [r[0] for r in rows]
    ys = [r[1] for r in rows]
    n = len(rows)
    p = len(ASPECTS)

    # Standardize predictors (mean 0, sd 1) so beta coefficients are directly comparable
    means = [statistics.mean(x[j] for x in xs_raw) for j in range(p)]
    sds = [max(1e-9, statistics.pstdev(x[j] for x in xs_raw)) for j in range(p)]
    xs = [[(x[j] - means[j]) / sds[j] for j in range(p)] for x in xs_raw]

    _, beta = _ridge_fit(xs, ys, lam=lam)

    # 5-fold deterministic CV R^2
    rng_cv = random.Random(seed)
    order = list(range(n))
    rng_cv.shuffle(order)
    preds = [0.0] * n
    folds = 5
    for f in range(folds):
        val_idx = set(order[f::folds])
        tr_x = [xs[i] for i in range(n) if i not in val_idx]
        tr_y = [ys[i] for i in range(n) if i not in val_idx]
        b0, bf = _ridge_fit(tr_x, tr_y, lam=lam)
        for i in val_idx:
            preds[i] = b0 + sum(bf[j] * xs[i][j] for j in range(p))
    my = sum(ys) / n
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((ys[i] - preds[i]) ** 2 for i in range(n))
    cv_r2 = 1.0 - (ss_res / max(1e-12, ss_tot))

    # Bootstrap 95% CIs on standardized Ridge betas
    rng_b = random.Random(seed + 100)
    boot_betas: List[List[float]] = [[] for _ in range(p)]
    for _ in range(n_boot):
        idxs = [rng_b.randrange(n) for _ in range(n)]
        bx = [xs[i] for i in idxs]
        by = [ys[i] for i in idxs]
        _, bb = _ridge_fit(bx, by, lam=lam)
        for j in range(p):
            boot_betas[j].append(bb[j])

    aspect_rows = []
    for j, asp in enumerate(ASPECTS):
        sb = sorted(boot_betas[j])
        lo = sb[int(0.025 * len(sb))]
        hi = sb[int(0.975 * len(sb))]
        rho = _spearman([x[j] for x in xs_raw], ys)
        sig = (lo > 0 and hi > 0) or (lo < 0 and hi < 0)
        aspect_rows.append({
            "aspect": asp,
            "beta_std": round(beta[j], 4),
            "ci95": [round(lo, 4), round(hi, 4)],
            "spearman_rho": round(rho, 4),
            "significant_95": sig,
        })
    aspect_rows.sort(key=lambda r: abs(r["beta_std"]), reverse=True)

    return {
        "id": target_id,
        "label": label,
        "n": n,
        "is_model_target": is_model_target,
        "ridge_lambda": lam,
        "cv5_r2": round(cv_r2, 4),
        "cv5_pearson": round(_pearson(ys, preds), 4),
        "target_mean": round(my, 4),
        "target_std": round(statistics.pstdev(ys), 4),
        "aspects": aspect_rows,
    }


def _extract_aspects(row: Dict[str, Any]) -> Optional[List[float]]:
    asp = row.get("aspects")
    if not isinstance(asp, dict):
        return None
    vals: List[float] = []
    for k in ASPECTS:
        raw = asp.get(k)
        if isinstance(raw, dict):
            raw = raw.get("score")
        if raw is None:
            return None
        try:
            vals.append(float(raw))
        except (TypeError, ValueError):
            return None
    return vals


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    dec_path = PUB / "rating_decay_report.json"
    dec_by_mal = json.loads(dec_path.read_text(encoding="utf-8")).get("by_mal_id") or {} if dec_path.exists() else {}

    ew_rows: List[Tuple[List[float], float]] = []
    delta_rows: List[Tuple[List[float], float]] = []
    decay_rows: List[Tuple[List[float], float]] = []
    ew_notable_rows: List[Tuple[List[float], float]] = []

    for row in cat:
        vec = _extract_aspects(row)
        if vec is None:
            continue
        cult = row.get("cultural") or {}
        if cult.get("z_east") is not None and cult.get("z_west") is not None:
            ew = float(cult["z_east"]) - float(cult["z_west"])
            ew_rows.append((vec, ew))
            if int(row.get("members") or 0) >= 25000:
                ew_notable_rows.append((vec, ew))
        mal = float(row.get("mal_score") or 0.0)
        if mal > 0:
            cqi = float(row["cqi_rank"] if row.get("cqi_rank") is not None else (row.get("cqi") or 0.0))
            delta_rows.append((vec, cqi - mal))
        mid = str(row.get("mal_id") or row.get("id") or "")
        d_info = dec_by_mal.get(mid)
        if d_info and d_info.get("drift") is not None:
            decay_rows.append((vec, float(d_info["drift"])))

    targets = [
        _analyze_target(ew_rows, "east_minus_west", "East − West z-gap (observed)", False, lam=1.0, seed=42),
        _analyze_target(ew_notable_rows, "east_minus_west_notable", "East − West z-gap (≥25k members)", False, lam=1.0, seed=43),
        _analyze_target(delta_rows, "delta_vs_mal", "Honest CQI − MAL (observed)", False, lam=1.0, seed=44),
        _analyze_target(decay_rows, "decay_2_4y_est", "2–4Y aging drift (model estimate)", True, lam=1.0, seed=45),
    ]
    targets_clean = [t for t in targets if t is not None]

    out = {
        "schema": "absa_impact_decomposition_v1",
        "aspect_order": ASPECTS,
        "method": "Standardized OLS/Ridge (lambda=1.0) on 5D blind ABSA scores, 5-fold CV R^2, bootstrap 95% CI (B=400)",
        "targets": targets_clean,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] ABSA Impact Decomposition: {len(targets_clean)} targets")
    for t in targets_clean:
        top = ", ".join(f"{a['aspect']}={a['beta_std']:+.3f}{'*' if a['significant_95'] else ''}" for a in t["aspects"])
        print(f"  {t['id']:26s} n={t['n']:4d} CV-R²={t['cv5_r2']:+.3f} (r={t['cv5_pearson']:+.3f}) | {top}")


if __name__ == "__main__":
    main()
