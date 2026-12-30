"""
CI schema & integrity guard for static JSON endpoints in dist/api/v1/.
Verifies:
1. Every top-level *.json file parses as valid non-empty JSON.
2. Every /api/v1/*.json path declared in index.json exists on disk.
3. Every /api/v1/*.json path declared in openapi.json (non-templated) exists on disk.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent


def _extract_rel_api_path(url_or_path: str) -> str | None:
    p = urlparse(url_or_path).path if "://" in url_or_path else url_or_path
    marker = "/api/v1/"
    if marker not in p:
        return None
    rel = p.split(marker, 1)[1]
    if "{" in rel or not rel.endswith(".json"):
        return None
    return rel


def main() -> None:
    api_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE_DIR / "dist" / "api" / "v1"
    if not api_dir.exists():
        print(f"[FAIL] Missing {api_dir}", file=sys.stderr)
        sys.exit(1)

    json_files = sorted(api_dir.glob("*.json"))
    if len(json_files) < 40:
        print(f"[FAIL] Expected >=40 API v1 JSON files, found {len(json_files)}", file=sys.stderr)
        sys.exit(1)

    for jf in json_files:
        raw = jf.read_text(encoding="utf-8")
        if not raw.strip():
            print(f"[FAIL] Empty JSON: {jf.name}", file=sys.stderr)
            sys.exit(1)
        data = json.loads(raw)
        if data in ({}, [], None):
            print(f"[FAIL] Trivial empty payload: {jf.name}", file=sys.stderr)
            sys.exit(1)

    idx_data = json.loads((api_dir / "index.json").read_text(encoding="utf-8"))
    oa_data = json.loads((api_dir / "openapi.json").read_text(encoding="utf-8"))

    missing: list[str] = []
    for k, url in (idx_data.get("endpoints") or {}).items():
        if not isinstance(url, str):
            continue
        rel = _extract_rel_api_path(url)
        if rel and not (api_dir / rel).exists():
            missing.append(f"index.json[{k}] -> {rel}")

    for pth in (oa_data.get("paths") or {}).keys():
        rel = _extract_rel_api_path(pth)
        if rel and not (api_dir / rel).exists():
            missing.append(f"openapi.json[{pth}] -> {rel}")

    if missing:
        print("[FAIL] Broken API v1 endpoint declarations:", file=sys.stderr)
        for m in missing:
            print(" ", m, file=sys.stderr)
        sys.exit(1)

    print(
        f"[OK] API v1 schema guard passed: {len(json_files)} JSON files, "
        f"{len(idx_data.get('endpoints') or {})} index endpoints, "
        f"{len(oa_data.get('paths') or {})} OpenAPI paths, 0 missing."
    )


if __name__ == "__main__":
    main()
