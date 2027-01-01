"""Frontend output shaping helpers extracted from enricher.py."""

from __future__ import annotations

import copy
from typing import Any, Dict, List


def strip_heavy_frontend_fields(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Returns a lean UI-ready copy dropping raw review text arrays."""
    drop_keys = {"reviews", "bayesian_core"}
    lean_items: List[Dict[str, Any]] = []
    for item in items:
        obj = {
            k: copy.deepcopy(v) if isinstance(v, (dict, list)) else v
            for k, v in item.items()
            if k not in drop_keys
        }
        lean_items.append(obj)
    return lean_items
