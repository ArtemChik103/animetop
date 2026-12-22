"""
Fast internal link & asset integrity auditor across all built HTML pages in dist/.
Supports both root builds and subpath builds (e.g. ASTRO_BASE=/animetop/).
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

HREF_SRC_RE = re.compile(r'\b(?:href|src)=["\']([^"\']+)["\']', re.I)
SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "#", "//")


def audit_dist(dist_dir: Path, base_prefix: str = "") -> int:
    bp = base_prefix.rstrip("/")
    broken: list[str] = []
    checked = 0
    html_files = sorted(dist_dir.rglob("*.html"))
    for fp in html_files:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        rel_dir = fp.parent
        for raw in HREF_SRC_RE.findall(txt):
            val = raw.strip()
            if not val or val.startswith(SKIP_PREFIXES) or "{" in val:
                continue
            path_part = unquote(urlsplit(val).path)
            if not path_part:
                continue
            if path_part.startswith("/"):
                if bp and path_part.startswith(bp + "/"):
                    target_rel = path_part[len(bp) + 1 :]
                elif bp and path_part == bp:
                    target_rel = ""
                else:
                    target_rel = path_part.lstrip("/")
                cand = dist_dir / target_rel
            else:
                cand = (rel_dir / path_part).resolve()
            checked += 1
            if cand.is_file() or (cand.is_dir() and (cand / "index.html").is_file()):
                continue
            # Also tolerate extensionless directory paths
            if Path(str(cand) + "/index.html").is_file():
                continue
            broken.append(f"{fp.relative_to(dist_dir)} -> {val}")
    print(f"Link audit: scanned {len(html_files)} HTML pages, {checked} internal links, {len(broken)} broken.")
    if broken:
        for b in broken[:25]:
            print("  BROKEN:", b)
        return 1
    return 0


def main() -> None:
    dist_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist")
    base_prefix = os.environ.get("ASTRO_BASE", "")
    if not dist_dir.is_dir():
        print(f"Missing dist dir: {dist_dir}", file=sys.stderr)
        sys.exit(1)
    sys.exit(audit_dist(dist_dir, base_prefix))


if __name__ == "__main__":
    main()
