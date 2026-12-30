"""
CI Dist Size & Performance Budget Guard for GitHub Pages (1 GB soft limit).
Checks total dist/ footprint, file count, catalog_lite.json size, single data file caps,
and presence of the shared externalized astro-island runtime.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

MAX_TOTAL_DIST_MB = 720.0
MAX_CATALOG_LITE_MB = 4.0
MAX_SINGLE_DATA_FILE_MB = 5.0
MAX_OG_DIR_MB = 190.0


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not DIST.exists():
        print("[FAIL] dist/ does not exist. Run pnpm run astro:build first.", file=sys.stderr)
        sys.exit(1)

    total_bytes = 0
    file_count = 0
    og_bytes = 0
    for p in DIST.rglob("*"):
        if p.is_file():
            sz = p.stat().st_size
            total_bytes += sz
            file_count += 1
            if "og" in p.relative_to(DIST).parts[:1]:
                og_bytes += sz

    total_mb = total_bytes / (1024 * 1024)
    og_mb = og_bytes / (1024 * 1024)
    errors: list[str] = []

    if total_mb > MAX_TOTAL_DIST_MB:
        errors.append(f"Total dist/ {total_mb:.1f} MB exceeds budget {MAX_TOTAL_DIST_MB:.1f} MB")

    # Note: CI builds with OG_SMOKE=1 so og/ is small; production checks full og/ under MAX_OG_DIR_MB.
    if og_mb > MAX_OG_DIR_MB:
        errors.append(f"dist/og/ {og_mb:.1f} MB exceeds budget {MAX_OG_DIR_MB:.1f} MB")

    data_dir = DIST / "data"
    if data_dir.exists():
        cat_lite = data_dir / "catalog_lite.json"
        if cat_lite.exists():
            lite_mb = cat_lite.stat().st_size / (1024 * 1024)
            if lite_mb > MAX_CATALOG_LITE_MB:
                errors.append(f"catalog_lite.json {lite_mb:.2f} MB exceeds budget {MAX_CATALOG_LITE_MB:.2f} MB")
        for f in sorted(data_dir.iterdir()):
            if f.is_file():
                f_mb = f.stat().st_size / (1024 * 1024)
                if f_mb > MAX_SINGLE_DATA_FILE_MB:
                    errors.append(f"dist/data/{f.name} {f_mb:.2f} MB exceeds cap {MAX_SINGLE_DATA_FILE_MB:.2f} MB")
        if (data_dir / "catalog_index.json").exists():
            errors.append("dist/data/catalog_index.json leaked into deployed dist/ (should be stripped by astro.config.mjs)")

    rt = DIST / "_astro" / "astro-island-rt.js"
    if not rt.exists() or rt.stat().st_size < 1000:
        errors.append("Missing or truncated dist/_astro/astro-island-rt.js")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        sys.exit(1)

    print(
        f"[OK] dist/ budget passed: {total_mb:.1f}/{MAX_TOTAL_DIST_MB:.0f} MB "
        f"({file_count} files), og={og_mb:.1f} MB, astro-island-rt.js={rt.stat().st_size} B"
    )


if __name__ == "__main__":
    main()
