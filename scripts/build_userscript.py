"""
Single-source-of-truth generator: builds extension/animetop-honest-cqi.user.js
directly from extension/content.js + extension/manifest.json.

Only the thin Chrome MV3 runtime/storage transport blocks are replaced with
Tampermonkey/Violentmonkey GM_* shims, eliminating dual-file drift forever.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
EXT_DIR = BASE_DIR / "extension"
MANIFEST_PATH = EXT_DIR / "manifest.json"
CONTENT_PATH = EXT_DIR / "content.js"
USERSCRIPT_PATH = EXT_DIR / "animetop-honest-cqi.user.js"

FETCH_DETAIL_SRC = """  async function fetchDetail(malId) {
    if (detailCache.has(malId)) return detailCache.get(malId);
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'GET_DETAIL', malId });
      if (resp?.ok && resp.detail) {
        detailCache.set(malId, resp.detail);
        return resp.detail;
      }
    } catch {
      // ignore detail fetch failure
    }
    return null;
  }"""

FETCH_DETAIL_GM = """  async function fetchDetail(malId) {
    if (detailCache.has(malId)) return detailCache.get(malId);
    try {
      const detail = await gmFetchJson(`${API_BASE}/anime/${encodeURIComponent(malId)}.json`);
      if (detail) {
        detailCache.set(malId, detail);
        return detail;
      }
    } catch {
      // ignore detail fetch failure
    }
    return null;
  }"""

LOAD_DATA_SRC = """  async function loadData() {
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'GET_CQI_DATA' });
      if (!resp?.ok || !resp.enabled) {
        isEnabled = false;
        removePageCard();
        hideTooltip();
        clearInlineBadges();
        return false;
      }
      isEnabled = true;
      cachedLookup = resp.lookup || {};
      cachedAlLookup = resp.alLookup || {};
      cachedEastLookup = resp.eastLookup || { bangumi: {}, anidb: {}, filmarks: {} };
      cachedReadingLookup = resp.readingLookup || { mal: {}, anilist: {} };
      cachedWinterLookup = resp.winterLookup || { mal: {}, anilist: {} };
      cachedArbLookup = resp.arbLookup || {};
      cachedDecayLookup = resp.decayLookup || {};
      activePreset = resp.preset || 'c';
      activeLang = resp.lang === 'ru' ? 'ru' : 'en';
      hideLowConf = Boolean(resp.hideLowConf);
      hideMv = Boolean(resp.hideMv);
      minDelta = Number(resp.minDelta || 0);
      return true;
    } catch {
      return false;
    }
  }"""

LOAD_DATA_GM = """  async function loadData(force = false) {
    const cachedAt = Number(GM_getValue('cqi_cached_at', 0) || 0);
    if (!force && cachedAt > 0 && Date.now() - cachedAt < CACHE_TTL_MS) {
      try {
        const l = GM_getValue('cqi_lookup', null);
        if (l) {
          cachedLookup = typeof l === 'string' ? JSON.parse(l) : l;
          cachedAlLookup = JSON.parse(GM_getValue('cqi_al_lookup', '{}') || '{}');
          cachedEastLookup = JSON.parse(GM_getValue('cqi_east_lookup', '{"bangumi":{},"anidb":{},"filmarks":{}}') || '{}');
          cachedReadingLookup = JSON.parse(GM_getValue('cqi_reading_lookup', '{"mal":{},"anilist":{},"mangadex":{}}') || '{}');
          cachedWinterLookup = JSON.parse(GM_getValue('cqi_winter_lookup', '{"mal":{},"anilist":{}}') || '{}');
          cachedArbLookup = JSON.parse(GM_getValue('cqi_arb_lookup', '{}') || '{}');
          cachedDecayLookup = JSON.parse(GM_getValue('cqi_decay_lookup', '{}') || '{}');
          isEnabled = true;
          return true;
        }
      } catch {
        // fall through to fresh fetch
      }
    }
    try {
      const [l, al, east, read, win, arb, dec] = await Promise.all([
        gmFetchJson(`${API_BASE}/lookup.json`),
        gmFetchJson(`${API_BASE}/anilist-lookup.json`).catch(() => ({})),
        gmFetchJson(`${API_BASE}/east-lookup.json`).catch(() => ({ bangumi: {}, anidb: {}, filmarks: {} })),
        gmFetchJson(`${SITE_BASE}/data/reading_lookup.json`).catch(() => ({ mal: {}, anilist: {}, mangadex: {} })),
        gmFetchJson(`${API_BASE}/winter-2027-lookup.json`).catch(() => ({ mal: {}, anilist: {} })),
        gmFetchJson(`${API_BASE}/absa-arbitration-lookup.json`).catch(() => ({})),
        gmFetchJson(`${API_BASE}/rating-decay-report.json`).catch(() => ({})),
      ]);
      cachedLookup = l || {};
      cachedAlLookup = al || {};
      cachedEastLookup = east || { bangumi: {}, anidb: {}, filmarks: {} };
      cachedReadingLookup = read || { mal: {}, anilist: {}, mangadex: {} };
      cachedWinterLookup = win || { mal: {}, anilist: {} };
      cachedArbLookup = arb || {};
      cachedDecayLookup = (dec && dec.by_mal_id) ? dec.by_mal_id : {};
      GM_setValue('cqi_lookup', JSON.stringify(cachedLookup));
      GM_setValue('cqi_al_lookup', JSON.stringify(cachedAlLookup));
      GM_setValue('cqi_east_lookup', JSON.stringify(cachedEastLookup));
      GM_setValue('cqi_reading_lookup', JSON.stringify(cachedReadingLookup));
      GM_setValue('cqi_arb_lookup', JSON.stringify(cachedArbLookup));
      GM_setValue('cqi_decay_lookup', JSON.stringify(cachedDecayLookup));
      GM_setValue('cqi_winter_lookup', JSON.stringify(cachedWinterLookup));
      GM_setValue('cqi_cached_at', Date.now());
      isEnabled = true;
      return true;
    } catch {
      return Boolean(cachedLookup);
    }
  }"""

STORAGE_BLOCK_SRC = """  // Live preset & enable/disable updates across open tabs without reloading
  try {
    chrome.storage?.onChanged?.addListener((changes, area) => {
      if (area !== 'local') return;
      if (changes.preset) {
        activePreset = changes.preset.newValue || 'c';
        clearInlineBadges();
        updateMalTopButtonLabel();
        inspectCurrentPage(true);
      }
      if (changes.lang) {
        activeLang = changes.lang.newValue === 'ru' ? 'ru' : 'en';
        inspectCurrentPage(true);
      }
      if (changes.hideLowConf || changes.hideMv || changes.minDelta) {
        if (changes.hideLowConf) hideLowConf = Boolean(changes.hideLowConf.newValue);
        if (changes.hideMv) hideMv = Boolean(changes.hideMv.newValue);
        if (changes.minDelta) minDelta = Number(changes.minDelta.newValue || 0);
        clearInlineBadges();
        annotateVisibleLinks();
      }
      if (changes.enabled) {
        isEnabled = Boolean(changes.enabled.newValue);
        if (!isEnabled) {
          removePageCard();
          hideTooltip();
          clearInlineBadges();
        } else {
          inspectCurrentPage(true);
        }
      }
    });
  } catch {
    // ignore if storage.onChanged unavailable
  }"""

STORAGE_BLOCK_GM = """  for (const [key, label] of Object.entries(PRESET_LABELS)) {
    GM_registerMenuCommand(`Preset: ${label}`, () => {
      activePreset = key;
      GM_setValue('cqi_preset', key);
      clearInlineBadges();
      updateMalTopButtonLabel();
      inspectCurrentPage(true);
    });
  }
  GM_registerMenuCommand('Language: English (EN)', () => {
    activeLang = 'en'; GM_setValue('cqi_lang', 'en'); inspectCurrentPage(true);
  });
  GM_registerMenuCommand('Language: Русский (RU)', () => {
    activeLang = 'ru'; GM_setValue('cqi_lang', 'ru'); inspectCurrentPage(true);
  });
  GM_registerMenuCommand('Toggle: Hide low-confidence badges', () => {
    hideLowConf = !hideLowConf; GM_setValue('cqi_hide_low', hideLowConf); clearInlineBadges(); annotateVisibleLinks();
  });
  GM_registerMenuCommand('Toggle: Hide MV / promo shorts', () => {
    hideMv = !hideMv; GM_setValue('cqi_hide_mv', hideMv); clearInlineBadges(); annotateVisibleLinks();
  });
  GM_registerMenuCommand('Toggle: Only Δ vs MAL ≥ +0.3', () => {
    minDelta = minDelta > 0 ? 0 : 0.3; GM_setValue('cqi_min_delta', minDelta); clearInlineBadges(); annotateVisibleLinks();
  });
  GM_registerMenuCommand('Refresh CQI Database', async () => {
    await loadData(true);
    clearInlineBadges();
    inspectCurrentPage(true);
  });"""

GM_HEADER_PREFIX = """  const SITE_BASE = 'https://artemchik103.github.io/animetop';"""
GM_HEADER_REPL = """  'use strict';
  const SITE_BASE = 'https://artemchik103.github.io/animetop';
  const API_BASE = `${SITE_BASE}/api/v1`;
  const CACHE_TTL_MS = 12 * 60 * 60 * 1000;
  function gmFetchJson(url) {
    return new Promise((resolve, reject) => {
      GM_xmlhttpRequest({
        method: 'GET',
        url,
        onload: (res) => {
          if (res.status >= 200 && res.status < 300) {
            try { resolve(JSON.parse(res.responseText)); } catch (e) { reject(e); }
          } else {
            reject(new Error(`HTTP ${res.status}`));
          }
        },
        onerror: (err) => reject(err),
      });
    });
  }"""

STATE_SRC = """  let activePreset = 'c';
  let activeLang = 'en';
  let hideLowConf = false;
  let hideMv = false;
  let minDelta = 0;"""

STATE_GM = """  let activePreset = GM_getValue('cqi_preset', 'c') || 'c';
  let activeLang = GM_getValue('cqi_lang', 'en') === 'ru' ? 'ru' : 'en';
  let hideLowConf = Boolean(GM_getValue('cqi_hide_low', false));
  let hideMv = Boolean(GM_getValue('cqi_hide_mv', false));
  let minDelta = Number(GM_getValue('cqi_min_delta', 0) || 0);"""


def render_userscript() -> str:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    ver = str(manifest.get("version") or "2.12.0")
    desc = str(manifest.get("description") or "AnimeTop Honest CQI Overlay")
    matches = manifest.get("content_scripts", [{}])[0].get("matches") or []
    match_lines = "\n".join(f"// @match        {m}" for m in matches)
    header = (
        "// ==UserScript==\n"
        "// @name         AnimeTop — Honest CQI Overlay\n"
        "// @name:ru      AnimeTop — Honest CQI (честный рейтинг аниме и манги)\n"
        "// @namespace    https://artemchik103.github.io/animetop/\n"
        f"// @version      {ver}\n"
        f"// @description  {desc}\n"
        "// @description:ru Оценки Honest CQI, 5D-разбор отзывов, метка Bangumi ZH (+0.555), прогноз на 2–4 года и предупреждение Sort Bias на MAL, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB и NovelUpdates.\n"
        "// @author       pechkurofff\n"
        "// @license      MIT\n"
        f"{match_lines}\n"
        "// @grant        GM_xmlhttpRequest\n"
        "// @grant        GM_getValue\n"
        "// @grant        GM_setValue\n"
        "// @grant        GM_registerMenuCommand\n"
        "// @connect      artemchik103.github.io\n"
        "// @run-at       document-idle\n"
        "// ==/UserScript==\n"
        "// GENERATED by scripts/build_userscript.py from extension/content.js — do NOT edit directly.\n\n"
    )
    src = CONTENT_PATH.read_text(encoding="utf-8").replace("\r\n", "\n")
    replacements = [
        ("GM_HEADER_PREFIX", GM_HEADER_PREFIX, GM_HEADER_REPL),
        ("STATE_SRC", STATE_SRC, STATE_GM),
        ("FETCH_DETAIL_SRC", FETCH_DETAIL_SRC, FETCH_DETAIL_GM),
        ("LOAD_DATA_SRC", LOAD_DATA_SRC, LOAD_DATA_GM),
        ("STORAGE_BLOCK_SRC", STORAGE_BLOCK_SRC, STORAGE_BLOCK_GM),
    ]
    for label, old, new in replacements:
        if src.count(old) != 1:
            raise RuntimeError(f"build_userscript.py anchor mismatch for {label}: found {src.count(old)} occurrences")
        src = src.replace(old, new, 1)
    return header + src


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    check_only = "--check" in sys.argv
    rendered = render_userscript()
    if check_only:
        existing = USERSCRIPT_PATH.read_text(encoding="utf-8").replace("\r\n", "\n") if USERSCRIPT_PATH.exists() else ""
        if existing != rendered:
            print("[FAIL] extension/animetop-honest-cqi.user.js is out of sync with extension/content.js!", file=sys.stderr)
            sys.exit(1)
        print("[OK] userscript matches single source of truth (extension/content.js).")
        return
    USERSCRIPT_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"[OK] Generated {USERSCRIPT_PATH.name} ({len(rendered.encode('utf-8')) / 1024:.1f} KB) from extension/content.js")


if __name__ == "__main__":
    main()
