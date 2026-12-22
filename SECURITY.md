# Security Policy

## Supported Versions

Only the latest release on `master` (currently `v1.8.x`) receives security fixes and data refreshes.

## Threat Model

AnimeTop is a **static site and local-first browser extension**:
- No user accounts, passwords, or backend databases.
- Watchlists, bookmarks, language preferences, and quiz streaks live strictly in browser `localStorage`.
- All API v1 endpoints are read-only static JSON files served via GitHub Pages.
- Browser extensions (`extension/`, `extension_firefox/`) request only host permissions for supported anime databases and the GitHub Pages JSON API.

## Reporting a Vulnerability

Please report security issues privately via **GitHub Security Advisories** on `ArtemChik103/animetop` (or open a non-exploitative issue asking for a private channel if advisories are unavailable).

Do **not** post live API keys, `.env` files, or exploit payloads in public issues.
