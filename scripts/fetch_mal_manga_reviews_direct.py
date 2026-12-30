"""
Polite, resumable direct fetcher for public MyAnimeList MANGA/LN/Manhwa/Manhua reviews.

Reuses the exact verified HTML parser, honest User-Agent, and stop-on-403/429/challenge
safeguards from scripts/fetch_mal_reviews_direct.py (zero anti-bot bypass).

Targets all Reading Edition titles in public/data/reading_catalog.json that have a mal_id
(manga, light_novel, manhwa, manhua, web_novel). Records [] for verified 0-review titles.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from typing import Any, Dict, List, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

from fetch_mal_reviews_direct import (  # noqa: E402
    MIN_DELAY_SECONDS,
    USER_AGENT,
    _sleep_polite,
    parse_mal_reviews_html,
)

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if os.path.exists(path + ".gz"):
        with gzip.open(path + ".gz", "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _save_cache(path: str, out: Dict[str, List[Dict[str, Any]]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def _select_targets(
    out: Dict[str, List[Dict[str, Any]]],
    *,
    limit: int,
    refresh: bool,
    only_missing_reviews: bool,
) -> List[Tuple[str, int, str, str]]:
    items: List[Dict[str, Any]] = _load_json(READING_PATH, [])
    al_p = os.path.join(BASE_DIR, "data", "reading_reviews_anilist.json")
    al_rev: Dict[str, Any] = {}
    if os.path.exists(al_p):
        al_rev = _load_json(al_p, {})
    elif os.path.exists(al_p + ".gz"):
        import gzip

        with gzip.open(al_p + ".gz", "rt", encoding="utf-8") as gf:
            al_rev = json.load(gf)
    targets: List[Tuple[str, int, str, str, float]] = []
    for x in items:
        rid = str(x.get("id") or "")
        mid_raw = x.get("mal_id")
        if not rid or not mid_raw or not str(mid_raw).isdigit():
            continue
        if not refresh and rid in out:
            continue
        if only_missing_reviews and (al_rev.get(rid) or []):
            continue
        cqi = float(x.get("cqi_rank") or x.get("cqi") or 0.0)
        targets.append((rid, int(mid_raw), str(x.get("en") or rid), str(x.get("reading_category") or ""), cqi))
    # Prioritize missing-review titles and highest-ranked works first
    targets.sort(key=lambda t: (bool(al_rev.get(t[0])), -t[4], t[1]))
    trimmed = targets[:limit] if limit > 0 else targets
    return [(rid, mid, en, cat) for rid, mid, en, cat, _cqi in trimmed]


def fetch_manga_reviews(
    session: Any,
    mal_id: int,
    *,
    pages: int = 1,
    sort: str = "suggested",
    preliminary: str = "on",
    delay: float = 1.0,
    jitter: float = 0.35,
    max_text_chars: int = 1200,
    timeout: int = 25,
) -> Tuple[List[Dict[str, Any]], str]:
    import requests as _requests

    collected: List[Dict[str, Any]] = []
    seen_keys: set[Tuple[str, str, str]] = set()
    for page in range(1, max(1, pages) + 1):
        if page > 1:
            _sleep_polite(delay, jitter)
        url = (
            f"https://myanimelist.net/manga/{mal_id}/_/reviews"
            f"?sort={sort}&preliminary={preliminary}&spoiler=off&p={page}"
        )
        try:
            resp = session.get(url, timeout=timeout)
        except _requests.RequestException as exc:
            print(f"  manga mal_id={mal_id} p={page} network error ({exc})", flush=True)
            return collected, "error"
        if resp.status_code in (403, 429, 503):
            print(f"  HTTP {resp.status_code} at manga mal_id={mal_id} p={page} — stopping politely.", flush=True)
            return collected, "stop_blocked"
        if resp.status_code == 404:
            return collected, "not_found"
        if resp.status_code != 200:
            return collected, "error"
        rows, has_next, is_challenge = parse_mal_reviews_html(
            resp.text, max_text_chars=max_text_chars, sort=sort
        )
        if is_challenge:
            print(f"  Challenge marker at manga mal_id={mal_id} p={page} — stopping politely.", flush=True)
            return collected, "stop_challenge"
        for rev in rows:
            rev["media"] = "manga"
            key = (
                str(rev.get("username") or "").strip().lower(),
                str(rev.get("date") or ""),
                str(rev.get("text") or "")[:40].lower(),
            )
            if key not in seen_keys:
                seen_keys.add(key)
                collected.append(rev)
        if not has_next or not rows:
            break
    return collected, "ok"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Polite direct fetcher for public MAL manga/LN/manhwa reviews.")
    parser.add_argument("--limit", type=int, default=0, help="0 = all uncached Reading titles with mal_id")
    parser.add_argument("--pages", type=int, default=1)
    parser.add_argument("--sort", choices=("suggested", "newest", "oldest"), default="suggested")
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--jitter", type=float, default=0.35)
    parser.add_argument("--save-every", type=int, default=25)
    parser.add_argument("--only-missing", action="store_true", help="Skip titles that already have AniList reviews")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--output", type=str, default=OUT_PATH)
    args = parser.parse_args()

    out_path = os.path.abspath(args.output)
    out: Dict[str, List[Dict[str, Any]]] = _load_json(out_path, {})
    targets = _select_targets(out, limit=args.limit, refresh=args.refresh, only_missing_reviews=args.only_missing)
    safe_delay = max(MIN_DELAY_SECONDS, float(args.delay))
    safe_jitter = max(0.0, float(args.jitter))
    print(
        f"Direct MAL manga reviews: {len(out)} cached, targeting {len(targets)} Reading titles "
        f"(sort={args.sort}, delay={safe_delay:.2f}+{safe_jitter:.2f}s)...",
        flush=True,
    )
    if not targets:
        print("Nothing pending.", flush=True)
        return

    import requests as _requests

    session = _requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        }
    )

    ok = 0
    err_streak = 0
    with_revs = 0
    total_revs = 0
    stopped_early = False
    started = time.monotonic()

    try:
        for idx, (rid, mid, en, cat) in enumerate(targets, 1):
            rows, status = fetch_manga_reviews(
                session,
                mid,
                pages=args.pages,
                sort=args.sort,
                delay=safe_delay,
                jitter=safe_jitter,
            )
            if status in ("stop_blocked", "stop_challenge"):
                stopped_early = True
                break
            if status == "not_found":
                out[rid] = []
                ok += 1
                err_streak = 0
            elif status == "ok":
                out[rid] = rows
                ok += 1
                err_streak = 0
                if rows:
                    with_revs += 1
                    total_revs += len(rows)
                if idx <= 15 or idx % 25 == 0 or idx == len(targets):
                    elapsed = time.monotonic() - started
                    rate = idx / elapsed if elapsed > 0 else 0.0
                    eta_m = ((len(targets) - idx) / rate / 60.0) if rate > 0 else 0.0
                    print(
                        f"  [{idx}/{len(targets)}] {en[:36]:36s} ({cat:11s}, mid={mid}): "
                        f"+{len(rows)} | total_revs=+{total_revs} | eta={eta_m:.1f}m",
                        flush=True,
                    )
            else:
                err_streak += 1
                if err_streak >= 10:
                    print("  10 consecutive errors — stopping politely.", flush=True)
                    stopped_early = True
                    break
            if ok > 0 and ok % max(1, int(args.save_every)) == 0:
                _save_cache(out_path, out)
            if idx < len(targets):
                _sleep_polite(safe_delay, safe_jitter)
    finally:
        if ok > 0:
            _save_cache(out_path, out)

    state = "STOPPED EARLY" if stopped_early else "Done"
    print(
        f"{state}: checked {ok}/{len(targets)}, {with_revs} had reviews (+{total_revs} MAL manga reviews) "
        f"-> {os.path.relpath(out_path, BASE_DIR)} (total keys={len(out)})",
        flush=True,
    )
    if stopped_early:
        sys.exit(2)


if __name__ == "__main__":
    main()
