"""Shared statistical utilities and constants for controlled scientific audits."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Tuple

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
READING_PATH = ROOT / "public" / "data" / "reading_catalog.json"
OUT_DIR = ROOT / "public" / "data"

AXES = ["plot", "animation", "sound", "characters", "pacing"]
REF_YEAR = 2027


def dump_min(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def ols_hc3(X: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float, float]:
    """OLS with MacKinnon-White HC3 heteroskedasticity-consistent standard errors."""
    n, k = X.shape
    xtx = X.T @ X
    try:
        xtx_inv = np.linalg.inv(xtx)
    except np.linalg.LinAlgError:
        xtx_inv = np.linalg.pinv(xtx + 1e-8 * np.eye(k))
    beta = xtx_inv @ (X.T @ y)
    resid = y - X @ beta
    h = np.einsum("ij,jk,ik->i", X, xtx_inv, X)
    denom = np.clip(1.0 - h, 1e-4, 1.0)
    w = (resid / denom) ** 2
    meat = (X * w[:, None]).T @ X
    cov = xtx_inv @ meat @ xtx_inv
    se = np.sqrt(np.maximum(np.diag(cov), 0.0))
    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / max(1, n - k)
    return beta, se, r2, adj_r2


def zscore(arr: np.ndarray) -> np.ndarray:
    s = float(np.std(arr))
    return (arr - float(np.mean(arr))) / s if s > 1e-12 else np.zeros_like(arr)


def norm_p(z: float) -> float:
    return float(2.0 * (1.0 - stats.norm.cdf(abs(z))))


def boot_ci(vals: np.ndarray, iters: int = 2000, seed: int = 42) -> List[float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(vals), size=(iters, len(vals)))
    means = vals[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def logistic_fit(X: np.ndarray, y: np.ndarray, l2: float = 1e-2, max_iter: int = 35) -> np.ndarray:
    """L2-regularized logistic regression via damped Newton-Raphson."""
    w = np.zeros(X.shape[1], dtype=float)
    reg = np.eye(X.shape[1]) * l2
    reg[0, 0] = 0.0
    for _ in range(max_iter):
        z = np.clip(X @ w, -20.0, 20.0)
        p = 1.0 / (1.0 + np.exp(-z))
        g = X.T @ (p - y) + reg @ w
        wt = np.maximum(p * (1.0 - p), 1e-6)
        H = (X * wt[:, None]).T @ X + reg
        try:
            step = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(H, g, rcond=None)[0]
        w -= step
        if float(np.max(np.abs(step))) < 1e-6:
            break
    return w


def era_bucket(yr: int) -> str:
    if yr <= 1999:
        return "pre2000"
    if yr <= 2009:
        return "2000s"
    if yr <= 2019:
        return "2010s"
    return "2020s"


def fmt_bucket(fmt: str) -> str:
    f = str(fmt or "").lower()
    if "movie" in f:
        return "movie"
    if "ova" in f:
        return "ova"
    if "ona" in f:
        return "ona"
    if "long" in f:
        return "long_running"
    return "tv"
