"""Package extension/ into Chrome/Edge/Brave AND Firefox MV3 ZIP archives."""

from __future__ import annotations

import json
import os
import zipfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_DIR = os.path.join(BASE_DIR, "extension")
EXCLUDE_NAMES = {"CHROMEWEBSTORE.md", "animetop-honest-cqi.user.js", "README.md", ".DS_Store"}


def _build_zip(out_zip: str, firefox: bool = False) -> tuple[int, float]:
    files_added = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(EXT_DIR):
            for fname in sorted(files):
                if fname in EXCLUDE_NAMES or fname.endswith(".zip"):
                    continue
                abs_p = os.path.join(root, fname)
                rel_p = os.path.relpath(abs_p, EXT_DIR)
                if firefox and rel_p == "manifest.json":
                    m = json.load(open(abs_p, encoding="utf-8"))
                    # Firefox MV3 accepts background.scripts alongside service_worker fallback cleanly
                    m["background"] = {"scripts": ["service-worker.js"]}
                    zf.writestr(rel_p, json.dumps(m, indent=2, ensure_ascii=False))
                else:
                    zf.write(abs_p, rel_p)
                files_added += 1
    return files_added, os.path.getsize(out_zip) / 1024.0


def main() -> None:
    import build_userscript

    build_userscript.main()
    manifest = json.load(open(os.path.join(EXT_DIR, "manifest.json"), encoding="utf-8"))
    ver = manifest.get("version", "1.0.0")
    # Remove stale versioned extension ZIPs so repo root always contains exactly the current pair.
    for fn in os.listdir(BASE_DIR):
        if fn.startswith("animetop-extension") and fn.endswith(".zip") and f"v{ver}.zip" not in fn:
            os.remove(os.path.join(BASE_DIR, fn))
    cr_zip = os.path.join(BASE_DIR, f"animetop-extension-v{ver}.zip")
    ff_zip = os.path.join(BASE_DIR, f"animetop-extension-firefox-v{ver}.zip")
    n1, kb1 = _build_zip(cr_zip, firefox=False)
    n2, kb2 = _build_zip(ff_zip, firefox=True)
    print(f"Created {cr_zip} ({n1} files, {kb1:.1f} KB)")
    print(f"Created {ff_zip} ({n2} files, {kb2:.1f} KB)")


if __name__ == "__main__":
    main()
