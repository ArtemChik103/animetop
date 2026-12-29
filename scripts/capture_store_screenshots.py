"""
Capture 1280x800 promo screenshots into docs/store/ for Chrome Web Store & Firefox AMO.
Serves the built dist/ folder locally and injects the real extension/content.js onto a
styled MyAnimeList mock page backed by real dist/api/v1/ JSON payloads.
"""

from __future__ import annotations

import base64
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = BASE_DIR / "dist"
OUT_DIR = BASE_DIR / "docs" / "store"
EXT_SCRIPT = BASE_DIR / "extension" / "content.js"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def _start_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def _build_mal_mock_html() -> str:
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Ginga Eiyuu Densetsu — MyAnimeList.net</title>
<style>
  body { margin: 0; font-family: Verdana, Arial, sans-serif; background: #121212; color: #e0e0e0; }
  .top { background: #2e51a2; color: #fff; padding: 14px 36px; font-weight: bold; font-size: 18px; display:flex; justify-content:space-between; }
  .wrap { max-width: 1120px; margin: 22px auto; background: #181818; border: 1px solid #333; padding: 24px 28px; display:flex; gap: 28px; }
  .side { width: 225px; flex-shrink:0; }
  .poster { width: 225px; height: 320px; object-fit: cover; border-radius: 6px; border: 1px solid #444; background: #222; }
  .main { flex: 1; min-width: 0; }
  h1.title-name { margin: 0 0 6px; font-size: 24px; color: #fff; }
  .sub { color: #aaa; font-size: 13px; margin-bottom: 18px; }
  .score-panel { display:flex; align-items:center; gap: 20px; background: #222; border: 1px solid #383838; padding: 14px 18px; border-radius: 6px; }
  .score-box { background: #2e51a2; color:#fff; padding: 8px 18px; border-radius: 4px; text-align:center; }
  .score-box .lbl { font-size: 10px; letter-spacing: 1px; opacity: .9; }
  .score-box .val { font-size: 28px; font-weight: 800; }
  .meta { font-size: 12px; color: #ccc; line-height: 1.7; }
  .synopsis { margin-top: 20px; font-size: 13px; line-height: 1.65; color: #cfcfcf; }
  .links { margin-top: 18px; display:flex; gap: 14px; font-size: 12px; }
  .links a { color: #7aa2ff; text-decoration: none; }
</style>
</head>
<body>
  <div class="top"><span>MyAnimeList</span><span style="font-size:12px;font-weight:400;opacity:.85">Honest CQI Extension Preview</span></div>
  <div class="wrap">
    <div class="side">
      <img class="poster" src="__POSTER_URL__" alt="Legend of the Galactic Heroes" />
      <div class="meta" style="margin-top:12px">
        <div><strong>Type:</strong> OVA</div>
        <div><strong>Episodes:</strong> 110</div>
        <div><strong>Aired:</strong> Jan 8, 1988 to Mar 17, 1997</div>
        <div><strong>Studios:</strong> K-Factory, Kitty Film</div>
      </div>
    </div>
    <div class="main">
      <h1 class="title-name">Ginga Eiyuu Densetsu</h1>
      <div class="sub">Legend of the Galactic Heroes • 銀河英雄伝説</div>
      <div class="score-panel">
        <div class="score-box"><div class="lbl">SCORE</div><div class="val">9.02</div></div>
        <div class="meta">
          <div>Ranked <strong>#11</strong> • Popularity <strong>#745</strong> • Members <strong>342,000</strong></div>
          <div>Drama • Military • Sci-Fi • Space</div>
        </div>
      </div>
      <p class="synopsis">
        The 150-year-long stalemate between the two interstellar superpowers, the Galactic Empire and the Free Planets Alliance,
        comes to an end when a new generation of leaders arises: the idealistic military genius Reinhard von Lohengramm
        and the FPA's reluctant tactician Yang Wen-li.
      </p>
      <div class="links">
        <a href="https://myanimelist.net/anime/5114/Fullmetal_Alchemist__Brotherhood">Fullmetal Alchemist: Brotherhood</a>
        <a href="https://myanimelist.net/anime/9253/Steins_Gate">Steins;Gate</a>
        <a href="https://myanimelist.net/anime/19/Monster">Monster</a>
      </div>
    </div>
  </div>
</body>
</html>"""


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not DIST_DIR.is_dir():
        print("dist/ missing — run pnpm run astro:build first.", file=sys.stderr)
        sys.exit(1)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    httpd, port = _start_server(DIST_DIR)
    base_url = f"http://127.0.0.1:{port}"
    api_dir = DIST_DIR / "api" / "v1"
    lookup_obj = json.loads((api_dir / "lookup.json").read_text(encoding="utf-8"))
    al_obj = json.loads((api_dir / "anilist-lookup.json").read_text(encoding="utf-8"))
    east_obj = json.loads((api_dir / "east-lookup.json").read_text(encoding="utf-8"))
    d820_obj = json.loads((api_dir / "anime" / "820.json").read_text(encoding="utf-8"))
    d9253_obj = json.loads((api_dir / "anime" / "9253.json").read_text(encoding="utf-8"))
    arb_obj = json.loads((api_dir / "absa-arbitration-lookup.json").read_text(encoding="utf-8")) if (api_dir / "absa-arbitration-lookup.json").exists() else {}
    decay_obj = (json.loads((api_dir / "rating-decay-report.json").read_text(encoding="utf-8")).get("by_mal_id") or {}) if (api_dir / "rating-decay-report.json").exists() else {}
    read_obj = json.loads((DIST_DIR / "data" / "reading_lookup.json").read_text(encoding="utf-8")) if (DIST_DIR / "data" / "reading_lookup.json").exists() else {"mal": {}, "anilist": {}, "mangadex": {}}
    poster_b64 = base64.b64encode((DIST_DIR / "posters" / "820.webp").read_bytes()).decode("ascii")
    ext_js = EXT_SCRIPT.read_text(encoding="utf-8")
    mal_html = _build_mal_mock_html().replace("__POSTER_URL__", f"data:image/webp;base64,{poster_b64}")
    chrome_stub = f"""
    const _details = {{"820": {json.dumps(d820_obj)}, "9253": {json.dumps(d9253_obj)}}};
    window.chrome = {{
      runtime: {{
        sendMessage: async (msg) => {{
          if (msg.type === 'GET_CQI_DATA') {{
            return {{ ok: true, enabled: true, preset: 'c', lang: 'en', lookup: {json.dumps(lookup_obj)}, alLookup: {json.dumps(al_obj)}, eastLookup: {json.dumps(east_obj)}, readingLookup: {json.dumps(read_obj)}, arbLookup: {json.dumps(arb_obj)}, decayLookup: {json.dumps(decay_obj)} }};
          }}
          if (msg.type === 'GET_DETAIL') {{
            const det = _details[String(msg.malId)] || _details["820"];
            return {{ ok: true, detail: det }};
          }}
          return {{ ok: false }};
        }}
      }},
      storage: {{
        onChanged: {{ addListener: () => {{}} }}
      }}
    }};
    """

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
            page = ctx.new_page()

            # 1) Dashboard All-Time Top-250
            page.goto(f"{base_url}/?col=all-time&lang=en", wait_until="networkidle")
            page.wait_for_timeout(1000)
            p1 = OUT_DIR / "01_dashboard_all_time.png"
            page.screenshot(path=str(p1), full_page=False)
            print(f"Saved {p1.name} ({p1.stat().st_size // 1024} KB)")

            # 2) 1v1 Versus Arena
            page.goto(f"{base_url}/versus/?a=820&b=5114&lang=en", wait_until="networkidle")
            page.wait_for_timeout(800)
            p2 = OUT_DIR / "02_versus_arena.png"
            page.screenshot(path=str(p2), full_page=False)
            print(f"Saved {p2.name} ({p2.stat().st_size // 1024} KB)")

            # 3) Developers API v1 & Embed/Badge Builder
            page.goto(f"{base_url}/developers/?lang=en", wait_until="networkidle")
            page.wait_for_timeout(900)
            p3 = OUT_DIR / "03_developers_api_embeds.png"
            page.screenshot(path=str(p3), full_page=False)
            print(f"Saved {p3.name} ({p3.stat().st_size // 1024} KB)")

            # 4) Extension overlay on MAL anime page (real content.js + real API v1 data via chrome.runtime stub)
            def _route_handler(route):
                url = route.request.url
                if url == "https://myanimelist.net/anime/820/Ginga_Eiyuu_Densetsu":
                    route.fulfill(status=200, content_type="text/html; charset=utf-8", body=mal_html)
                elif url.startswith(base_url) or url.startswith("data:"):
                    route.continue_()
                else:
                    route.abort()

            page.route("**/*", _route_handler)
            page.goto("https://myanimelist.net/anime/820/Ginga_Eiyuu_Densetsu", wait_until="domcontentloaded")
            page.add_script_tag(content=chrome_stub)
            page.add_script_tag(content=ext_js)
            page.wait_for_timeout(900)
            # Hover the Steins;Gate link (positioned left of bottom-right overlay card, zero overlap)
            page.locator("a[href*='/anime/9253/']").hover()
            page.wait_for_timeout(450)
            page.evaluate(
                """() => {
                    const th = document.getElementById('animetop-honest-cqi-tooltip-host');
                    if (th) { th.style.left = '420px'; th.style.top = '415px'; }
                }"""
            )
            page.wait_for_timeout(150)
            p4 = OUT_DIR / "04_extension_mal_overlay.png"
            page.screenshot(path=str(p4), full_page=False)
            print(f"Saved {p4.name} ({p4.stat().st_size // 1024} KB)")

            # 5) Tier List Maker (refreshed post-v1.44 UI overhaul, auto-filled for store preview)
            page.goto(f"{base_url}/en/tierlist/", wait_until="networkidle")
            page.wait_for_timeout(600)
            fill_btn = page.get_by_role("button", name="Auto-fill (Watchlist / Top-16)")
            if fill_btn.count() > 0:
                fill_btn.first.click()
                page.wait_for_timeout(500)
            p5t = OUT_DIR / "05_tierlist_maker.png"
            page.screenshot(path=str(p5t), full_page=False)
            print(f"Saved {p5t.name} ({p5t.stat().st_size // 1024} KB)")

            # 6) 5D Similarity Graph (refreshed post-v1.44 UI overhaul)
            page.goto(f"{base_url}/en/explore/", wait_until="networkidle")
            page.wait_for_timeout(900)
            p6g = OUT_DIR / "06_5d_similarity_graph.png"
            page.screenshot(path=str(p6g), full_page=False)
            print(f"Saved {p6g.name} ({p6g.stat().st_size // 1024} KB)")

            # 7) Extension v2.16 Sort Bias warning pill on MAL /reviews page
            reviews_url = "https://myanimelist.net/anime/820/Ginga_Eiyuu_Densetsu/reviews"
            page.unroute("**/*")
            def _rev_route(route):
                if route.request.url == reviews_url:
                    route.fulfill(status=200, content_type="text/html; charset=utf-8", body=mal_html)
                elif route.request.url.startswith(base_url) or route.request.url.startswith("data:"):
                    route.continue_()
                else:
                    route.abort()
            page.route("**/*", _rev_route)
            page.goto(reviews_url, wait_until="domcontentloaded")
            page.add_script_tag(content=chrome_stub)
            page.add_script_tag(content=ext_js)
            page.wait_for_timeout(600)
            p5 = OUT_DIR / "07_mal_reviews_sort_bias.png"
            page.screenshot(path=str(p5), full_page=False)
            print(f"Saved {p5.name} ({p5.stat().st_size // 1024} KB)")

            # Also verify no accidental empty output
            meta = {"screenshots": [p1.name, p2.name, p3.name, p4.name, p5t.name, p6g.name, p5.name], "size": [1280, 800]}
            (OUT_DIR / "manifest.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
