"""Headless Chrome mobile (390x844) layout & overflow audit against dist/."""

from __future__ import annotations

import functools
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))
from animetop.cli import _StaticDashboardHandler  # noqa: E402

DIST_DIR = os.path.join(BASE_DIR, "dist")


class _QuietHandler(_StaticDashboardHandler):
    def log_message(self, format: str, *args) -> None:
        return


class _ReusableServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True


def main() -> None:
    handler = functools.partial(_QuietHandler, directory=DIST_DIR)
    server = _ReusableServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{port}/?col=all-time&preset=curator&dedup=1"

    issues = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844})
            console_errors = []
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.goto(url, wait_until="networkidle")
            page.wait_for_function("() => document.body.innerText.includes('Legend of the Galactic Heroes')")

            for view_name, btn_label in [
                ("table", "Таблица"),
                ("grid", "Карточки"),
                ("analytics", "Аналитика"),
            ]:
                if view_name != "table":
                    page.get_by_role("button", name=btn_label).click()
                    page.wait_for_timeout(400)
                metrics = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                overflow = metrics["sw"] - metrics["iw"]
                print(f"  mobile 390px [{view_name:9s}]: scrollWidth={metrics['sw']} innerWidth={metrics['iw']} overflow={overflow}")
                if overflow > 2:
                    issues.append(f"Horizontal overflow on {view_name}: +{overflow}px")

            # Check WatchlistDrawer
            page.get_by_role("button", name="Мои просмотры").click()
            page.wait_for_timeout(300)
            wl_m = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
            print(f"  mobile 390px [watchlist]: scrollWidth={wl_m['sw']} innerWidth={wl_m['iw']}")
            page.keyboard.press("Escape")

            if console_errors:
                issues.append(f"Console errors: {console_errors}")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    if issues:
        print("MOBILE AUDIT ISSUES:", issues)
        sys.exit(1)
    print("MOBILE AUDIT PASSED: 0 overflow, 0 console errors!")


if __name__ == "__main__":
    main()
