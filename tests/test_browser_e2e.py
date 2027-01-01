"""End-to-end headless Chrome browser verification against the built Astro dist/ bundle."""

import functools
import http.server
import os
import re
import threading

import pytest
from playwright.sync_api import sync_playwright

from animetop.cli import _StaticDashboardHandler

pytestmark = pytest.mark.e2e

DIST_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "dist"))


class _QuietStaticHandler(_StaticDashboardHandler):
    def log_message(self, format: str, *args) -> None:
        return


class _ReusableServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64


@pytest.fixture(scope="module")
def static_site_url():
    assert os.path.exists(os.path.join(DIST_DIR, "index.html")), "dist/index.html must exist before running browser E2E"
    handler = functools.partial(_QuietStaticHandler, directory=DIST_DIR)
    server = _ReusableServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}/"
    finally:
        server.shutdown()
        server.server_close()


def test_e2e_dashboard_modals_switching_and_images(static_site_url):
    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="ru-RU")
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(f"{static_site_url}ru/", wait_until="networkidle")
        assert page.evaluate("() => document.documentElement.lang") == "ru"
        assert "Honest CQI" in page.title()

        # Hero metadata and initial Summer 2026 top entries
        body_text = page.locator("body").inner_text()
        assert "Лето 2026" in body_text
        assert "Re:ZERO" in body_text
        assert "False Memory" in body_text

        # First 10 poster thumbnails must load cleanly (scroll into view for lazy rows)
        page.evaluate("() => { const imgs = Array.from(document.querySelectorAll('tbody tr img')).slice(0, 10); imgs[imgs.length - 1]?.scrollIntoView(); }")
        page.wait_for_function(
            """() => {
                const imgs = Array.from(document.querySelectorAll('tbody tr img')).slice(0, 10);
                return imgs.length === 10 && imgs.every(img => img.complete && img.naturalWidth > 0);
            }""",
            timeout=10000,
        )

        # Open AnimeModal on top-ranked entry and verify key tabs
        page.locator("tbody tr button[aria-label^='Открыть']").first.click()
        dialog = page.locator("[role='dialog']").first
        dialog.wait_for(state="visible")

        dialog.get_by_role("tab", name="Аспекты 5D").click()
        assert "Честный ABSA" in dialog.inner_text()
        assert "PNG 1200×630" in dialog.inner_text()

        dialog.get_by_role("tab", name="Гистограмма 1–10").click()
        assert "Гистограмма" in dialog.inner_text()

        dialog.get_by_role("tab", name="Платформы и отзывы").click()
        cultural_text = dialog.inner_text()
        assert "Observed-Only" in cultural_text
        assert "MAL" in cultural_text

        page.keyboard.press("Escape")
        dialog.wait_for(state="hidden")

        # Open FormulaModal and switch honest methodology tabs
        page.locator("#openFormulaBtn").click()
        formula_dialog = page.locator("[role='dialog']").first
        formula_dialog.wait_for(state="visible")
        assert "Математическая спецификация Honest CQI" in formula_dialog.inner_text()
        formula_dialog.get_by_role("button", name="OOT Валидация и Ablation").click()
        assert "Out-of-Time" in formula_dialog.inner_text() or "RMSE" in formula_dialog.inner_text()
        page.keyboard.press("Escape")
        formula_dialog.wait_for(state="hidden")

        # Switch collection asynchronously via SeasonSelector to All-Time Top 500
        page.locator("button[title='Сменить сезон или год']").click()
        page.get_by_role("button", name="Топ-500 всех времён").click()
        page.wait_for_function("() => document.body.innerText.includes('500 тайтлов') && document.body.innerText.includes('Legend of the Galactic Heroes')")

        # Verify 4-preset lens switcher works on All-Time Top 500 (inside expandable Filters & Formula panel)
        page.get_by_role("button", name="Фильтры и формула").click()
        page.get_by_role("button", name="Выбор критиков").click()
        assert page.get_by_role("button", name="Выбор критиков").get_attribute("aria-pressed") == "true"
        page.get_by_role("button", name="Зал славы").click()
        assert page.get_by_role("button", name="Зал славы").get_attribute("aria-pressed") == "true"
        page.get_by_role("button", name="Кураторский").click()
        assert page.get_by_role("button", name="Кураторский").get_attribute("aria-pressed") == "true"

        # Verify "1 запись на франшизу" is automatically enabled for All-Time Top 100 and deduplicates Gintama
        franchise_btn = page.get_by_role("button", name="1 запись на франшизу")
        assert franchise_btn.get_attribute("aria-pressed") == "true"
        gintama_dedup_count = page.locator("tbody tr", has_text="Gintama").count()
        assert gintama_dedup_count == 1, f"Expected 1 deduplicated Gintama entry, got {gintama_dedup_count}"
        franchise_btn.click()
        assert franchise_btn.get_attribute("aria-pressed") == "false"
        assert page.locator("tbody tr", has_text="Gintama").count() >= 5

        # Switch interactive views cleanly (Grid -> Topology -> What-If -> Analytics -> Table)
        page.get_by_role("button", name="Карточки").click()
        page.wait_for_function("() => document.querySelectorAll('main img').length >= 20", timeout=10000)

        page.get_by_role("button", name="Ещё виды").click()
        page.get_by_role("button", name="Топология 2D/3D").click()
        page.wait_for_function("() => document.querySelectorAll('main svg').length >= 1", timeout=10000)

        page.get_by_role("button", name="Топология 2D/3D").click()
        page.get_by_role("button", name="What-If").click()
        page.get_by_text("What-If").first.wait_for(state="visible", timeout=10000)
        assert "What-If" in page.locator("main").inner_text()

        page.get_by_role("button", name="What-If").click()
        page.get_by_role("button", name="Аналитика").click()
        page.get_by_text("Сравнение эпох").wait_for(state="visible")
        analytics_text = page.locator("main").inner_text()
        assert "Сравнение эпох" in analytics_text
        assert "Рейтинг студий" in analytics_text

        page.get_by_role("button", name="Таблица").click()
        page.locator("tbody tr").first.wait_for(state="visible")
        # Verify URL deep-link reflects active collection
        assert "col=all-time" in page.url

        # WatchlistDrawer: open, add IDs, verify alignment/hide-watched controls, close
        page.get_by_role("button", name=re.compile(r"^Мои просмотры")).click()
        wl_dialog = page.locator("[role='dialog']").first
        wl_dialog.wait_for(state="visible")
        assert "Мои просмотры" in wl_dialog.inner_text()
        wl_dialog.locator("input[placeholder*='MAL ID']").fill("820, 5114")
        wl_dialog.get_by_role("button", name="Добавить").click()
        assert "В базе: 2" in wl_dialog.inner_text()
        wl_dialog.get_by_role("button", name="Закрыть", exact=True).click()
        wl_dialog.wait_for(state="hidden")

        # BookmarksDrawer: bookmark top entry, inspect drawer, close via button
        page.locator("tbody tr button[title='В закладки']").first.click()
        page.get_by_role("button", name=re.compile(r"^Закладки")).click()
        bookmarks_dialog = page.locator("[role='dialog']").first
        bookmarks_dialog.wait_for(state="visible")
        assert "Закладки (1)" in bookmarks_dialog.inner_text()
        bookmarks_dialog.get_by_role("button", name="Закрыть", exact=True).click()
        bookmarks_dialog.wait_for(state="hidden")

        # CompareModal: selecting 2 entries auto-opens comparison dialog; verify reopen via toolbar too
        page.locator("tbody tr button[title='Сравнить 1v1']").first.click()
        page.locator("tbody tr button[title='Сравнить 1v1']").first.click()
        compare_dialog = page.locator("[role='dialog']").first
        compare_dialog.wait_for(state="visible")
        assert "Сравнение тайтлов 1v1" in compare_dialog.inner_text()
        assert "Honest CQI" in compare_dialog.inner_text()
        page.keyboard.press("Escape")
        compare_dialog.wait_for(state="hidden")

        page.get_by_role("button", name=re.compile(r"^Сравнить(\s+\d+)?$")).click()
        compare_dialog.wait_for(state="visible")
        page.keyboard.press("Escape")
        compare_dialog.wait_for(state="hidden")

        # FranchiseDagViewer
        page.get_by_role("button", name="Граф франшиз").click()
        dag_dialog = page.locator("[role='dialog']").first
        dag_dialog.wait_for(state="visible")
        assert "Интерактивный граф франшиз сезона" in dag_dialog.inner_text()
        page.keyboard.press("Escape")
        dag_dialog.wait_for(state="hidden")

        # RadarCompatibilityOverlay
        page.get_by_role("button", name="Радар 5D").click()
        radar_dialog = page.locator("[role='dialog']").first
        radar_dialog.wait_for(state="visible")
        assert radar_dialog.locator("svg polygon").count() >= 2
        page.keyboard.press("Escape")
        radar_dialog.wait_for(state="hidden")

        # TasteBanditQuiz: answer 3 pairwise questions and apply personal ranking
        page.get_by_role("button", name="Квиз вкусов").click()
        quiz_dialog = page.locator("[role='dialog']").first
        quiz_dialog.wait_for(state="visible")
        for _ in range(3):
            quiz_dialog.locator(".grid button").first.click()
        apply_btn = quiz_dialog.get_by_role("button", name="Применить персональный рейтинг сезона →")
        apply_btn.wait_for(state="visible")
        apply_btn.click()
        quiz_dialog.wait_for(state="hidden")

        # Verify JSON & XML export downloads trigger cleanly (inside Export popover)
        with page.expect_download() as dl_json:
            page.get_by_role("button", name="Экспорт коллекции").click()
            page.locator("button[title='Скачать данные текущей коллекции в JSON']").click()
        assert dl_json.value.suggested_filename.endswith(".json")

        with page.expect_download() as dl_xml:
            page.get_by_role("button", name="Экспорт коллекции").click()
            page.locator("button[title='Скачать XML экспорт текущей коллекции для MyAnimeList']").click()
        assert dl_xml.value.suggested_filename.endswith(".xml")

        browser.close()

    assert console_errors == [], f"Unexpected browser console errors: {console_errors}"
    assert page_errors == [], f"Unexpected uncaught page errors: {page_errors}"


def test_e2e_v18_routes_lang_and_palette(static_site_url):
    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # Root / loads natively in English by default
        page.goto(static_site_url, wait_until="networkidle")
        assert page.evaluate("() => document.documentElement.lang") == "en"
        assert "Methodology" in page.locator("#openFormulaBtn").inner_text()
        assert "Grid" in page.locator("body").inner_text()

        # Global Ctrl+K Command Palette loads catalog_lite.json
        page.keyboard.press("Control+k")
        cp_input = page.locator("#cmd-palette-input")
        cp_input.wait_for(state="visible")
        cp_input.fill("Galactic Heroes")
        page.wait_for_function("() => (document.getElementById('cmd-palette-results')?.innerText || '').includes('Legend of the Galactic Heroes')")
        page.keyboard.press("Escape")

        # /versus/ 1v1 Battle Arena & Quiz (English default)
        page.goto(f"{static_site_url}versus/?a=820&b=5114", wait_until="networkidle")
        assert "1v1" in page.locator("body").inner_text()
        assert "Legend of the Galactic Heroes" in page.locator("body").inner_text()

        # /developers/ API reference & live embed/badge builder
        page.goto(f"{static_site_url}developers/", wait_until="networkidle")
        assert "/api/v1/lookup.json" in page.locator("body").inner_text()
        assert page.locator("#dev-badge-preview").count() == 1

        # Legacy /en/ URLs redirect cleanly to root EN equivalents
        page.goto(f"{static_site_url}en/", wait_until="networkidle")
        assert page.evaluate("() => document.documentElement.lang") == "en"
        assert "Methodology" in page.locator("#openFormulaBtn").inner_text()

        page.goto(f"{static_site_url}en/catalog/", wait_until="networkidle")
        assert "Global Catalog" in page.locator("body").inner_text()
        page.goto(f"{static_site_url}en/anime/820/", wait_until="networkidle")
        assert "Legend of the Galactic Heroes" in page.locator("body").inner_text()

        # Static English root hub routes (must declare lang="en" and stay error-free)
        for en_hub, expected_txt in (
            ("franchises/", "Where the Sequel Truly Beat the Original"),
            ("creators/", "Directors, Composers"),
            ("lab/", "Open Validation Lab"),
            ("lab/", "Rank Trajectory"),
            ("insights/", "Decade Trajectory"),
            ("versus/", "Two Lists (Shared)"),
            ("tierlist/", "Anime Tier-List Maker"),
            ("explore/", "Interactive 5D Similarity Graph"),
            ("developers/", "Developers API"),
            ("privacy/", "Zero Tracking"),
            ("movers/", "Weekly Movers"),
            ("winter-2027/", "Winter 2027"),
            ("retro-2026/", "2026 Anime Year in Review"),
            ("reading/", "Reading Edition"),
            ("reading/30002/", "CQI Rank"),
            ("dna/", "DNA"),
            ("methodology/", "Why Raw MAL Scores Mislead"),
        ):
            page.goto(f"{static_site_url}{en_hub}", wait_until="networkidle")
            assert page.evaluate("() => document.documentElement.lang") == "en", f"Wrong lang on /{en_hub}"
            assert expected_txt in page.locator("body").inner_text(), f"Missing {expected_txt!r} on /{en_hub}"

        for ru_hub, expected_txt in (
            ("ru/movers/", "Сдвиги недели"),
            ("ru/winter-2027/", "Winter 2027"),
            ("ru/retro-2026/", "Итоги аниме-года 2026"),
            ("ru/reading/", "Reading Edition"),
            ("ru/reading/30002/", "CQI Rank"),
            ("ru/dna/", "DNA"),
            ("ru/methodology/", "Почему нельзя верить рейтингу MAL"),
        ):
            page.goto(f"{static_site_url}{ru_hub}", wait_until="networkidle")
            assert page.evaluate("() => document.documentElement.lang") == "ru", f"Wrong lang on /{ru_hub}"
            assert expected_txt in page.locator("body").inner_text(), f"Missing {expected_txt!r} on /{ru_hub}"

        # v1.13 checks: zero leaked RU strings on /catalog/, Checklist PNG button, /ru/insights/
        page.goto(f"{static_site_url}catalog/", wait_until="networkidle")
        en_cat_txt = page.locator("body").inner_text()
        for leaked in ("Только GEM", "Показать ещё", "Найдено:", "Мульти-фильтр"):
            assert leaked not in en_cat_txt, f"RU string leaked on /catalog/: {leaked}"
        assert "Checklist PNG" in en_cat_txt

        # v1.13 Smart Ctrl+K: Russian trope synonym & "like Frieren" similarity search
        page.keyboard.press("Control+k")
        cp_input = page.locator("#cmd-palette-input")
        cp_input.wait_for(state="visible")
        cp_input.fill("таймлуп")
        page.wait_for_function("() => (document.getElementById('cmd-palette-results')?.innerText || '').includes('Steins;Gate')")
        cp_input.fill("like Frieren")
        page.wait_for_function("() => (document.getElementById('cmd-palette-results')?.innerText || '').includes('Similar to:')")
        page.keyboard.press("Escape")

        # v1.13 FranchisesHub search & sort + HypeRadarView + persistent My Preset
        page.goto(f"{static_site_url}franchises/", wait_until="networkidle")
        fr_inp = page.locator("input[placeholder*='Gintama']")
        fr_inp.fill("Gintama")
        page.wait_for_function("() => document.body.innerText.includes('Gintama')")

        page.evaluate("() => localStorage.setItem('animetop_custom_preset_v1', JSON.stringify({wRev:1.8,wCur:1.0,wSeq:0.5}))")
        page.goto(static_site_url, wait_until="networkidle")
        assert "What-If custom weights" in page.locator("body").inner_text()
        page.get_by_role("button", name=re.compile(r"^(?:Views|Ещё виды)\b")).click()
        page.get_by_role("button", name=re.compile(r"Hype Radar|Радар хайпа")).click()
        page.wait_for_function("() => document.querySelectorAll('main svg circle').length >= 5", timeout=10000)
        page.goto(f"{static_site_url}catalog/", wait_until="networkidle")
        assert "My Preset" in page.locator("body").inner_text()
        page.evaluate("() => localStorage.removeItem('animetop_custom_preset_v1')")

        # /ru/insights/ + clickable links to /ru/catalog/ + East-West studios
        page.goto(f"{static_site_url}ru/insights/", wait_until="networkidle")
        ins_txt = page.locator("body").inner_text()
        assert "Карта жанров, эпох и студий" in ins_txt
        assert "Любимцы Востока" in ins_txt
        assert page.locator("a[href*='/catalog/?studio=']").count() >= 5
        assert page.locator("a[href*='/catalog/?genre=']").count() >= 5

        # /catalog/?decade= & confidence filter
        page.goto(f"{static_site_url}catalog/?decade=2010-2014&conf=high", wait_until="networkidle")
        assert "High confidence only" in page.locator("body").inner_text()

        # /versus/ Longevity curve SVG overlay (heading uses CSS uppercase)
        page.goto(f"{static_site_url}versus/?a=820&b=5114", wait_until="networkidle")
        page.wait_for_function("() => document.body.innerText.toLowerCase().includes('longevity curve')", timeout=10000)

        # /tierlist/, /explore/, /privacy/, /ru/privacy/
        page.goto(f"{static_site_url}tierlist/", wait_until="networkidle")
        assert "Tier-List Maker" in page.locator("body").inner_text()
        page.goto(f"{static_site_url}explore/", wait_until="networkidle")
        page.wait_for_function("() => document.querySelectorAll('main svg circle').length >= 5", timeout=10000)
        page.goto(f"{static_site_url}ru/privacy/", wait_until="networkidle")
        assert "Без трекеров" in page.locator("body").inner_text()
        page.goto(f"{static_site_url}privacy/", wait_until="networkidle")
        assert "Zero Tracking" in page.locator("body").inner_text()

        # v1.35 SpotTheBiasQuiz on /ru/methodology/#spot-the-bias + Top Unadapted toggle on /reading/
        page.goto(f"{static_site_url}ru/methodology/#spot-the-bias", wait_until="networkidle")
        quiz = page.locator("#spot-the-bias")
        quiz.wait_for(state="visible", timeout=5000)
        quiz.locator("button").first.click()
        page.goto(f"{static_site_url}reading/", wait_until="networkidle")
        unad_btn = page.locator("#reading-unadapted-showcase-btn")
        unad_btn.wait_for(state="visible", timeout=5000)
        unad_btn.click()
        page.wait_for_function("() => document.querySelectorAll('table tbody tr, article').length >= 1", timeout=5000)
        # v1.36 Source vs Anime quadrant scatter, Conformal audit on /lab/, Spring 2027 t0 on /winter-2027/
        page.locator("#source-vs-anime-scatter").scroll_into_view_if_needed()
        page.locator("#source-vs-anime-scatter svg circle").first.wait_for(state="visible", timeout=5000)
        page.goto(f"{static_site_url}lab/#conformal-audit", wait_until="networkidle")
        page.locator("#conformal-audit").wait_for(state="visible", timeout=5000)
        page.goto(f"{static_site_url}winter-2027/", wait_until="networkidle")
        page.locator("#spring-2027-t0").wait_for(state="visible", timeout=5000)
        assert "v3 " in page.locator("#adaptation-2027-t0").inner_text()

        # v1.75/v1.76 Story essay, EraScoreTranslator, rev_adj ?rev=0, Controlled & v1.76 Lab audits
        page.goto(f"{static_site_url}story/", wait_until="networkidle")
        page.locator("#era-score-slider").wait_for(state="visible", timeout=5000)
        page.locator("#era-score-slider").fill("9")
        page.locator("#era-score-slider").dispatch_event("input")
        page.goto(f"{static_site_url}ru/story/", wait_until="networkidle")
        assert "Переводчик оценок между эпохами" in page.locator("body").inner_text()
        page.goto(f"{static_site_url}?rev=0", wait_until="networkidle")
        assert page.get_by_role("button", name="rev_adj: OFF").get_attribute("aria-pressed") == "true"
        page.goto(f"{static_site_url}lab/#v2-rfc", wait_until="networkidle")
        page.locator("#controlled-audits").wait_for(state="visible", timeout=5000)
        page.locator("#v176-audits").wait_for(state="visible", timeout=5000)
        page.locator("#v177-audits").wait_for(state="visible", timeout=5000)
        page.locator("#v2-rfc").wait_for(state="visible", timeout=5000)
        page.locator("#v179-audits").wait_for(state="visible", timeout=5000)
        page.get_by_role("button", name="v2: ramp 4–7y").click()
        assert page.get_by_role("button", name="v2: ramp 4–7y").get_attribute("aria-pressed") == "true"

        page.goto(f"{static_site_url}dna/#mal-shelf-audit", wait_until="networkidle")
        page.locator("#mal-shelf-audit").wait_for(state="visible", timeout=5000)
        mal_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            "<myanimelist>"
            "<anime><series_animedb_id>820</series_animedb_id><my_score>10</my_score><my_status>Completed</my_status></anime>"
            "<anime><series_animedb_id>5114</series_animedb_id><my_score>9</my_score><my_status>Completed</my_status></anime>"
            "<anime><series_animedb_id>52991</series_animedb_id><my_score>9</my_score><my_status>Completed</my_status></anime>"
            "</myanimelist>"
        )
        page.locator("#mal-shelf-audit input[type='file']").set_input_files(
            {"name": "test_mal.xml", "mimeType": "text/xml", "buffer": mal_xml.encode("utf-8")}
        )
        page.locator("#mal-shelf-audit").get_by_text("E−W Lean").wait_for(state="visible", timeout=5000)
        with page.expect_download(timeout=20000) as dl_png:
            page.locator("#mal-shelf-audit").get_by_role("button", name="Audit PNG 1200×630").click()
        assert dl_png.value.suggested_filename.endswith(".png")

        page.goto(f"{static_site_url}versus/?a=820&b=5114", wait_until="networkidle")
        page.get_by_role("button", name="rev_adj: ON").click()
        assert page.get_by_role("button", name="rev_adj: OFF").get_attribute("aria-pressed") == "true"

        browser.close()

    assert console_errors == [], f"Unexpected browser console errors: {console_errors}"
    assert page_errors == [], f"Unexpected uncaught page errors: {page_errors}"


def test_e2e_mobile_viewport_390x844(static_site_url):
    """Verify zero horizontal overflow and responsive navigation/modals on a 390x844 mobile viewport."""
    console_errors = []
    page_errors = []
    failed_requests = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "requestfailed",
            lambda req: failed_requests.append(f"{req.url} -> {req.failure}"),
        )

        for route in ("", "catalog/", "insights/", "versus/?a=820&b=5114"):
            page.goto(f"{static_site_url}{route}", wait_until="networkidle")
            overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 2, f"Mobile horizontal overflow ({overflow}px) on /{route}"

        # Modal opens cleanly on mobile and closes via Escape
        page.goto(f"{static_site_url}", wait_until="networkidle")
        page.locator("#openFormulaBtn").tap()
        page.wait_for_function("() => Boolean(document.querySelector('[role=\"dialog\"]'))", timeout=5000)
        page.keyboard.press("Escape")
        browser.close()

    assert console_errors == [], (
        f"Unexpected mobile console errors: {console_errors}; failed_requests={failed_requests}"
    )
    assert page_errors == [], f"Unexpected mobile page errors: {page_errors}"
