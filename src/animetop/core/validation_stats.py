"""Pure statistical & date helpers extracted from validation.py."""

from __future__ import annotations

import math
from datetime import datetime
from typing import List, Optional

import numpy as np
from scipy.stats import rankdata as _scipy_rankdata


def _spearman_corr(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 2 or len(y) != n:
        return 0.0
    rx = _scipy_rankdata(np.round(x, 9))
    ry = _scipy_rankdata(np.round(y, 9))
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = float(np.sqrt(np.dot(rx, rx) * np.dot(ry, ry)))
    if den < 1e-12:
        return 0.0
    return round(float(np.dot(rx, ry) / den), 4)


def _rmse(preds: List[float], targets: List[float]) -> float:
    return round(math.sqrt(sum((p - t) ** 2 for p, t in zip(preds, targets, strict=False)) / max(1, len(preds))), 4)


def _mae(preds: List[float], targets: List[float]) -> float:
    return round(sum(abs(p - t) for p, t in zip(preds, targets, strict=False)) / max(1, len(preds)), 4)


def _parse_date(d_str: str) -> Optional[datetime]:
    if not d_str:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(d_str[:19], fmt)
        except ValueError:
            pass
    return None
