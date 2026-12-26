"""
Honest Signal-Dilution Diagnostic for AnimeTop Honest CQI.
Explains why the holdout lift of `West + rev_adj` vs `West avg` moves from
strong significant lift on strict 3-platform pools (N~486) to diluted lift on the
expanded full catalog (N>1100). Computes 2000x paired bootstrap 95% CIs across:
  - confidence_tier (high / medium / low)
  - era (<2010, 2010-2016, 2017-2020, 2021-2023, 2024-2026)
  - audience members (<150K, 150K-400K, 400K-1M, >1M)
  - observed eastern platforms count (1, 2, 3)
  - eastern vote volume (<1000, 1000-5000, 5000-20000, >20000)
  - review presence / centering depth (centered_reviews_count)

Writes data/signal_dilution_report.json and public/data/signal_dilution_report.json.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import sys
from typing import Any, Callable, Dict, List

import numpy as np
from scipy.stats import rankdata as _scipy_rankdata

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "signal_dilution_report.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "signal_dilution_report.json")


def _rankdata(arr: np.ndarray) -> np.ndarray:
    return np.asarray(_scipy_rankdata(arr), dtype=float)


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 6:
        return 0.0
    rx = _rankdata(x)
    ry = _rankdata(y)
    rx -= rx.mean()
    ry -= ry.mean()
    denom = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    return float((rx * ry).sum() / denom) if denom > 1e-12 else 0.0


def _bootstrap_delta(
    west: np.ndarray,
    west_rev: np.ndarray,
    east: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> Dict[str, Any]:
    n = len(east)
    if n < 15:
        return {
            "n": n,
            "rho_west": round(_spearman(west, east), 4),
            "rho_west_rev": round(_spearman(west_rev, east), 4),
            "delta_rho": round(_spearman(west_rev, east) - _spearman(west, east), 4),
            "ci95_low": None,
            "ci95_high": None,
            "p_gt_zero": None,
            "sig95": False,
        }
    r_w = _spearman(west, east)
    r_wr = _spearman(west_rev, east)
    rng = np.random.default_rng(seed)
    deltas = np.empty(n_boot, dtype=float)
    chunk = 250
    for start in range(0, n_boot, chunk):
        end = min(n_boot, start + chunk)
        idx = rng.integers(0, n, size=(end - start, n))
        rt = _scipy_rankdata(east[idx], axis=1)
        rt -= rt.mean(axis=1, keepdims=True)
        nt = np.sum(rt * rt, axis=1)
        rw = _scipy_rankdata(west[idx], axis=1)
        rw -= rw.mean(axis=1, keepdims=True)
        rwr = _scipy_rankdata(west_rev[idx], axis=1)
        rwr -= rwr.mean(axis=1, keepdims=True)
        dw = np.sqrt(np.sum(rw * rw, axis=1) * nt)
        dwr = np.sqrt(np.sum(rwr * rwr, axis=1) * nt)
        rho_wr = np.where((nt > 1e-12) & (dwr > 1e-12), np.sum(rwr * rt, axis=1) / np.where(dwr > 1e-12, dwr, 1.0), 0.0)
        rho_w = np.where((nt > 1e-12) & (dw > 1e-12), np.sum(rw * rt, axis=1) / np.where(dw > 1e-12, dw, 1.0), 0.0)
        deltas[start:end] = np.where(nt > 1e-12, rho_wr - rho_w, 0.0)
    deltas.sort()
    lo = float(deltas[int(0.025 * n_boot)])
    hi = float(deltas[int(0.975 * n_boot)])
    p_gt = float(np.mean(deltas > 0))
    return {
        "n": n,
        "rho_west": round(r_w, 4),
        "rho_west_rev": round(r_wr, 4),
        "delta_rho": round(r_wr - r_w, 4),
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
        "p_gt_zero": round(p_gt, 4),
        "sig95": lo > 0,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))

    records: List[Dict[str, Any]] = []
    for x in catalog:
        cult = x.get("cultural") or {}
        zs = cult.get("z_scores") or {}
        votes = cult.get("platform_votes") or {}
        e_vals = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        if not e_vals or cult.get("mal") is None or cult.get("anilist") is None:
            continue
        west = 0.5 * float(cult["mal"]) + 0.5 * float(cult["anilist"])
        east = sum(e_vals) / len(e_vals)
        rev = float(x.get("rev_adj") or 0.0)
        # Exact match with animetop.core.validation.run_full_catalog_holdout_benchmark
        west_rev = west + rev
        east_votes = int(votes.get("bangumi") or 0) + int(votes.get("anidb") or 0) + int(votes.get("filmarks") or 0)
        yr = int(x["year"]) if str(x.get("year") or "").isdigit() else 0
        members = int((x.get("sequel_info") or {}).get("members_root") or x.get("members") or 0)
        records.append({
            "west": west,
            "west_rev": west_rev,
            "east": east,
            "rev_adj": rev,
            "conf": str(x.get("confidence_tier") or "medium"),
            "year": yr,
            "members": members,
            "east_n": len(e_vals),
            "east_votes": east_votes,
            "has_rev": abs(rev) > 1e-4,
            "has_absa": bool(x.get("why_loved")),
        })

    def _slice_stats(label: str, pred: Callable[[Dict[str, Any]], bool], seed: int) -> Dict[str, Any]:
        sub = [r for r in records if pred(r)]
        if not sub:
            return {"label": label, "n": 0, "rho_west": None, "rho_west_rev": None, "delta_rho": None, "ci95_low": None, "ci95_high": None, "p_gt_zero": None, "sig95": False}
        res = _bootstrap_delta(
            np.array([r["west"] for r in sub]),
            np.array([r["west_rev"] for r in sub]),
            np.array([r["east"] for r in sub]),
            n_boot=2000,
            seed=seed,
        )
        res["label"] = label
        return res

    slice_specs: List[tuple[str, str, Callable[[Dict[str, Any]], bool], int]] = [
        ("overall", "All holdout titles", lambda r: True, 42),
        ("by_confidence", "High", lambda r: r["conf"] == "high", 101),
        ("by_confidence", "Medium", lambda r: r["conf"] == "medium", 102),
        ("by_confidence", "Low", lambda r: r["conf"] == "low", 103),
        ("by_east_platforms", "3/3 East (BGM+ADB+FM)", lambda r: r["east_n"] == 3, 201),
        ("by_east_platforms", "2/3 East", lambda r: r["east_n"] == 2, 202),
        ("by_east_platforms", "1/3 East", lambda r: r["east_n"] == 1, 203),
        ("by_era", "<2010", lambda r: 0 < r["year"] < 2010, 301),
        ("by_era", "2010–2016", lambda r: 2010 <= r["year"] <= 2016, 302),
        ("by_era", "2017–2020", lambda r: 2017 <= r["year"] <= 2020, 303),
        ("by_era", "2021–2023", lambda r: 2021 <= r["year"] <= 2023, 304),
        ("by_era", "2024–2026", lambda r: r["year"] >= 2024, 305),
        ("by_members", "<150K", lambda r: r["members"] < 150_000, 401),
        ("by_members", "150K–400K", lambda r: 150_000 <= r["members"] < 400_000, 402),
        ("by_members", "400K–1M", lambda r: 400_000 <= r["members"] < 1_000_000, 403),
        ("by_members", ">1M", lambda r: r["members"] >= 1_000_000, 404),
        ("by_east_votes", "<2 000 votes", lambda r: r["east_votes"] < 2000, 501),
        ("by_east_votes", "2K–10K votes", lambda r: 2000 <= r["east_votes"] < 10_000, 502),
        ("by_east_votes", "10K–40K votes", lambda r: 10_000 <= r["east_votes"] < 40_000, 503),
        ("by_east_votes", ">40K votes", lambda r: r["east_votes"] >= 40_000, 504),
        ("by_review_signal", "Has non-zero rev_adj", lambda r: r["has_rev"], 601),
        ("by_review_signal", "Zero/thin rev_adj", lambda r: not r["has_rev"], 602),
        ("by_review_signal", "Has LLM ABSA", lambda r: r["has_absa"], 603),
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
        results = list(pool.map(lambda sp: (sp[0], _slice_stats(sp[1], sp[2], sp[3])), slice_specs))
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for gname, item in results:
        grouped.setdefault(gname, []).append(item)

    report: Dict[str, Any] = {
        "total_holdout_n": len(records),
        "method": "Exact match to validation.py: Spearman(0.5*(MAL+AL) + rev_adj, mean_z(East)) vs Spearman(0.5*(MAL+AL), mean_z(East)), 2000x paired bootstrap",
        "overall": grouped["overall"][0],
        "by_confidence": grouped["by_confidence"],
        "by_east_platforms": grouped["by_east_platforms"],
        "by_era": grouped["by_era"],
        "by_members": grouped["by_members"],
        "by_east_votes": grouped["by_east_votes"],
        "by_review_signal": grouped["by_review_signal"],
    }

    for path in (OUT_DATA, OUT_PUB):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        os.replace(path + ".tmp", path)
    print(f"[OK] Signal dilution audit (N={len(records)}): overall Δρ={report['overall']['delta_rho']} P(>0)={report['overall']['p_gt_zero']}")
    for k in ("by_confidence", "by_east_platforms", "by_era", "by_members"):
        print(f"  {k}:", [(r["label"], r["n"], r["delta_rho"], r["p_gt_zero"]) for r in report[k]])


if __name__ == "__main__":
    main()
