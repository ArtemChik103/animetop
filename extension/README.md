# AnimeTop — Honest CQI Overlay (Chrome / Edge / Brave MV3 Extension)

Lightweight Manifest V3 browser extension that shows **Honest CQI**, `Δ vs MAL`, global archive rank, `HIDDEN GEM` / `DONGHUA` badges, and a direct link to the full audit card right on:

- `https://myanimelist.net/anime/*`
- `https://shikimori.one/animes/*` / `https://shikimori.me/animes/*`
- `https://anilist.co/anime/*` & `/manga/*` (including SPA navigation)
- `https://mangadex.org/title/*` (Reading Edition overlay + `+ Reading List` quick-add)
- `https://bangumi.tv/subject/*`, `https://anidb.net/anime/*`, `https://filmarks.com/*`

Data comes from the static, zero-tracking GitHub Pages API:
`https://artemchik103.github.io/animetop/api/v1/lookup.json` (cached locally for 12 hours).

## Install (Unpacked)

1. Open `chrome://extensions` (or `edge://extensions` / `brave://extensions`).
2. Enable **Developer mode**.
3. Click **Load unpacked** and select this `extension/` folder.
4. Visit any anime page from the AnimeTop catalog (e.g., *Legend of the Galactic Heroes* or *Steins;Gate*).

## Privacy

- Requests only the AnimeTop static JSON API (`lookup.json` & `anilist-lookup.json`).
- Zero telemetry, zero cookies, zero accounts, zero `<all_urls>` permissions.
