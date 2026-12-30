# Chrome Web Store & Firefox Add-ons Listing (`v2.18.0`)

Last Updated: 2026-12-30

## Basic Listing
- **Name:** AnimeTop — Honest CQI Overlay
- **Short description:** `Shows calibrated Honest CQI anime and manga scores, 5D review breakdowns, and MAL sort-bias notes right on the page.`
- **Category:** Productivity (or Fun)
- **Language:** English (with RU/EN switch inside the popup)
- **Version:** 2.18.0

## Detailed Description
Adds Honest CQI scores next to titles on:
- MyAnimeList (`myanimelist.net`)
- Shikimori (`shikimori.one`, `shikimori.me`, `shikimori.io`, `shikimori.org`, `shiki.one`)
- AniList (`anilist.co`)
- Bangumi (`bangumi.tv`, `bgm.tv`, `chii.in`)
- AniDB (`anidb.net`)
- Filmarks (`filmarks.com`)
- MangaDex (`mangadex.org`)
- RanobeDB (`ranobedb.org`)
- NovelUpdates (`novelupdates.com`)

What it adds:
- Inline CQI chips in top charts, search results, and manga lists.
- Hover tooltip with MAL score difference, archive rank, main audience complaint (EN), and Bangumi ZH shift tag (+0.555).
- Full page card with 5D review aspect bars (Plot, Animation, Sound, Characters, Pacing) and 90% confidence intervals. Shows 2 to 4 year aging estimates for 2024–2026 releases.
- Popup with 4 ranking presets (Curator, Critics, Reviews First, Hall of Fame), offline title search, RU/EN switch, and links to the frozen 2026 snapshot.
- Toggleable Sort by CQI button on MyAnimeList Top Anime pages.

## Permissions Justification
- **`storage`**: Stores the local lookup cache, active preset, language, and enabled toggle in the browser.
- **`host_permissions` (`https://artemchik103.github.io/*`)**: Reads static public JSON files from AnimeTop API v1.
- **`host_permissions` (supported anime and reading sites)**: Inserts score badges and tooltips directly on supported catalog pages.

## Privacy Policy Summary
- No user data is collected, sold, or sent to third parties.
- No accounts, cookies, analytics, or remote scripts.
- All requests are read-only GET calls to static files on GitHub Pages.
- Full text: `https://artemchik103.github.io/animetop/privacy/`

## Build Packages
Run `python scripts/build_userscript.py` and `python scripts/package_extension.py` to generate in the repo root:
- `animetop-extension-v2.18.0.zip` (Chrome, Edge, Brave, Opera)
- `animetop-extension-firefox-v2.18.0.zip` (Firefox Add-ons / AMO, MV3)
