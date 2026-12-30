# Browser Extension Submission Checklist (`v2.18.0`)

Checklist for **Chrome Web Store**, **Edge Add-ons**, and **Firefox AMO**.

## 1. Release Files
Both archives are already built in the repository root and attached to GitHub Release `v1.55.0`:
- `animetop-extension-v2.18.0.zip` (Chrome, Edge, Brave, Opera MV3)
- `animetop-extension-firefox-v2.18.0.zip` (Firefox MV3, Gecko ID `animetop-honest-cqi@artemchik103.github.io`, `strict_min_version: 121.0`)
- `extension/animetop-honest-cqi.user.js` (Tampermonkey / Violentmonkey userscript)

To rebuild them locally:
```powershell
python scripts/build_userscript.py
python scripts/package_extension.py
```

## 2. Store Images (`docs/store/`)
- [x] Icon (128×128): `icon_128x128.png`
- [x] Promo tile (440×280): `promo_tile_440x280.png`
- [x] Marquee (1400×560): `marquee_1400x560.png`
- [x] Slot 1 (1280×800): `01_dashboard_all_time.png`
- [x] Slot 2 (1280×800): `04_extension_mal_overlay.png`
- [x] Slot 3 (1280×800): `07_mal_reviews_sort_bias.png`
- [x] Slot 4 (1280×800): `02_versus_arena.png`
- [x] Slot 5 (1280×800): `03_developers_api_embeds.png`
- Extra images (for Firefox AMO or README): `05_tierlist_maker.png`, `06_5d_similarity_graph.png`

## 3. Permissions Justification
- **`storage`**: saves preset choice, language (RU/EN), enabled toggle, and a local 12-hour cache of read-only lookup files.
- **`host_permissions`**:
  - `https://artemchik103.github.io/*`: fetches public static JSON lookup files (`lookup.json`, `anilist-lookup.json`, `east-lookup.json`, `reading_lookup.json`, `winter-2027-lookup.json`).
  - Supported database hosts (`myanimelist.net`, `shikimori.*`, `anilist.co`, `bangumi.tv`, `bgm.tv`, `chii.in`, `anidb.net`, `filmarks.com`, `mangadex.org`, `ranobedb.org`, `novelupdates.com`): inserts CQI score badges, hover tooltips, 5D bars, and MAL `/reviews` sort-bias notes.

## 4. Privacy & Testing
- [x] Privacy Policy URL: `https://artemchik103.github.io/animetop/privacy/`
- [x] No analytics, no cookies, no user accounts, no remote code execution.
- [x] Single-purpose statement: `Displays cross-platform Honest CQI ratings, 5D review summaries, and MAL review sort-bias indicators on supported anime and manga database websites.`
- [x] Automated Playwright MV3 test passes (`tests/test_extension_e2e.py`).
