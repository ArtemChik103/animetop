"""Fast JSON I/O, title normalization, and Eastern vote-count loaders."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, List

try:
    import orjson as _orjson
except ImportError:
    _orjson = None  # type: ignore[assignment]


def ensure_dirs(dirs: List[str]) -> None:
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def norm_title_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())


def dump_json_fast(path: str, payload: Any, pretty: bool = False) -> None:
    tmp_path = f"{path}.{os.getpid()}.tmp"
    if _orjson is not None:
        opts = _orjson.OPT_INDENT_2 if pretty else 0
        raw = _orjson.dumps(payload, option=opts)
        with open(tmp_path, "wb") as bf:
            bf.write(raw)
    else:
        with open(tmp_path, "w", encoding="utf-8") as f:
            if pretty:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            else:
                json.dump(payload, f, ensure_ascii=False)
    for attempt in range(5):
        try:
            os.replace(tmp_path, path)
            return
        except OSError:
            if attempt >= 4:
                raise
            time.sleep(0.2 * (attempt + 1))


def load_json_fast(path: str) -> Any:
    if _orjson is not None:
        with open(path, "rb") as bf:
            return _orjson.loads(bf.read())
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_eastern_votes(base_dir: str) -> tuple[Dict[str, int], Dict[str, int], Dict[str, int]]:
    bgm_votes_map: Dict[str, int] = {}
    adb_votes_map: Dict[str, int] = {}
    fm_votes_map: Dict[str, int] = {}
    for fn, dst in (
        ("bangumi_cache.json", bgm_votes_map),
        ("anidb_cache.json", adb_votes_map),
        ("filmarks_cache.json", fm_votes_map),
    ):
        fp = os.path.join(base_dir, "data", fn)
        if os.path.exists(fp):
            try:
                for mid_k, row in load_json_fast(fp).items():
                    if isinstance(row, dict) and int(row.get("votes") or 0) > 0:
                        dst[str(mid_k)] = int(row["votes"])
            except Exception:
                pass
    return bgm_votes_map, adb_votes_map, fm_votes_map
