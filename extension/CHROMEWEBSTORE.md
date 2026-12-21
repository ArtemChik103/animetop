# Chrome Web Store Listing — AnimeTop Honest CQI Overlay

Last Updated: 2026-12-22

## Basic Listing
- **Name:** AnimeTop — Honest CQI Overlay
- **Short description:** Shows Honest CQI scores, 4 scoring presets, 5D aspect profiles, eastern ratings, and hover tooltips on MAL, Shikimori, and AniList.
- **Category:** Productivity / Fun
- **Language:** English & Russian
- **Version:** 1.2.0

## Detailed Description
See honest cross-platform anime scores directly where you browse. This lightweight extension overlays **Honest CQI** ratings, delta vs MyAnimeList, global archive rank, **Hidden Gem** / **Donghua** badges, 5-axis aspect breakdowns, and Bangumi/AniDB/Filmarks scores on:
- MyAnimeList (`myanimelist.net`)
- Shikimori (`shikimori.one`, `shikimori.me`, `shikimori.io`, `shikimori.org`, `shiki.one`)
- AniList (`anilist.co`)

Features:
- Instant inline `CQI` score chips next to titles in lists, search results, and top charts.
- Hover tooltips with score delta vs MAL and archive rank.
- Full page card showing 5D aspect bars (`Plot`, `Anim`, `Sound`, `Cast`, `Pace`), eastern ratings, and concise audience summary (`why_loved`).
- Preset switcher inside the popup (`Curator`, `Critics Choice`, `Reviews First`, `Hall of Fame`).
- One-click **Sort by Honest CQI** button on MyAnimeList Top Anime pages.

## Permissions Justification
- **`storage`**: Stores the cached score lookup table, active preset, and enabled toggle locally in the browser to avoid repeated network requests.
- **`host_permissions` (`https://artemchik103.github.io/*`)**: Reads the public static AnimeTop JSON API (`lookup.json`, `anilist-lookup.json`, and per-title detail JSONs).
- **`host_permissions` (MAL, Shikimori mirrors, AniList)**: Inserts score badges and hover cards directly on supported anime database pages.

## Privacy Policy Summary
- **No user data is collected, sold, or transmitted.**
- **No accounts, cookies, analytics, or remote scripts.**
- All requests are strictly read-only GET calls to the static GitHub Pages API.

## Build Package
Run `python scripts/package_extension.py` to generate a clean `extension-v1.2.0.zip` ready for Chrome Web Store / Firefox Add-ons upload (excludes `.user.js`, `CHROMEWEBSTORE.md`, `.git/`, and dev files).
