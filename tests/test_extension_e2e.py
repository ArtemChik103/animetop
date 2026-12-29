"""Playwright E2E test verifying extension/content.js injects badges and hover tooltips on mock MAL/Shikimori/AniList DOM."""

from __future__ import annotations

import json
import os

import pytest
from playwright.sync_api import sync_playwright

pytestmark = pytest.mark.e2e

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT_JS_PATH = os.path.join(BASE_DIR, "extension", "content.js")


def test_extension_content_script_badges_and_tooltip_on_mock_mal():
    src = open(CONTENT_JS_PATH, encoding="utf-8").read()
    mock_lookup = {
        "820": {"cqi": 9.31, "r": 1, "m": 9.02, "d": 0.29, "b": [], "en": "Legend of the Galactic Heroes", "ps": {"c": 9.31, "hf": 9.25}},
        "52991": {"cqi": 8.95, "r": 18, "m": 9.30, "d": -0.35, "b": [], "en": "Frieren", "ps": {"c": 8.95, "hf": 8.88}},
    }
    mock_al = {"820": "820", "154587": "52991"}
    mock_east = {"bangumi": {"400602": "52991"}, "anidb": {"584": "820"}, "filmarks": {"animes/2848/3595": "820"}}
    stub = f"""
    window.chrome = {{
      runtime: {{
        sendMessage: async (msg) => {{
          if (msg.type === 'GET_CQI_DATA') {{
            return {{ ok: true, enabled: true, preset: 'c', lookup: {json.dumps(mock_lookup)}, alLookup: {json.dumps(mock_al)}, eastLookup: {json.dumps(mock_east)} }};
          }}
          if (msg.type === 'GET_DETAIL') {{
            return {{ ok: true, detail: {{ cultural: {{ bangumi: 9.2, anidb: 9.4, filmarks: 4.5 }}, aspects: {{ plot: 9.5, animation: 7.0 }}, why_loved: 'Epic space opera.' }} }};
          }}
          return {{ ok: false }};
        }}
      }}
    }};
    """
    html = """
    <!doctype html><html><body>
      <table class="top-ranking-table"><tbody>
        <tr class="ranking-list"><td><a href="https://myanimelist.net/anime/52991/Frieren">Frieren</a></td></tr>
        <tr class="ranking-list"><td><a href="https://myanimelist.net/anime/820/Ginga_Eiyuu_Densetsu">Legend of the Galactic Heroes</a></td></tr>
      </tbody></table>
    </body></html>
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.route("https://myanimelist.net/topanime.php", lambda r: r.fulfill(status=200, content_type="text/html", body=html))
        page.goto("https://myanimelist.net/topanime.php")
        page.add_script_tag(content=stub)
        page.add_script_tag(content=src)
        page.get_by_text("CQI 9.31").wait_for(state="visible", timeout=5000)

        body_txt = page.locator("body").inner_text()
        assert "CQI 9.31" in body_txt
        assert "CQI 8.95" in body_txt
        # Verify sort button toggles sort AND restores original order
        sort_btn = page.locator("#animetop-cqi-sort-top-btn")
        assert sort_btn.is_visible()
        sort_btn.click()
        first_row = page.locator("tr.ranking-list").first.inner_text()
        assert "Legend of the Galactic Heroes" in first_row
        sort_btn.click()
        restored_row = page.locator("tr.ranking-list").first.inner_text()
        assert "Frieren" in restored_row
        # Verify hover tooltip renders
        page.locator("tr.ranking-list a").first.hover()
        page.wait_for_timeout(250)
        assert page.locator("#animetop-honest-cqi-tooltip-host").is_visible()
        browser.close()


def test_extension_bangumi_overlay():
    src = open(CONTENT_JS_PATH, encoding="utf-8").read()
    mock_lookup = {"52991": {"cqi": 8.95, "r": 18, "m": 9.30, "d": -0.35, "b": [], "en": "Frieren", "ps": {"c": 8.95}}}
    mock_east = {"bangumi": {"400602": "52991"}, "anidb": {}, "filmarks": {}}
    stub = f"""
    window.chrome = {{
      runtime: {{
        sendMessage: async (msg) => {{
          if (msg.type === 'GET_CQI_DATA') return {{ ok: true, enabled: true, preset: 'c', lookup: {json.dumps(mock_lookup)}, alLookup: {{}}, eastLookup: {json.dumps(mock_east)} }};
          return {{ ok: false }};
        }}
      }}
    }};
    """
    html = '<!doctype html><html><head><meta charset="utf-8"></head><body><a href="https://bgm.tv/subject/400602">葬送のフリーレン</a></body></html>'
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.route("https://bgm.tv/subject/400602", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html))
        page.goto("https://bgm.tv/subject/400602")
        page.add_script_tag(content=stub)
        page.add_script_tag(content=src)
        page.get_by_text("CQI 8.95").wait_for(state="visible", timeout=5000)
        assert page.locator("#animetop-honest-cqi-overlay-host").is_visible()
        assert "CQI 8.95" in page.locator("body").inner_text()
        browser.close()


def test_extension_card_grid_badges_compare_link_and_disagreement_pill():
    src = open(CONTENT_JS_PATH, encoding="utf-8").read()
    mock_lookup = {
        "52991": {"cqi": 8.95, "r": 18, "m": 9.30, "d": -0.35, "b": [], "en": "Frieren", "ct": "high", "mv": 0, "ps": {"c": 8.95}},
        "820": {"cqi": 9.31, "r": 1, "m": 9.02, "d": 0.29, "b": [], "en": "LoGH", "ct": "high", "mv": 0, "ps": {"c": 9.31}},
        "99999": {"cqi": 7.10, "r": 999, "m": 7.00, "d": 0.10, "b": [], "en": "LowConfDemo", "ct": "low", "mv": 0, "ps": {"c": 7.10}},
    }
    mock_al = {"154587": "52991"}
    stub = f"""
    window.chrome = {{
      runtime: {{
        sendMessage: async (msg) => {{
          if (msg.type === 'GET_CQI_DATA') {{
            return {{ ok: true, enabled: true, preset: 'c', lookup: {json.dumps(mock_lookup)}, alLookup: {json.dumps(mock_al)}, eastLookup: {{ bangumi: {{}}, anidb: {{}}, filmarks: {{}} }}, arbLookup: {{ "820": {{ q: 6.2, g: 8.1, a: 7.9, m: "gpt-oss-120b", v: "gemini" }} }} }};
          }}
          if (msg.type === 'GET_DETAIL') {{
            return {{ ok: true, detail: {{ mal_id: String(msg.malId || '820'), absa_disagreement: 0.42, absa_models: ['qwen', 'gemini'], genre_z: 1.5, why_loved_en: 'Quiet masterpiece.' }} }};
          }}
          return {{ ok: false }};
        }}
      }}
    }};
    """
    al_html = """
    <!doctype html><html><body>
      <div class="media-card">
        <a class="cover" href="https://anilist.co/anime/154587/Sousou-no-Frieren/"><img src="about:blank" alt="Frieren" width="120" height="170" /></a>
        <a class="title" href="https://anilist.co/anime/154587/Sousou-no-Frieren/">Frieren</a>
      </div>
    </body></html>
    """
    shiki_html = """
    <!doctype html><html><body>
      <article class="c-anime">
        <a class="cover" href="https://shikimori.one/animes/z820-ginga-eiyuu-densetsu"><img src="about:blank" alt="LoGH" width="120" height="170" /></a>
        <a class="name-en" href="https://shikimori.one/animes/z820-ginga-eiyuu-densetsu">Legend of the Galactic Heroes</a>
      </article>
    </body></html>
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        # AniList card grid overlay badge (no duplicate text-link chip inside the same card)
        page = browser.new_page()
        page.route("https://anilist.co/search/anime", lambda r: r.fulfill(status=200, content_type="text/html", body=al_html))
        page.goto("https://anilist.co/search/anime")
        page.add_script_tag(content=stub)
        page.add_script_tag(content=src)
        page.locator(".animetop-cqi-cover-chip").wait_for(state="visible", timeout=5000)
        assert page.locator(".animetop-cqi-inline-chip").count() == 1
        assert "CQI 8.95" in page.locator(".animetop-cqi-cover-chip").inner_text()
        page.close()

        # Shikimori anime page: card overlay + Compare 1v1 + 2-model disagreement pill in shadow DOM
        page2 = browser.new_page()
        page2.route("https://shikimori.one/animes/z820-ginga-eiyuu-densetsu", lambda r: r.fulfill(status=200, content_type="text/html", body=shiki_html))
        page2.goto("https://shikimori.one/animes/z820-ginga-eiyuu-densetsu")
        page2.add_script_tag(content=stub)
        page2.add_script_tag(content=src)
        page2.locator(".animetop-cqi-cover-chip").wait_for(state="visible", timeout=5000)
        assert "CQI 9.31" in page2.locator(".animetop-cqi-cover-chip").inner_text()
        page2.wait_for_function(
            """() => {
                const h = document.getElementById('animetop-honest-cqi-overlay-host');
                return h && h.shadowRoot && h.shadowRoot.innerHTML.includes('±0.42') && h.shadowRoot.innerHTML.includes('/versus/?a=820') && h.shadowRoot.innerHTML.includes('HIGH CONF') && h.shadowRoot.innerHTML.includes('/catalog/?backlog=820') && h.shadowRoot.innerHTML.includes('/franchises/') && h.shadowRoot.innerHTML.includes('3M Arb → Gemini') && h.shadowRoot.innerHTML.includes('#guess-who-agreed');
            }""",
            timeout=5000,
        )
        # Verify v1.6 hideLowConf filters out low-confidence inline chips while keeping high-confidence chips
        page3 = browser.new_page()
        filtered_stub = stub.replace(
            "enabled: true, preset: 'c',",
            "enabled: true, preset: 'c', hideLowConf: true, hideMv: false, minDelta: 0,",
        )
        mix_html = """
        <!doctype html><html><body>
          <a href="https://myanimelist.net/anime/820/Ginga">LoGH</a>
          <a href="https://myanimelist.net/anime/99999/LowConf">LowConfDemo</a>
        </body></html>
        """
        page3.route("https://myanimelist.net/topanime.php", lambda r: r.fulfill(status=200, content_type="text/html", body=mix_html))
        page3.goto("https://myanimelist.net/topanime.php")
        page3.add_script_tag(content=filtered_stub)
        page3.add_script_tag(content=src)
        page3.get_by_text("CQI 9.31").wait_for(state="visible", timeout=5000)
        assert page3.locator(".animetop-cqi-inline-chip").count() == 1
        assert "CQI 7.10" not in page3.locator("body").inner_text()
        page3.close()
        browser.close()


def test_extension_list_page_bulk_overlay_gems_low_and_1v1():
    src = open(CONTENT_JS_PATH, encoding="utf-8").read()
    mock_lookup = {
        "820": {"cqi": 9.31, "r": 1, "m": 9.02, "d": 0.29, "b": ["GEM"], "en": "LoGH", "ct": "high", "mv": 0, "ps": {"c": 9.31}},
        "99999": {"cqi": 7.10, "r": 999, "m": 7.00, "d": 0.10, "b": [], "en": "LowConfDemo", "ct": "low", "mv": 0, "ps": {"c": 7.10}},
    }
    stub = f"""
    window.chrome = {{
      runtime: {{
        sendMessage: async (msg) => {{
          if (msg.type === 'GET_CQI_DATA') {{
            return {{ ok: true, enabled: true, preset: 'c', lookup: {json.dumps(mock_lookup)}, alLookup: {{}}, eastLookup: {{ bangumi: {{}}, anidb: {{}}, filmarks: {{}} }} }};
          }}
          return {{ ok: false }};
        }}
      }}
    }};
    """
    html = """
    <!doctype html><html><body>
      <table><tbody>
        <tr class="list-table-data"><td><a href="https://myanimelist.net/anime/820/Ginga">LoGH</a></td></tr>
        <tr class="list-table-data"><td><a href="https://myanimelist.net/anime/99999/LowConf">LowConfDemo</a></td></tr>
      </tbody></table>
    </body></html>
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.route("https://myanimelist.net/animelist/testuser", lambda r: r.fulfill(status=200, content_type="text/html", body=html))
        page.goto("https://myanimelist.net/animelist/testuser")
        page.add_script_tag(content=stub)
        page.add_script_tag(content=src)
        page.locator("#animetop-cqi-list-bar").wait_for(state="visible", timeout=5000)
        body = page.locator("body").inner_text()
        assert "GEM" in body and "LOW" in body and "1v1" in body and "+BL" in body
        page.get_by_role("button", name="Highlight GEMs").click()
        assert page.locator('tr[data-cqi-list-row="norm"]').evaluate("el => el.style.opacity") == "0.42"
        browser.close()


def test_extension_mangadex_reading_overlay():
    src = open(CONTENT_JS_PATH, encoding="utf-8").read()
    mock_reading = {
        "mal": {},
        "anilist": {},
        "mangadex": {
            "801513ba-a712-498c-8f57-cae55b38cc92": {
                "id": 30002,
                "cqi": 9.35,
                "cat": "manga",
                "conf": "high",
                "ref": 9.40,
                "drop": 0.02,
                "anime": 8.85,
            }
        },
    }
    stub = f"""
    window.chrome = {{
      runtime: {{
        sendMessage: async (msg) => {{
          if (msg.type === 'GET_CQI_DATA') {{
            return {{ ok: true, enabled: true, preset: 'c', lookup: {{}}, alLookup: {{}}, eastLookup: {{ bangumi: {{}}, anidb: {{}}, filmarks: {{}} }}, readingLookup: {json.dumps(mock_reading)} }};
          }}
          return {{ ok: false }};
        }}
      }}
    }};
    """
    html = '<!doctype html><html><body><h1>Berserk</h1></body></html>'
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.route("https://mangadex.org/title/801513ba-a712-498c-8f57-cae55b38cc92/berserk", lambda r: r.fulfill(status=200, content_type="text/html", body=html))
        page.goto("https://mangadex.org/title/801513ba-a712-498c-8f57-cae55b38cc92/berserk")
        page.add_script_tag(content=stub)
        page.add_script_tag(content=src)
        page.get_by_text("9.35").wait_for(state="visible", timeout=5000)
        assert page.get_by_text("Reading CQI", exact=False).is_visible()
        assert page.get_by_text("+ Reading List", exact=True).is_visible()
        browser.close()
