"""
Automated WCAG accessibility audit using Playwright + pinned local axe-core.
Audits all primary routes served from dist/ and fails on any critical violations.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List

from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = BASE_DIR / "dist"
AXE_JS = BASE_DIR / "node_modules" / "axe-core" / "axe.min.js"

ROUTES = [
    "/",
    "/ru/",
    "/catalog/",
    "/ru/catalog/",
    "/reading/",
    "/ru/reading/",
    "/reading/31706/",
    "/ru/reading/31706/",
    "/dna/",
    "/ru/dna/",
    "/retro-2026/",
    "/ru/retro-2026/",
    "/winter-2027/",
    "/ru/winter-2027/",
    "/insights/",
    "/ru/insights/",
    "/franchises/",
    "/ru/franchises/",
    "/creators/",
    "/ru/creators/",
    "/lab/",
    "/ru/lab/",
    "/versus/",
    "/ru/versus/",
    "/tierlist/",
    "/ru/tierlist/",
    "/explore/",
    "/ru/explore/",
    "/developers/",
    "/ru/developers/",
    "/story/",
    "/ru/story/",
    "/anime/820/",
    "/ru/anime/820/",
    "/privacy/",
    "/ru/privacy/",
]


def _start_server(root: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    _ = handler
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = int(srv.server_address[1])
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, port


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--fail-on", default="critical", choices=["critical", "serious", "none"])
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    if not DIST_DIR.exists():
        print("dist/ not found — run pnpm run astro:build first.", file=sys.stderr)
        sys.exit(1)
    if not AXE_JS.exists():
        print("node_modules/axe-core/axe.min.js missing — run pnpm install.", file=sys.stderr)
        sys.exit(1)

    axe_source = AXE_JS.read_text(encoding="utf-8")
    srv, port = _start_server(DIST_DIR)
    report: List[Dict[str, Any]] = []
    critical_total = 0
    serious_total = 0

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()
            for route in ROUTES:
                target_file = DIST_DIR / route.strip("/") / "index.html"
                if route == "/":
                    target_file = DIST_DIR / "index.html"
                if not target_file.exists():
                    print(f"  [SKIP] {route} (not built)")
                    continue
                page.goto(f"http://127.0.0.1:{port}{route}", wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(450)
                page.add_script_tag(content=axe_source)
                res = page.evaluate(
                    """async () => {
                        const r = await window.axe.run(document, {
                            runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }
                        });
                        return r.violations.map(v => ({
                            id: v.id,
                            impact: v.impact,
                            help: v.help,
                            nodes: v.nodes.length,
                            sample: (v.nodes[0]?.html || '').slice(0, 120)
                        }));
                    }"""
                )
                crit = [v for v in res if v["impact"] == "critical"]
                ser = [v for v in res if v["impact"] == "serious"]
                critical_total += sum(v["nodes"] for v in crit)
                serious_total += sum(v["nodes"] for v in ser)
                report.append({"route": route, "violations": res})
                tag = "OK" if not crit and not ser else f"CRIT={len(crit)} SER={len(ser)}"
                print(f"  [{tag:14s}] {route:15s} (rules={len(res)})")
                for v in crit + ser:
                    print(f"      - {v['impact'].upper()} {v['id']} ({v['nodes']}): {v['help']} | {v['sample']}")
            browser.close()
    finally:
        srv.shutdown()

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        Path(args.out).write_text(
            json.dumps({"critical_nodes": critical_total, "serious_nodes": serious_total, "routes": report}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    print(f"\nA11y summary: critical_nodes={critical_total}, serious_nodes={serious_total}")
    if args.fail_on == "critical" and critical_total > 0:
        sys.exit(1)
    if args.fail_on == "serious" and (critical_total > 0 or serious_total > 0):
        sys.exit(1)


if __name__ == "__main__":
    main()
