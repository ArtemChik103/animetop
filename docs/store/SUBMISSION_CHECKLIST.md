# Browser Extension Submission Checklist — AnimeTop Honest CQI (v2.16.0)

Ready-to-submit checklist for **Chrome Web Store**, **Edge Add-ons**, and **Firefox AMO**.

## 1. Release Artifacts
Generate fresh ZIP archives and unified userscript before upload:
```bash
python scripts/build_userscript.py
python scripts/package_extension.py
```
Expected local files (also published automatically on every GitHub tag `v*`):
- `animetop-extension-v2.16.0.zip` (Chrome / Edge / Brave / Opera MV3)
- `animetop-extension-firefox-v2.16.0.zip` (Firefox MV3, Gecko ID `animetop-honest-cqi@artemchik103.github.io`, `strict_min_version: 121.0`)
- `extension/animetop-honest-cqi.user.js` (Tampermonkey / Violentmonkey userscript, generated from `extension/content.js`)

## 2. Store Graphics (`docs/store/`) — Chrome Web Store top-5 upload order
- [x] `icon_128x128.png` — Extension store icon (128×128)
- [x] `promo_tile_440x280.png` — Small promo tile (440×280)
- [x] `marquee_1400x560.png` — Marquee banner (1400×560)
- [x] **Slot 1:** `01_dashboard_all_time.png` — 1280×800 All-Time dashboard
- [x] **Slot 2:** `04_extension_mal_overlay.png` — 1280×800 live MAL anime overlay & hover tooltip
- [x] **Slot 3:** `07_mal_reviews_sort_bias.png` — 1280×800 MAL `/reviews` Sort Bias warning pill
- [x] **Slot 4:** `02_versus_arena.png` — 1280×800 1v1 Versus Arena
- [x] **Slot 5:** `03_developers_api_embeds.png` — 1280×800 Developers API v1 & Embed builder
- Additional archived screenshots (for Firefox AMO / GitHub README): `05_tierlist_maker.png`, `06_5d_similarity_graph.png`

## 3. Permissions Justification
- **`storage`**: saves user preferences locally (`enabled`, `preset`, `lang`, chip filters, 12-hour read-only lookup cache). Zero cloud sync or telemetry.
- **`host_permissions`**:
  - `https://artemchik103.github.io/*`: fetches read-only static JSON API (`/api/v1/lookup.json`, `anilist-lookup.json`, `east-lookup.json`, `reading_lookup.json`, `winter-2027-lookup.json`).
  - Supported anime/reading hosts (`myanimelist.net`, `shikimori.*`, `anilist.co`, `bangumi.tv`, `bgm.tv`, `chii.in`, `anidb.net`, `filmarks.com`, `mangadex.org`, `ranobedb.org`, `novelupdates.com`): injects Shadow DOM CQI overlay cards, hover previews, inline badges, and the MAL `/reviews` Sort Bias indicator.

## 4. Privacy & Compliance
- [x] Privacy Policy URL: `https://artemchik103.github.io/animetop/privacy/`
- [x] Zero analytics, zero cookies, zero remote code execution, zero tracking SDKs.
- [x] Single-purpose statement: *"Overlays calibrated cross-platform Honest CQI anime and reading ratings, 5D review aspect profiles, and MAL review sort-bias warnings on supported database websites."*
- [x] Automated Playwright MV3 smoke test passes (`tests/test_extension_e2e.py`).
