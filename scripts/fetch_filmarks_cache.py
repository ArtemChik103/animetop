"""
Polite, resumable Filmarks (filmarks.com) anime score fetcher.
Strictly read-only with >= 1.0s delay and persistent local cache (data/filmarks_cache.json).
Stops immediately on HTTP 403/429 or CAPTCHA challenges (zero anti-bot bypass).
"""

from __future__ import annotations

import argparse
import glob
import html as _html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(BASE_DIR, "data", "filmarks_cache.json")
AL_CACHE_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
DELAY_SECONDS = 1.0
_HEADERS = {
    "User-Agent": "AnimeTop/1.3 (+https://github.com/animetop)",
    "Accept-Language": "ja,en-US;q=0.7,en;q=0.3",
}
_SESSION = requests.Session()
_SESSION.headers.update(_HEADERS)
_LAST_REQ_TS = 0.0


def _polite_wait(delay: float) -> None:
    """Enforces at least `delay` seconds between consecutive request starts (never double-sleeps)."""
    global _LAST_REQ_TS
    if _LAST_REQ_TS > 0.0:
        rem = delay - (time.monotonic() - _LAST_REQ_TS)
        if rem > 0.0:
            time.sleep(rem)
    _LAST_REQ_TS = time.monotonic()


def _http_get_text(url: str, delay: float = DELAY_SECONDS, timeout: int = 12) -> tuple[str, str]:
    _polite_wait(delay)
    try:
        resp = _SESSION.get(url, timeout=timeout)
    except requests.RequestException as exc:
        return f"ERR:{exc}", ""
    if resp.status_code in (403, 429):
        return f"BLOCKED_{resp.status_code}", ""
    if resp.status_code >= 400:
        return f"HTTP_{resp.status_code}", ""
    resp.encoding = resp.encoding or "utf-8"
    return "OK", resp.text


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def _save_cache(cache: Dict[str, Any]) -> None:
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, CACHE_PATH)


def _norm(s: str) -> str:
    roman_map = {
        "Ⅰ": "i", "Ⅱ": "ii", "Ⅲ": "iii", "Ⅳ": "iv", "Ⅴ": "v",
        "Ⅵ": "vi", "Ⅶ": "vii", "Ⅷ": "viii", "Ⅸ": "ix", "Ⅹ": "x",
    }
    t = unicodedata.normalize("NFKC", s or "")
    out = []
    for ch in t:
        if ch in roman_map:
            out.append(roman_map[ch])
        else:
            out.append(ch)
    return re.sub(r"[\s\-‐‑‒–—―−:：!！?？・〜~()（）\[\]【】『』「」/／'\".,。、×]+", "", "".join(out).lower())


def _collect_targets() -> List[Dict[str, Any]]:
    al_cache = _load_json(AL_CACHE_PATH, {})
    seen: set[str] = set()
    ordered: List[Dict[str, Any]] = []

    paths = [os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")]
    paths += sorted(p for p in glob.glob(os.path.join(BASE_DIR, "public", "data", "collections", "*.json")) if not p.endswith("all_time_top100.json"))

    for p in paths:
        for it in _load_json(p, []):
            mid = str(it.get("mal_id") or it.get("id") or "")
            if not mid.isdigit() or mid in seen:
                continue
            seen.add(mid)
            aid = str(it.get("anilist_id") or it.get("id") or "")
            ae = al_cache.get(aid) or {}
            sy = (ae.get("startDate") or {}).get("year") or it.get("release_year") or it.get("year")
            ordered.append({
                "mal_id": int(mid),
                "en": str(it.get("en") or it.get("title") or ""),
                "jp": str(it.get("jp") or ""),
                "year": int(sy) if (sy and str(sy).isdigit()) else None,
            })
    return ordered


def _fetch_detail_votes(detail_url: str, delay: float = DELAY_SECONDS) -> tuple[str, int]:
    """Extracts exact mark count from Filmarks anime or movie detail page data-mark JSON."""
    if not detail_url or ("filmarks.com/animes/" not in detail_url and "filmarks.com/movies/" not in detail_url):
        return "SKIP", 0
    detail_url = re.sub(r"/vod/?$", "", detail_url.rstrip("/"))
    st, body = _http_get_text(detail_url, delay=delay, timeout=12)
    if st != "OK":
        return st, 0
    if "cf-challenge" in body.lower() or "captcha" in body.lower():
        return "BLOCKED_CAPTCHA", 0
    mid_m = re.search(r"/(?:movies|animes)(?:/\d+)?/(\d+)", detail_url)
    target_id = mid_m.group(1) if mid_m else ""
    fallback_cnt = 0
    for m in re.finditer(r'data-mark="([^"]+)"', body):
        try:
            payload = json.loads(_html.unescape(m.group(1)))
            cnt = int(payload.get("count") or 0)
            if cnt <= 0:
                continue
            item_id = str(
                payload.get("anime_season_id")
                or payload.get("movie_id")
                or payload.get("anime_id")
                or payload.get("id")
                or ""
            )
            if target_id and item_id == target_id:
                return "OK", cnt
            if fallback_cnt == 0:
                fallback_cnt = cnt
        except Exception:
            pass
    return "OK", fallback_cnt


def _search_filmarks(
    query: str,
    target_jp: str,
    target_en: str,
    target_year: Optional[int],
    section: str = "animes",
    delay: float = DELAY_SECONDS,
) -> tuple[str, Optional[Dict[str, Any]]]:
    url = f"https://filmarks.com/search/{section}?q=" + urllib.parse.quote(query)
    st, html = _http_get_text(url, delay=delay, timeout=12)
    if st != "OK":
        return st, None

    if "cf-challenge" in html.lower() or "captcha" in html.lower():
        return "BLOCKED_CAPTCHA", None

    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".p-content-cassette")
    if not cards:
        return "OK", None

    n_jp = _norm(target_jp)
    n_en = _norm(target_en)
    best_score = -1.0
    best_entry: Optional[Dict[str, Any]] = None

    for card in cards[:8]:
        title_el = card.select_one(".p-content-cassette__title")
        rating_el = card.select_one(".c-rating__score")
        link_el = card.select_one("a[href*='/animes/'], a[href*='/movies/']")
        if not title_el or not rating_el:
            continue
        title_txt = title_el.get_text(" ", strip=True)
        rating_txt = rating_el.get_text(strip=True)
        if not re.match(r"^[0-5]\.\d$", rating_txt):
            continue
        score = float(rating_txt)
        if score <= 0.0:
            continue

        # Year extraction
        meta_txt = card.get_text(" ", strip=True)
        yr_m = re.search(r"(19\d\d|20\d\d)年", meta_txt)
        card_year = int(yr_m.group(1)) if yr_m else None

        # Marks / review count (Filmarks renders review counts as e.g. '12,345' near star/mark icon or '件')
        marks = 0
        mk_m = re.search(r"(\d[\d,]*)\s*(?:Marks|Mark|レビュー|件)", meta_txt, re.I)
        if not mk_m:
            mark_el = card.select_one(".p-content-cassette__action--mark .p-content-cassette__action__count, .c-rating__count")
            if mark_el:
                cnt_txt = re.sub(r"[^\d]", "", mark_el.get_text(strip=True))
                if cnt_txt:
                    marks = int(cnt_txt)
        else:
            marks = int(mk_m.group(1).replace(",", ""))

        nt = _norm(title_txt)
        conf = 0.0
        if n_jp and nt == n_jp:
            conf += 100.0
        elif n_jp and (n_jp in nt or nt in n_jp) and min(len(n_jp), len(nt)) >= 4:
            conf += 55.0
        elif n_en and nt == n_en:
            conf += 85.0
        elif n_en and (n_en in nt or nt in n_en) and min(len(n_en), len(nt)) >= 6:
            conf += 45.0
        else:
            continue

        # Penalize movie/season mismatches strictly
        t_en_low = (target_en or "").lower()
        is_target_movie = ("movie" in t_en_low or "film" in t_en_low)
        if is_target_movie and card_year and target_year and card_year < target_year:
            conf -= 45.0

        if target_year and card_year:
            yd = abs(target_year - card_year)
            if yd == 0:
                conf += 40.0
            elif yd == 1:
                conf += 10.0
            else:
                conf -= 55.0
        elif target_year and not card_year:
            # Allow exact JP match on classic OVAs/series without explicit year in card text
            conf -= 5.0 if (n_jp and nt == n_jp) else 20.0

        if conf > best_score and conf >= 90.0:
            best_score = conf
            raw_href = link_el.get("href") if link_el else ""
            href = re.sub(r"/vod/?$", "", (raw_href if isinstance(raw_href, str) else "").rstrip("/"))
            best_entry = {
                "score": round(score, 2),
                "votes": marks,
                "name": title_txt,
                "year": card_year,
                "url": ("https://filmarks.com" + href) if href.startswith("/") else href,
                "match_conf": round(conf, 1),
            }

    return "OK", best_entry


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="Max new queries (0 = all missing)")
    parser.add_argument("--delay", type=float, default=DELAY_SECONDS)
    parser.add_argument("--year-min", type=int, default=0, help="Optional inclusive min release year filter")
    parser.add_argument("--year-max", type=int, default=0, help="Optional inclusive max release year filter")
    parser.add_argument("--backfill-votes", action="store_true", help="Fetch exact data-mark vote counts for cached URLs with votes=0")
    parser.add_argument("--retry-misses", action="store_true", help="Retry cached misses across /search/movies and /search/animes")
    args = parser.parse_args()
    delay = max(1.0, float(args.delay))

    cache: Dict[str, Any] = _load_json(CACHE_PATH, {})
    if args.backfill_votes:
        targets_bf = [
            (mid, ent)
            for mid, ent in cache.items()
            if isinstance(ent, dict)
            and float(ent.get("score") or 0) > 0
            and int(ent.get("votes") or 0) == 0
            and ent.get("url")
        ]
        if args.limit > 0:
            targets_bf = targets_bf[: args.limit]
        print(f"Backfilling Filmarks votes for {len(targets_bf)} cached entries (delay={delay:.1f}s)...")
        updated = 0
        for idx, (mid, ent) in enumerate(targets_bf, 1):
            t0 = time.monotonic()
            st, votes = _fetch_detail_votes(str(ent["url"]))
            if st.startswith("BLOCKED_"):
                print(f"  [{idx}/{len(targets_bf)}] {st} — aborting cleanly without bypass.")
                _save_cache(cache)
                sys.exit(2)
            if st == "OK" and votes > 0:
                ent["votes"] = votes
                updated += 1
                if idx <= 10 or idx % 20 == 0 or idx == len(targets_bf):
                    print(f"  [{idx}/{len(targets_bf)}] {mid:>6s} {str(ent.get('name', ''))[:28]:28s} -> {votes:,} votes")
            if idx % 15 == 0 or idx == len(targets_bf):
                _save_cache(cache)
            elapsed = time.monotonic() - t0
            if idx < len(targets_bf) and elapsed < delay:
                time.sleep(delay - elapsed)
        _save_cache(cache)
        print(f"Done! Backfilled votes for {updated}/{len(targets_bf)} Filmarks entries.")
        return

    targets = _collect_targets()
    if args.retry_misses:
        al_cache_local = _load_json(AL_CACHE_PATH, {})
        # Build quick format map from collection JSONs
        fmt_map: Dict[int, str] = {}
        for cp in sorted(glob.glob(os.path.join(BASE_DIR, "public", "data", "collections", "*.json"))):
            for it in (_load_json(cp, []) or []):
                mid = it.get("mal_id") or it.get("id")
                aid = str(it.get("anilist_id") or it.get("id") or "")
                if mid and str(mid).isdigit():
                    af = str((al_cache_local.get(aid) or {}).get("format") or it.get("category") or "").upper()
                    if af:
                        fmt_map[int(mid)] = af
        pending = []
        for t in targets:
            c_ent = cache.get(str(t["mal_id"]))
            if isinstance(c_ent, dict) and c_ent.get("miss"):
                t["format"] = fmt_map.get(t["mal_id"], "")
                pending.append(t)
        # Prioritize MOVIE entries first (highest recovery yield on /search/movies)
        pending.sort(key=lambda x: (0 if x.get("format") == "MOVIE" else 1))
    else:
        pending = [t for t in targets if str(t["mal_id"]) not in cache]
    if args.year_min or args.year_max:
        pending = [
            t
            for t in pending
            if t.get("year")
            and (not args.year_min or int(t["year"]) >= args.year_min)
            and (not args.year_max or int(t["year"]) <= args.year_max)
        ]
    if args.limit > 0:
        pending = pending[: args.limit]
    print(f"Filmarks cache: {len(cache)} cached, fetching {len(pending)} {'miss retries' if args.retry_misses else 'new entries'} (delay={delay:.1f}s)...")

    known_urls = {
        str(v.get("url") or "").rstrip("/")
        for v in cache.values()
        if isinstance(v, dict) and float(v.get("score") or 0) > 0 and v.get("url")
    }
    ok_cnt = 0
    for idx, t in enumerate(pending, 1):
        q = t["jp"] or t["en"]
        if not q:
            continue
        is_movie = (t.get("format") == "MOVIE") or ("movie" in t["en"].lower() or "film" in t["en"].lower())
        sections = ["movies", "animes"] if is_movie else ["animes", "movies"]
        st, entry = _search_filmarks(q, t["jp"], t["en"], t["year"], section=sections[0], delay=delay)
        if st.startswith("BLOCKED_"):
            print(f"  [{idx}/{len(pending)}] {st} — aborting cleanly without bypass.")
            _save_cache(cache)
            sys.exit(2)
        if st == "OK" and not entry and args.retry_misses and len(sections) > 1:
            st, entry = _search_filmarks(q, t["jp"], t["en"], t["year"], section=sections[1], delay=delay)
            if st.startswith("BLOCKED_"):
                print(f"  [{idx}/{len(pending)}] {st} — aborting cleanly without bypass.")
                _save_cache(cache)
                sys.exit(2)
        if st == "OK" and entry:
            e_url = str(entry.get("url") or "").rstrip("/")
            if int(entry.get("votes") or 0) == 0 and e_url and e_url not in known_urls:
                st_v, det_votes = _fetch_detail_votes(str(entry["url"]), delay=delay)
                if st_v.startswith("BLOCKED_"):
                    print(f"  [{idx}/{len(pending)}] {st_v} — aborting cleanly without bypass.")
                    _save_cache(cache)
                    sys.exit(2)
                if st_v == "OK" and det_votes > 0:
                    entry["votes"] = det_votes
            if e_url:
                known_urls.add(e_url)
            cache[str(t["mal_id"])] = entry
            ok_cnt += 1
            print(f"  [{idx}/{len(pending)}] {t['en'][:36]:36s} -> {entry['score']:.1f}/5 ({entry.get('votes', 0)} marks)")
        elif st == "OK":
            # Retry once with EN title if JP had no match
            if t["jp"] and t["en"] and t["jp"] != t["en"]:
                st2, entry2 = _search_filmarks(t["en"], t["jp"], t["en"], t["year"], section=sections[0], delay=delay)
                if st2.startswith("BLOCKED_"):
                    print(f"  [{idx}/{len(pending)}] {st2} — aborting cleanly without bypass.")
                    _save_cache(cache)
                    sys.exit(2)
                if st2 == "OK" and entry2:
                    e2_url = str(entry2.get("url") or "").rstrip("/")
                    if int(entry2.get("votes") or 0) == 0 and e2_url and e2_url not in known_urls:
                        st_v2, det_votes2 = _fetch_detail_votes(str(entry2["url"]), delay=delay)
                        if st_v2.startswith("BLOCKED_"):
                            print(f"  [{idx}/{len(pending)}] {st_v2} — aborting cleanly without bypass.")
                            _save_cache(cache)
                            sys.exit(2)
                        if st_v2 == "OK" and det_votes2 > 0:
                            entry2["votes"] = det_votes2
                    if e2_url:
                        known_urls.add(e2_url)
                    cache[str(t["mal_id"])] = entry2
                    ok_cnt += 1
                    print(f"  [{idx}/{len(pending)}] {t['en'][:36]:36s} -> {entry2['score']:.1f}/5 ({entry2.get('votes', 0)} marks, EN)")
                else:
                    cache[str(t["mal_id"])] = {"score": 0.0, "votes": 0, "miss": True}
            else:
                cache[str(t["mal_id"])] = {"score": 0.0, "votes": 0, "miss": True}

        if idx % 15 == 0 or idx == len(pending):
            _save_cache(cache)

    _save_cache(cache)
    valid = sum(1 for v in cache.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0)
    print(f"Done! New matched: {ok_cnt}. Total valid Filmarks entries: {valid}/{len(cache)}.")


if __name__ == "__main__":
    main()
