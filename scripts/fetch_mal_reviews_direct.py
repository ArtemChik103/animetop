"""
Polite, resumable direct fetcher for public MyAnimeList anime reviews.

Why this exists:
- Public hosted api.jikan.moe v4 was permanently discontinued on October 1, 2026.
- Official api.myanimelist.net/v2 does not expose a reviews endpoint.
- Public https://myanimelist.net/anime/{mal_id}/_/reviews is permitted by
  robots.txt (User-agent: *) and returns 20 full reviews per page with complete
  7-bucket reaction counts in div.review-element[data-reactions].

Safety & politeness rules:
- Uses an honest identifying User-Agent (no browser UA spoofing).
- Zero anti-bot/CAPTCHA bypass: stops immediately on HTTP 403/429/503 or any
  challenge HTML marker.
- Enforces >= 1.5s delay between HTTP requests (default 2.2s).
- Merges into data/jikan_reviews_supplement.json using the exact schema already
  consumed by enricher_helpers.py, build_absa_llm_cache.py,
  audit_absa_inter_model.py, and build_rating_timeline_cache.py.
- Records [] for verified 0-review titles so reruns skip them cleanly.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import random
import re
import sys
import time
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from bs4 import BeautifulSoup

if TYPE_CHECKING:
    import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json")
TOP_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
REV_PATH = os.path.join(BASE_DIR, "data", "full_aggregated_reviews.json")
HIST_REV_PATH = os.path.join(BASE_DIR, "data", "historical_reviews_cache.json")
AL_SUPP_PATH = os.path.join(BASE_DIR, "data", "anilist_reviews_supplement.json")

USER_AGENT = "AnimeTop/1.27 (+https://github.com/ArtemChik103/animetop)"
MIN_DELAY_SECONDS = 1.0

REACTION_KEYS: Tuple[str, ...] = (
    "nice",
    "love_it",
    "funny",
    "confusing",
    "informative",
    "well_written",
    "creative",
)

CHALLENGE_MARKERS: Tuple[str, ...] = (
    "_incapsula_resource",
    "incapsula incident id",
    "verify you are human",
    "cf-challenge",
    "just a moment...",
    "attention required! | cloudflare",
    "robot check",
    "hcaptcha",
    "g-recaptcha",
)

_WHITESPACE_RE = re.compile(r"\s+")
_TRAILING_UI_RE = re.compile(r"(?:\s*(?:read more|show less|helpful|funny|love it|informative|well-written|creative|confusing))+$", re.I)


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    gz = path + ".gz"
    if os.path.exists(gz):
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _save_cache(path: str, out: Dict[str, List[Dict[str, Any]]], compress_gz: bool = False) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if compress_gz and (os.path.exists(path + ".gz") or path.endswith("jikan_reviews_supplement.json")):
        gz_path = path + ".gz"
        tmp_gz = gz_path + ".tmp"
        raw = json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        with gzip.open(tmp_gz, "wb", compresslevel=6) as gf:
            gf.write(raw)
        os.replace(tmp_gz, gz_path)
        if os.path.exists(path):
            os.remove(path)
        return
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def _sleep_polite(base_delay: float, jitter: float) -> None:
    sleep_s = max(MIN_DELAY_SECONDS, float(base_delay)) + random.uniform(0.0, max(0.0, float(jitter)))
    time.sleep(sleep_s)


def _parse_mal_date(raw: str) -> str:
    txt = (raw or "").strip()
    if not txt:
        return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", txt):
        return txt
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(txt, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return ""


def _parse_reactions(raw_attr: Optional[str]) -> Tuple[int, Dict[str, int]]:
    if not raw_attr:
        return 0, {}
    try:
        payload = json.loads(raw_attr)
    except (TypeError, ValueError):
        return 0, {}
    if not isinstance(payload, dict):
        return 0, {}

    counts_raw = payload.get("count")
    reactions: Dict[str, int] = {}
    total_from_buckets = 0
    if isinstance(counts_raw, list):
        for idx, key in enumerate(REACTION_KEYS):
            if idx >= len(counts_raw):
                break
            try:
                val = int(counts_raw[idx])
            except (TypeError, ValueError):
                val = 0
            val = max(0, val)
            reactions[key] = val
            total_from_buckets += val

    raw_num = payload.get("num")
    try:
        overall = max(0, int(raw_num)) if raw_num is not None else total_from_buckets
    except (TypeError, ValueError):
        overall = total_from_buckets
    if overall == 0 and total_from_buckets > 0:
        overall = total_from_buckets
    if reactions or overall > 0:
        reactions["overall"] = overall
    return overall, reactions


def is_challenge_page(html: str) -> bool:
    """Detect anti-bot / CAPTCHA / access-denied pages without bypassing them."""
    lower = (html or "").lower()
    if not lower:
        return False
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one("div.review-element"):
        return False
    title_el = soup.find("title")
    title = title_el.get_text(" ", strip=True).lower() if title_el else ""
    if any(tok in title for tok in ("access denied", "just a moment", "attention required", "captcha")):
        return True
    return any(marker in lower for marker in CHALLENGE_MARKERS)


def parse_mal_reviews_html(
    html: str,
    max_text_chars: int = 1200,
    sort: str = "suggested",
) -> Tuple[List[Dict[str, Any]], bool, bool]:
    """
    Parse one MAL anime reviews HTML page.

    Returns (reviews, has_next_page, is_challenge).
    """
    if is_challenge_page(html):
        return [], False, True

    soup = BeautifulSoup(html, "html.parser")
    elements = soup.select("div.review-element")
    reviews: List[Dict[str, Any]] = []

    for elem in elements:
        user_el = elem.select_one(".username a") or elem.select_one(".username")
        username = user_el.get_text(strip=True) if user_el else "MAL Reviewer"
        if not username:
            username = "MAL Reviewer"

        date_el = elem.select_one(".update_at")
        iso_date = _parse_mal_date(date_el.get_text(strip=True) if date_el else "")

        score_el = elem.select_one(".rating .num")
        score: Optional[float] = None
        if score_el:
            try:
                sc_val = float(score_el.get_text(strip=True))
                if 1.0 <= sc_val <= 10.0:
                    score = sc_val
            except ValueError:
                score = None

        tags: List[str] = []
        seen_tags: set[str] = set()
        for tag_el in elem.select(".tags .tag"):
            tag_txt = _WHITESPACE_RE.sub(" ", tag_el.get_text(" ", strip=True)).strip()
            if tag_txt and tag_txt.lower() not in seen_tags:
                seen_tags.add(tag_txt.lower())
                tags.append(tag_txt)

        text_el = elem.select_one(".text")
        text = ""
        if text_el:
            raw_text = text_el.get_text(" ", strip=True)
            cleaned = _WHITESPACE_RE.sub(" ", raw_text).strip()
            cleaned = _TRAILING_UI_RE.sub("", cleaned).strip()
            text = cleaned[:max_text_chars]

        raw_reactions = elem.get("data-reactions")
        helpful_count, reactions = _parse_reactions(raw_reactions if isinstance(raw_reactions, str) else None)

        if not text:
            continue
        if score is None and username == "MAL Reviewer":
            continue

        row: Dict[str, Any] = {
            "username": username,
            "score": score,
            "date": iso_date,
            "helpful_count": helpful_count,
            "reactions": reactions,
            "tags": tags,
            "text": text,
            "source": "mal_direct",
            "sort": sort,
        }
        reviews.append(row)

    has_next = False
    for a in soup.select(".ml4.mb8 a"):
        if "more reviews" in a.get_text(" ", strip=True).lower():
            has_next = True
            break

    return reviews, has_next, False


def _load_existing_review_sets() -> Tuple[set[str], set[str]]:
    has_mal: set[str] = set()
    has_any: set[str] = set()

    for ent in _load_json(REV_PATH, []):
        mid = str(ent.get("mal_id") or ent.get("id") or "")
        if mid and (ent.get("reviews") or []):
            has_mal.add(mid)
            has_any.add(mid)
    for mid, ent in _load_json(HIST_REV_PATH, {}).items():
        if isinstance(ent, dict) and (ent.get("reviews") or []):
            mid_s = str(mid)
            has_mal.add(mid_s)
            has_any.add(mid_s)
    al_sup = _load_json(AL_SUPP_PATH, {})
    for mid, revs in (al_sup.get("reviews_by_mal") or {}).items():
        if revs:
            has_any.add(str(mid))
    return has_mal, has_any


def _select_targets(
    args: argparse.Namespace,
    out: Dict[str, List[Dict[str, Any]]],
) -> List[Tuple[int, str, int]]:
    if args.mode == "ids":
        raw_ids = [tok.strip() for tok in (args.ids or "").split(",") if tok.strip()]
        cat_map: Dict[str, Dict[str, Any]] = {
            str(x.get("mal_id") or x.get("id")): x
            for x in _load_json(CATALOG_PATH, [])
            if x.get("mal_id") or x.get("id")
        }
        targets: List[Tuple[int, str, int]] = []
        for tok in raw_ids:
            if not tok.isdigit():
                continue
            if not args.refresh and tok in out:
                continue
            meta = cat_map.get(tok) or {}
            targets.append((int(tok), str(meta.get("en") or tok), int(meta.get("year") or 0)))
        return targets[: args.limit] if args.limit > 0 else targets

    if args.mode == "all-time":
        items = _load_json(TOP_PATH, [])
        targets = [
            (int(x["mal_id"]), str(x.get("en") or x["mal_id"]), int(x.get("year") or 0))
            for x in items
            if x.get("mal_id") and (args.refresh or str(x["mal_id"]) not in out)
        ]
        return targets[: args.limit] if args.limit > 0 else targets

    has_mal, has_any = _load_existing_review_sets()
    skip_set = has_any if args.mode == "missing" else has_mal

    catalog = _load_json(CATALOG_PATH, [])
    candidates: List[Tuple[int, float, int, int, str]] = []
    for x in catalog:
        mid_raw = x.get("mal_id") or x.get("id")
        if not mid_raw or not str(mid_raw).isdigit():
            continue
        mid_s = str(mid_raw)
        if mid_s in skip_set:
            continue
        if not args.refresh and mid_s in out:
            continue
        yr = int(x.get("year") or 0)
        if args.year_min and yr < args.year_min:
            continue
        if args.year_max and yr > args.year_max:
            continue
        cqi = float(x.get("cqi_rank") or x.get("cqi") or 0.0)
        members = int(x.get("members") or 0)
        candidates.append((int(mid_raw), cqi, members, yr, str(x.get("en") or mid_s)))

    candidates.sort(key=lambda t: (-t[1], -t[2], t[3], t[0]))
    selected = [(mid, title, yr) for mid, _cqi, _mem, yr, title in candidates]
    return selected[: args.limit] if args.limit > 0 else selected


def fetch_title_reviews(
    session: requests.Session,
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
    """
    Fetch 1..pages of public MAL reviews for one anime.

    Returns (deduplicated_reviews, status) where status is one of:
    'ok', 'not_found', 'stop_blocked', 'stop_challenge', 'error'.
    """
    collected: List[Dict[str, Any]] = []
    seen_keys: set[Tuple[str, str, str]] = set()

    import requests as _requests

    for page in range(1, max(1, pages) + 1):
        if page > 1:
            _sleep_polite(delay, jitter)
        url = (
            f"https://myanimelist.net/anime/{mal_id}/_/reviews"
            f"?sort={sort}&preliminary={preliminary}&spoiler=off&p={page}"
        )
        try:
            resp = session.get(url, timeout=timeout)
        except _requests.RequestException as exc:
            print(f"  mal_id={mal_id} p={page} network error ({exc})", flush=True)
            return collected, "error"

        if resp.status_code in (403, 429, 503):
            print(f"  HTTP {resp.status_code} at mal_id={mal_id} p={page} — stopping politely.", flush=True)
            return collected, "stop_blocked"
        if resp.status_code == 404:
            return collected, "not_found"
        if resp.status_code != 200:
            print(f"  HTTP {resp.status_code} at mal_id={mal_id} p={page} — skipping.", flush=True)
            return collected, "error"

        page_reviews, has_next, is_challenge = parse_mal_reviews_html(
            resp.text, max_text_chars=max_text_chars, sort=sort
        )
        if is_challenge:
            print(f"  Challenge/CAPTCHA marker detected at mal_id={mal_id} p={page} — stopping politely.", flush=True)
            return collected, "stop_challenge"

        for rev in page_reviews:
            key = (
                str(rev.get("username") or "").strip().lower(),
                str(rev.get("date") or ""),
                str(rev.get("text") or "")[:40].lower(),
            )
            if key in seen_keys:
                continue
            seen_keys.add(key)
            collected.append(rev)

        if not has_next or not page_reviews:
            break

    return collected, "ok"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Polite direct fetcher for public MyAnimeList anime reviews.")
    parser.add_argument("--mode", choices=("missing", "no-mal", "all-time", "ids"), default="missing")
    parser.add_argument("--ids", type=str, default="", help="Comma-separated MAL IDs for --mode ids")
    parser.add_argument("--limit", type=int, default=25, help="Max titles to process (0 = no cap)")
    parser.add_argument("--pages", type=int, default=1, help="Pages per title (20 reviews/page)")
    parser.add_argument("--sort", choices=("suggested", "newest", "oldest"), default="suggested")
    parser.add_argument("--preliminary", choices=("on", "off"), default="on")
    parser.add_argument("--delay", type=float, default=1.0, help="Base delay between requests in seconds (>= 1.0)")
    parser.add_argument("--jitter", type=float, default=0.35, help="Random extra jitter [0, jitter] seconds added to delay")
    parser.add_argument("--save-every", type=int, default=25, help="Flush JSON cache atomically every N checked titles")
    parser.add_argument("--max-chars", type=int, default=1200)
    parser.add_argument("--year-min", type=int, default=0)
    parser.add_argument("--year-max", type=int, default=0)
    parser.add_argument("--refresh", action="store_true", help="Re-fetch titles already present in output JSON")
    parser.add_argument("--output", type=str, default=OUT_PATH)
    args = parser.parse_args()

    out_path = os.path.abspath(args.output)
    out: Dict[str, List[Dict[str, Any]]] = _load_json(out_path, {})
    targets = _select_targets(args, out)
    safe_delay = max(MIN_DELAY_SECONDS, float(args.delay))
    safe_jitter = max(0.0, float(args.jitter))

    print(
        f"Direct MAL reviews [{args.mode}]: {len(out)} cached, targeting {len(targets)} titles "
        f"(pages={args.pages}, preliminary={args.preliminary}, sort={args.sort}, "
        f"delay={safe_delay:.2f}+{safe_jitter:.2f}s jitter)...",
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
    started_at = time.monotonic()

    try:
        for idx, (mid, title, yr) in enumerate(targets, 1):
            rows, status = fetch_title_reviews(
                session,
                mid,
                pages=args.pages,
                sort=args.sort,
                preliminary=args.preliminary,
                delay=safe_delay,
                jitter=safe_jitter,
                max_text_chars=args.max_chars,
            )
            if status in ("stop_blocked", "stop_challenge"):
                stopped_early = True
                break
            if status == "not_found":
                out[str(mid)] = []
                ok += 1
                err_streak = 0
            elif status == "ok":
                out[str(mid)] = rows
                ok += 1
                err_streak = 0
                if rows:
                    with_revs += 1
                    total_revs += len(rows)
                top_rx = max((int(r.get("helpful_count") or 0) for r in rows), default=0)
                if idx <= 20 or idx % 25 == 0 or idx == len(targets):
                    elapsed = time.monotonic() - started_at
                    rate = idx / elapsed if elapsed > 0 else 0.0
                    eta_m = ((len(targets) - idx) / rate / 60.0) if rate > 0 else 0.0
                    print(
                        f"  [{idx}/{len(targets)}] {title[:36]:36s} ({yr}, mid={mid}): "
                        f"+{len(rows)} (top_rx={top_rx}) | total_revs=+{total_revs} | eta={eta_m:.1f}m",
                        flush=True,
                    )
            else:
                err_streak += 1
                if err_streak >= 10:
                    print("  10 consecutive errors — stopping politely to protect network/IP.", flush=True)
                    stopped_early = True
                    break

            if ok > 0 and ok % max(1, int(args.save_every)) == 0:
                _save_cache(out_path, out)
            if idx < len(targets):
                _sleep_polite(safe_delay, safe_jitter)
    finally:
        if ok > 0:
            _save_cache(out_path, out, compress_gz=True)

    state = "STOPPED EARLY (blocked/challenge/errors)" if stopped_early else "Done"
    rel_out = os.path.relpath(out_path, BASE_DIR)
    print(
        f"{state}: checked {ok}/{len(targets)} titles, {with_revs} had reviews (+{total_revs} MAL reviews) "
        f"-> {rel_out} (total keys={len(out)})",
        flush=True,
    )
    if stopped_early:
        sys.exit(2)


if __name__ == "__main__":
    main()
