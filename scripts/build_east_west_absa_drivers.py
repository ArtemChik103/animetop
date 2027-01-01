"""Build East-West ABSA drivers by era audit (v1.73.0).

Directly extends v1.72.0's 60-year East-West taste flip (east_west_decade_shift.json):
fits standardized Ridge regression (lambda=1.0) of (z_east - z_west) on the 5 blind
2-model ABSA aspects (plot, animation, sound, characters, pacing) within each era
(1960s-1980s, 1990s, 2000s, 2010s, 2020s) with 2,000x seeded bootstrap 95% CIs,
plus direct 2020s vs pre-2000 shift CIs and standalone-only sensitivity check.
"""

from __future__ import annotations

import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
OUT_PATH = ROOT / "public" / "data" / "east_west_absa_drivers.json"

AXES: Tuple[str, ...] = ("plot", "animation", "sound", "characters", "pacing")
ERAS: Tuple[Tuple[str, int, int], ...] = (
    ("1960s-1980s", 1960, 1989),
    ("1990s", 1990, 1999),
    ("2000s", 2000, 2009),
    ("2010s", 2010, 2019),
    ("2020s", 2020, 2029),
)
BOOT_ITERS = 2000
RIDGE_LAMBDA = 1.0


def _solve_linear(a: List[List[float]], b: List[float]) -> List[float]:
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        if abs(m[col][col]) < 1e-12:
            return [0.0] * n
        for r in range(col + 1, n):
            fac = m[r][col] / m[col][col]
            for k in range(col, n + 1):
                m[r][k] -= fac * m[col][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = m[r][n] - sum(m[r][k] * x[k] for k in range(r + 1, n))
        x[r] = s / m[r][r]
    return x


def _mean_std(vals: Sequence[float]) -> Tuple[float, float]:
    n = len(vals)
    if n == 0:
        return 0.0, 1.0
    mu = sum(vals) / n
    var = sum((v - mu) ** 2 for v in vals) / max(1, n)
    sd = math.sqrt(var)
    return mu, sd if sd > 1e-9 else 1.0


def _fit_ridge(rows: Sequence[Tuple[List[float], float]], lam: float = RIDGE_LAMBDA) -> List[float]:
    n = len(rows)
    p = len(AXES)
    if n < p + 5:
        return [0.0] * p
    xs = [[r[0][j] for r in rows] for j in range(p)]
    ys = [r[1] for r in rows]
    x_stats = [_mean_std(xs[j]) for j in range(p)]
    y_mu, y_sd = _mean_std(ys)
    zx = [[(r[0][j] - x_stats[j][0]) / x_stats[j][1] for j in range(p)] for r in rows]
    zy = [(r[1] - y_mu) / y_sd for r in rows]
    xtx = [[0.0] * p for _ in range(p)]
    xty = [0.0] * p
    for i in range(n):
        xi = zx[i]
        yi = zy[i]
        for j in range(p):
            xty[j] += xi[j] * yi
            for k in range(p):
                xtx[j][k] += xi[j] * xi[k]
    for j in range(p):
        xtx[j][j] += lam
    return _solve_linear(xtx, xty)


def _rank_list(vals: Sequence[float]) -> List[float]:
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


def _spearman(x: Sequence[float], y: Sequence[float]) -> float:
    if len(x) < 6:
        return 0.0
    rx = _rank_list(x)
    ry = _rank_list(y)
    mx, sx = _mean_std(rx)
    my, sy = _mean_std(ry)
    return sum((rx[i] - mx) * (ry[i] - my) for i in range(len(x))) / (len(x) * sx * sy)


def _fit_with_bootstrap(rows: Sequence[Tuple[List[float], float]], seed: int) -> Dict[str, Any]:
    rng = random.Random(seed)
    n = len(rows)
    point = _fit_ridge(rows)
    # 5-fold OOF R2 on standardized y
    ys_all = [r[1] for r in rows]
    ym_all, ys_all_sd = _mean_std(ys_all)
    folds = 5
    perm = list(range(n))
    rng.shuffle(perm)
    sse = 0.0
    sst = 0.0
    for f in range(folds):
        val_idx = set(perm[f::folds])
        tr = [rows[i] for i in range(n) if i not in val_idx]
        va = [rows[i] for i in range(n) if i in val_idx]
        if len(tr) < 15 or not va:
            continue
        x_stats = [_mean_std([r[0][j] for r in tr]) for j in range(len(AXES))]
        y_mu, y_sd = _mean_std([r[1] for r in tr])
        beta = _fit_ridge(tr)
        for xv, yv in va:
            zx = [(xv[j] - x_stats[j][0]) / x_stats[j][1] for j in range(len(AXES))]
            pred = y_mu + y_sd * sum(beta[j] * zx[j] for j in range(len(AXES)))
            sse += (yv - pred) ** 2
            sst += (yv - ym_all) ** 2
    oof_r2 = round(1.0 - sse / sst, 4) if sst > 1e-9 else 0.0

    boots: List[List[float]] = [[] for _ in AXES]
    for _ in range(BOOT_ITERS):
        sample = [rows[rng.randrange(n)] for _ in range(n)]
        b = _fit_ridge(sample)
        for j in range(len(AXES)):
            boots[j].append(b[j])
    axes_out: Dict[str, Any] = {}
    for j, ax in enumerate(AXES):
        s_b = sorted(boots[j])
        lo = s_b[int(0.025 * BOOT_ITERS)]
        hi = s_b[int(0.975 * BOOT_ITERS)]
        rho = _spearman([r[0][j] for r in rows], ys_all)
        axes_out[ax] = {
            "beta": round(point[j], 4),
            "ci95": [round(lo, 4), round(hi, 4)],
            "spearman": round(rho, 4),
            "mean_aspect": round(_mean_std([r[0][j] for r in rows])[0], 3),
        }
    return {
        "n": n,
        "mean_ew": round(ym_all, 4),
        "std_ew": round(ys_all_sd, 4),
        "oof_r2": oof_r2,
        "axes": axes_out,
        "_raw_boots": boots,
        "_raw_point": point,
    }


def _extract_row(it: Dict[str, Any]) -> Tuple[List[float], float] | None:
    cult = it.get("cultural") or {}
    ze = cult.get("z_east")
    zw = cult.get("z_west")
    if ze is None or zw is None:
        return None
    models = it.get("absa_models") or []
    if len(models) < 2:
        return None
    asp = it.get("aspects") or {}
    vals: List[float] = []
    for ax in AXES:
        v = asp.get(ax)
        if v is None:
            return None
        vals.append(float(v))
    return vals, float(ze) - float(zw)


def main() -> None:
    cat_raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    items = list(cat_raw.values()) if isinstance(cat_raw, dict) else list(cat_raw)

    by_era_rows: Dict[str, List[Tuple[List[float], float]]] = {lbl: [] for lbl, _, _ in ERAS}
    by_era_standalone: Dict[str, List[Tuple[List[float], float]]] = {lbl: [] for lbl, _, _ in ERAS}
    total_valid = 0

    for it in items:
        yr = it.get("year")
        if not yr:
            continue
        row = _extract_row(it)
        if row is None:
            continue
        total_valid += 1
        y_int = int(yr)
        is_seq = bool((it.get("sequel_info") or {}).get("is_sequel"))
        for lbl, lo, hi in ERAS:
            if lo <= y_int <= hi:
                by_era_rows[lbl].append(row)
                if not is_seq:
                    by_era_standalone[lbl].append(row)
                break

    era_results: List[Dict[str, Any]] = []
    era_raw: Dict[str, Dict[str, Any]] = {}
    for idx, (lbl, lo, hi) in enumerate(ERAS):
        res = _fit_with_bootstrap(by_era_rows[lbl], seed=1730 + idx)
        era_raw[lbl] = res
        sa_rows = by_era_standalone[lbl]
        sa_beta = _fit_ridge(sa_rows) if len(sa_rows) >= 25 else None
        era_results.append({
            "era": lbl,
            "year_range": [lo, hi],
            "n": res["n"],
            "mean_ew": res["mean_ew"],
            "std_ew": res["std_ew"],
            "oof_r2": res["oof_r2"],
            "axes": res["axes"],
            "standalone_n": len(sa_rows),
            "standalone_beta": {ax: round(sa_beta[j], 4) for j, ax in enumerate(AXES)} if sa_beta else {},
        })

    # Direct shift: 2020s minus pre-2000 (pooled 1960s-1990s)
    pre2000_rows = by_era_rows["1960s-1980s"] + by_era_rows["1990s"]
    pre2000_res = _fit_with_bootstrap(pre2000_rows, seed=1739)
    modern_res = era_raw["2020s"]

    shift_2020s_vs_pre2000: Dict[str, Any] = {}
    for j, ax in enumerate(AXES):
        diff_pt = modern_res["_raw_point"][j] - pre2000_res["_raw_point"][j]
        diffs = sorted(modern_res["_raw_boots"][j][k] - pre2000_res["_raw_boots"][j][k] for k in range(BOOT_ITERS))
        lo_ci = diffs[int(0.025 * BOOT_ITERS)]
        hi_ci = diffs[int(0.975 * BOOT_ITERS)]
        shift_2020s_vs_pre2000[ax] = {
            "pre2000_beta": round(pre2000_res["_raw_point"][j], 4),
            "modern_2020s_beta": round(modern_res["_raw_point"][j], 4),
            "diff": round(diff_pt, 4),
            "ci95": [round(lo_ci, 4), round(hi_ci, 4)],
            "significant_95": bool(lo_ci > 0 or hi_ci < 0),
        }

    # Global pooled reference
    all_rows = [r for rows in by_era_rows.values() for r in rows]
    pooled = _fit_with_bootstrap(all_rows, seed=1738)

    out = {
        "schema": "east_west_absa_drivers_v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": f"standardized_ridge_lambda_{RIDGE_LAMBDA}",
        "target": "z_east - z_west (negative beta = favors West; positive beta = favors East)",
        "bootstrap_iters": BOOT_ITERS,
        "total_2m_ew_titles": total_valid,
        "pooled": {
            "n": pooled["n"],
            "oof_r2": pooled["oof_r2"],
            "axes": pooled["axes"],
        },
        "pre2000_pooled": {
            "n": pre2000_res["n"],
            "mean_ew": pre2000_res["mean_ew"],
            "oof_r2": pre2000_res["oof_r2"],
            "axes": pre2000_res["axes"],
        },
        "by_era": era_results,
        "shift_2020s_vs_pre2000": shift_2020s_vs_pre2000,
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] Wrote {OUT_PATH.relative_to(ROOT)}: n={total_valid}, pre2000={pre2000_res['n']}, 2020s={modern_res['n']}")
    for ax in AXES:
        s = shift_2020s_vs_pre2000[ax]
        sig = "*" if s["significant_95"] else ""
        print(f"  {ax:10s}: pre2000={s['pre2000_beta']:+.4f} -> 2020s={s['modern_2020s_beta']:+.4f} (diff={s['diff']:+.4f} {s['ci95']}{sig})")


if __name__ == "__main__":
    main()
