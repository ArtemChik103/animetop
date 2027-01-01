"""
Synchronize offline lookup tables (DEC_MEANS & REMAKE_INDEX) inside extension/content.js
directly from public/data/decade_inflation_report.json and public/data/remake_comparison_audit.json.

Use --check in CI/tests to guarantee zero drift between JSON audits and the MV3 extension/userscript.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_JS = ROOT / "extension" / "content.js"
DECADE_JSON = ROOT / "public" / "data" / "decade_inflation_report.json"
REMAKE_JSON = ROOT / "public" / "data" / "remake_comparison_audit.json"

DEC_START = "      // BEGIN_SYNCED_DEC_MEANS"
DEC_END = "      // END_SYNCED_DEC_MEANS"
RM_START = "    // BEGIN_SYNCED_REMAKE_INDEX"
RM_END = "    // END_SYNCED_REMAKE_INDEX"


def _render_dec_block() -> str:
    di = json.loads(DECADE_JSON.read_text(encoding="utf-8"))
    parts = []
    for r in di["rows"]:
        yr = int(str(r["decade"]).rstrip("s"))
        parts.append(f"{yr}: {float(r['mal_mean']):.3f}")
    return f"{DEC_START}\n      const DEC_MEANS = {{ {', '.join(parts)} }};\n{DEC_END}"


def _render_remake_block() -> str:
    rm = json.loads(REMAKE_JSON.read_text(encoding="utf-8"))
    lines = [RM_START, "    const REMAKE_INDEX = {"]
    for p in rm["pairs"]:
        oid = str(p["orig_id"])
        rid = str(p["remake_id"])
        dc = float(p["d_cqi"])
        dm = float(p["d_mal"])
        lines.append(
            f"      '{oid}': ['{rid}', 'remake', {dc:+.2f}, {dm:+.2f}], "
            f"'{rid}': ['{oid}', 'orig', {-dc:+.2f}, {-dm:+.2f}],"
        )
    lines.append("    };")
    lines.append(RM_END)
    return "\n".join(lines)


def _replace_between(text: str, start_marker: str, end_marker: str, replacement: str) -> str:
    pat = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), re.S)
    if not pat.search(text):
        raise RuntimeError(f"Markers not found in {CONTENT_JS}: {start_marker} .. {end_marker}")
    return pat.sub(replacement, text, count=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Exit 1 if extension/content.js is out of sync")
    args = ap.parse_args()

    src = CONTENT_JS.read_text(encoding="utf-8")
    updated = _replace_between(src, DEC_START, DEC_END, _render_dec_block())
    updated = _replace_between(updated, RM_START, RM_END, _render_remake_block())

    if args.check:
        if updated != src:
            print("[FAIL] extension/content.js synced tables are out of date. Run scripts/sync_ext_offline_tables.py.", file=sys.stderr)
            sys.exit(1)
        print("[OK] extension/content.js DEC_MEANS and REMAKE_INDEX match live JSON audits.")
        return

    if updated != src:
        CONTENT_JS.write_text(updated, encoding="utf-8")
        print("[OK] Synced DEC_MEANS and REMAKE_INDEX in extension/content.js.")
    else:
        print("[OK] Already in sync.")


if __name__ == "__main__":
    main()
