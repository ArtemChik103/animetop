"""Package extension/ into a clean Chrome Web Store / Edge Add-ons ZIP archive."""

from __future__ import annotations

import json
import os
import zipfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_DIR = os.path.join(BASE_DIR, "extension")
EXCLUDE_NAMES = {"CHROMEWEBSTORE.md", "animetop-honest-cqi.user.js", "README.md", ".DS_Store"}


def main() -> None:
    manifest = json.load(open(os.path.join(EXT_DIR, "manifest.json"), encoding="utf-8"))
    ver = manifest.get("version", "1.0.0")
    out_zip = os.path.join(BASE_DIR, f"animetop-extension-v{ver}.zip")
    files_added = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(EXT_DIR):
            for fname in sorted(files):
                if fname in EXCLUDE_NAMES or fname.endswith(".zip"):
                    continue
                abs_p = os.path.join(root, fname)
                rel_p = os.path.relpath(abs_p, EXT_DIR)
                zf.write(abs_p, rel_p)
                files_added += 1
    print(f"Created {out_zip} ({files_added} files, {os.path.getsize(out_zip) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
