import json
import os
from typing import Any, Dict, List

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def get_all_time_top100_raw(force_pristine: bool = False) -> List[Dict[str, Any]]:
    """Returns raw metadata for the top anime masterpieces candidate pool (300 candidates)."""
    cand_path = os.path.join(_BASE_DIR, "data", "candidates", "candidates_all_time.json")
    if not force_pristine and os.path.exists(cand_path):
        with open(cand_path, encoding="utf-8") as f:
            return json.load(f)

    pristine_path = os.path.join(_BASE_DIR, "data", "catalogs", "all_time_pristine.json")
    with open(pristine_path, encoding="utf-8") as f:
        return json.load(f)


get_all_time_top300_raw = get_all_time_top100_raw
