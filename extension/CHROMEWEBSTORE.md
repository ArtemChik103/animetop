# Chrome Web Store & Firefox Add-ons Listing — AnimeTop Honest CQI Overlay

Last Updated: 2026-12-26

## Basic Listing
- **Name:** AnimeTop — Honest CQI Overlay
- **Short description:** Honest CQI v2.4 scores, Winter 2027 t0/v2 forecasts, Reading Edition inline chips (incl. MangaDex), Era Percentiles, Compare-with-Source links, Copy MD Badge, 5D aspect profiles, eastern ratings, and + Reading List quick-add.
- **Category:** Productivity / Fun
- **Language:** English & Russian
- **Version:** 2.4.0

## Detailed Description
See honest cross-platform anime scores directly where you browse. This lightweight extension overlays **Honest CQI** ratings, delta vs MyAnimeList, global archive rank, **Hidden Gem** / **Donghua** badges, 5-axis aspect breakdowns, and Bangumi/AniDB/Filmarks scores on:
- MyAnimeList (`myanimelist.net`)
- Shikimori (`shikimori.one`, `shikimori.me`, `shikimori.io`, `shikimori.org`, `shiki.one`)
- AniList (`anilist.co`)
- Bangumi (`bangumi.tv`, `bgm.tv`, `chii.in`)
- AniDB (`anidb.net`)
- Filmarks (`filmarks.com`)
- MangaDex (`mangadex.org` — Reading Edition)

Features:
- Instant inline `CQI` score chips next to titles in lists, search results, and top charts (skipping sub-routes like `/reviews`, `/characters`, `/staff`).
- Hover tooltips with score delta vs MAL and archive rank.
- Full page card showing 5D aspect bars (`Plot`, `Anim`, `Sound`, `Cast`, `Pace`), `z_genre` relative score, eastern ratings, and concise audience summary (`why_loved` / `why_loved_en` with `RU / EN` toggle).
- Live preset switcher inside the popup (`Curator`, `Critics Choice`, `Reviews First`, `Hall of Fame`) — updates open tabs immediately via `storage.onChanged` with zero page reload.
- Toggleable **Sort by Honest CQI / Restore original MAL order** button on MyAnimeList Top Anime pages.

## Permissions Justification
- **`storage`**: Stores cached lookup tables (`lookup.json`, `anilist-lookup.json`, `east-lookup.json`), active preset, and enabled toggle locally in the browser to avoid repeated network requests.
- **`host_permissions` (`https://artemchik103.github.io/*`)**: Reads the public static AnimeTop JSON API v1 and per-title detail JSONs.
- **`host_permissions` (MAL, Shikimori mirrors, AniList, Bangumi, AniDB, Filmarks)**: Inserts score badges and hover cards directly on supported anime database pages.

## Privacy Policy Summary
- **No user data is collected, sold, or transmitted.**
- **No accounts, cookies, analytics, or remote scripts.**
- All requests are strictly read-only GET calls to the static GitHub Pages API.

## Build Packages (Chrome + Firefox)
Run `python scripts/package_extension.py` to generate:
- `animetop-extension-v2.4.0.zip` (Chrome / Edge / Brave Web Store)
- `animetop-extension-firefox-v2.4.0.zip` (Firefox Add-ons / AMO, MV3 with `browser_specific_settings.gecko` and `background.scripts`)
