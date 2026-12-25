"""Pure statistical & date helpers extracted from validation.py."""

from __future__ import annotations

import math
from datetime import datetime
from typing import List, Optional


def _spearman_corr(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 2 or len(y) != n:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        indexed = sorted(enumerate(vals), key=lambda p: p[1])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(indexed[j][1] - indexed[j + 1][1]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                r[indexed[k][0]] = mr
            i = j + 1
        return r

    rx = _ranks(x)
    ry = _ranks(y)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=False))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    if den < 1e-12:
        return 0.0
    return round(num / den, 4)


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
