"""Performance & asset-weight audit against built Astro dist/ using headless Chrome."""

from __future__ import annotations

import functools
import glob
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(BASE_DIR, "dist")
sys.path.insert(0, os.path.join(BASE_DIR, "src"))
from animetop.cli import _StaticDashboardHandler  # noqa: E402


class _Quiet(_StaticDashboardHandler):
    def log_message(self, format: str, *args) -> None:
        return


class _Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = True


def main() -> None:
    html_sz = os.path.getsize(os.path.join(DIST_DIR, "index.html"))
    webps = glob.glob(os.path.join(DIST_DIR, "posters", "*.webp"))
    webp_total = sum(os.path.getsize(p) for p in webps)
    js_total = sum(os.path.getsize(p) for p in glob.glob(os.path.join(DIST_DIR, "_astro", "*.js")))
    css_total = sum(os.path.getsize(p) for p in glob.glob(os.path.join(DIST_DIR, "_astro", "*.css")))
    cat_sz = os.path.getsize(os.path.join(DIST_DIR, "data", "catalog_index.json")) if os.path.exists(os.path.join(DIST_DIR, "data", "catalog_index.json")) else 0

    print(f"Bundle sizes: index.html={html_sz/1024:.1f} KB | JS={js_total/1024:.1f} KB | CSS={css_total/1024:.1f} KB | catalog_index={cat_sz/1024:.1f} KB")
    print(f"Posters: {len(webps)} .webp files, total={webp_total/1024/1024:.2f} MB (avg={webp_total/max(1, len(webps))/1024:.1f} KB)")

    server = _Server(("127.0.0.1", 0), functools.partial(_Quiet, directory=DIST_DIR))
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True, args=["--headless=new", "--window-size=1440,900"])
            page = b.new_page(viewport={"width": 1440, "height": 900})
            measure_js = """async () => {
                await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                let fcpEntry = performance.getEntriesByName('first-contentful-paint')[0];
                if (!fcpEntry && typeof PerformanceObserver !== 'undefined') {
                    fcpEntry = await new Promise((resolve) => {
                        const timer = setTimeout(() => resolve(null), 600);
                        try {
                            const obs = new PerformanceObserver((list) => {
                                const hit = list.getEntriesByName('first-contentful-paint')[0];
                                if (hit) {
                                    clearTimeout(timer);
                                    obs.disconnect();
                                    resolve(hit);
                                }
                            });
                            obs.observe({ type: 'paint', buffered: true });
                        } catch {
                            clearTimeout(timer);
                            resolve(null);
                        }
                    });
                }
                const nav = performance.getEntriesByType('navigation')[0];
                const res = performance.getEntriesByType('resource');
                const imgBytes = res.filter(r => r.initiatorType === 'img').reduce((a, r) => a + (r.transferSize || 0), 0);
                return {
                    domReady: Math.round(nav ? nav.domContentLoadedEventEnd : 0),
                    loadMs: Math.round(nav ? nav.loadEventEnd : 0),
                    fcpMs: fcpEntry ? Math.round(fcpEntry.startTime) : null,
                    resources: res.length,
                    imgKB: Math.round(imgBytes / 1024),
                };
            }"""
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            cold = page.evaluate(measure_js)
            cold_fcp = f"{cold['fcpMs']}ms" if cold["fcpMs"] is not None else "N/A"
            print(f"Desktop cold (includes Chromium compositor init): FCP={cold_fcp} | DOMContentLoaded={cold['domReady']}ms | Load={cold['loadMs']}ms | resources={cold['resources']} | initialImages={cold['imgKB']} KB")
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            warm = page.evaluate(measure_js)
            warm_fcp = f"{warm['fcpMs']}ms" if warm["fcpMs"] is not None else "N/A"
            print(f"Desktop warm (compositor ready): FCP={warm_fcp} | DOMContentLoaded={warm['domReady']}ms | Load={warm['loadMs']}ms")
            b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
