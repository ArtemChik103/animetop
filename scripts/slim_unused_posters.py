"""
Reports (and optionally archives) unreferenced candidate poster JPGs in public/posters/.
Default mode is --dry-run so nothing is deleted or moved unexpectedly.
Note: tests/test_astro_build.py checks poster count; only run --archive if updating that assertion.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTERS_DIR = os.path.join(BASE_DIR, "public", "posters")
COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
ARCHIVE_DIR = os.path.join(BASE_DIR, "data", "posters_archive")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", action="store_true", help="Move unreferenced JPGs to data/posters_archive/")
    args = parser.parse_args()

    used: set[str] = set()
    for p in glob.glob(os.path.join(COLL_DIR, "*.json")):
        with open(p, encoding="utf-8") as f:
            items = json.load(f)
        for it in items:
            poster = str(it.get("poster") or "")
            if poster.startswith("/posters/"):
                used.add(poster[len("/posters/") :])

    all_files = sorted(f for f in os.listdir(POSTERS_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
    unused = [f for f in all_files if f not in used]
    total_mb = sum(os.path.getsize(os.path.join(POSTERS_DIR, f)) for f in all_files) / (1024 * 1024)
    unused_mb = sum(os.path.getsize(os.path.join(POSTERS_DIR, f)) for f in unused) / (1024 * 1024)

    print(f"Posters audit: total={len(all_files)} ({total_mb:.2f} MB), active={len(used)}, unused={len(unused)} ({unused_mb:.2f} MB)")
    if not args.archive:
        print("Dry-run only. Re-run with --archive to move unused posters to data/posters_archive/.")
        return

    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    for fname in unused:
        shutil.move(os.path.join(POSTERS_DIR, fname), os.path.join(ARCHIVE_DIR, fname))
    print(f"Moved {len(unused)} unused posters ({unused_mb:.2f} MB) -> {ARCHIVE_DIR}")


if __name__ == "__main__":
    main()
