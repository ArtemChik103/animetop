"""
Shared helper for reading JSON caches that may exist as uncompressed .json or compressed .json.gz.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any


def load_json_or_gz(path: str | Path, default: Any = None) -> Any:
    """Load JSON from `path`, falling back to `path + '.gz'` when only the archive exists."""
    p = Path(path)
    if p.exists():
        with p.open("r", encoding="utf-8") as f:
            return json.load(f)
    gz = Path(f"{p}.gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default
