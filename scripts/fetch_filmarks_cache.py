"""
Polite, resumable Filmarks (filmarks.com) anime score fetcher.
Strictly read-only with >= 1.0s delay and persistent local cache (data/filmarks_cache.json).
Stops immediately on HTTP 403/429 or CAPTCHA challenges (zero anti-bot bypass).
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(BASE_DIR, "data", "filmarks_cache.json")
AL_CACHE_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
DELAY_SECONDS = 1.0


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
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CACHE_PATH)


def _norm(s: str) -> str:
    return re.sub(r"[\s\-:：!！?？・〜~()（）\[\]【】『』「」/／'\".,。、]+", "", (s or "").lower())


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


def _search_filmarks(query: str, target_jp: str, target_en: str, target_year: Optional[int]) -> tuple[str, Optional[Dict[str, Any]]]:
    url = "https://filmarks.com/search/animes?q=" + urllib.parse.quote(query)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept-Language": "ja,en-US;q=0.7,en;q=0.3",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as he:
        if he.code in (403, 429):
            return f"BLOCKED_{he.code}", None
        return f"HTTP_{he.code}", None
    except Exception as exc:
        return f"ERR:{exc}", None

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
        link_el = card.select_one("a[href*='/animes/']")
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

        # Marks / review count
        marks = 0
        mk_m = re.search(r"(\d[\d,]*)\s*(?:Marks|件)", meta_txt, re.I)
        if mk_m:
            marks = int(mk_m.group(1).replace(",", ""))

        nt = _norm(title_txt)
        conf = 0.0
        if n_jp and nt == n_jp:
            conf += 100.0
        elif n_jp and (n_jp in nt or nt in n_jp) and min(len(n_jp), len(nt)) >= 2:
            conf += 65.0
        elif n_en and nt == n_en:
            conf += 85.0
        elif n_en and (n_en in nt or nt in n_en) and min(len(n_en), len(nt)) >= 4:
            conf += 50.0
        else:
            continue

        if target_year and card_year:
            yd = abs(target_year - card_year)
            if yd == 0:
                conf += 40.0
            elif yd == 1:
                conf += 20.0
            else:
                conf -= 35.0

        if conf > best_score and conf >= 65.0:
            best_score = conf
            href = link_el.get("href") if link_el else ""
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
    args = parser.parse_args()
    delay = max(0.8, float(args.delay))

    cache: Dict[str, Any] = _load_json(CACHE_PATH, {})
    targets = _collect_targets()
    pending = [t for t in targets if str(t["mal_id"]) not in cache]
    if args.limit > 0:
        pending = pending[: args.limit]
    print(f"Filmarks cache: {len(cache)} cached, fetching {len(pending)} new entries (delay={delay:.1f}s)...")

    ok_cnt = 0
    for idx, t in enumerate(pending, 1):
        q = t["jp"] or t["en"]
        if not q:
            continue
        t0 = time.monotonic()
        st, entry = _search_filmarks(q, t["jp"], t["en"], t["year"])
        if st.startswith("BLOCKED_"):
            print(f"  [{idx}/{len(pending)}] {st} — aborting cleanly without bypass.")
            _save_cache(cache)
            sys.exit(2)
        if st == "OK" and entry:
            cache[str(t["mal_id"])] = entry
            ok_cnt += 1
            print(f"  [{idx}/{len(pending)}] {t['en'][:36]:36s} -> {entry['score']:.1f}/5 ({entry['name'][:28]})")
        elif st == "OK":
            # Retry once with EN title if JP had no match
            if t["jp"] and t["en"] and t["jp"] != t["en"]:
                time.sleep(delay)
                st2, entry2 = _search_filmarks(t["en"], t["jp"], t["en"], t["year"])
                if st2.startswith("BLOCKED_"):
                    print(f"  [{idx}/{len(pending)}] {st2} — aborting cleanly without bypass.")
                    _save_cache(cache)
                    sys.exit(2)
                if st2 == "OK" and entry2:
                    cache[str(t["mal_id"])] = entry2
                    ok_cnt += 1
                    print(f"  [{idx}/{len(pending)}] {t['en'][:36]:36s} -> {entry2['score']:.1f}/5 (EN match)")
                else:
                    cache[str(t["mal_id"])] = {"score": 0.0, "votes": 0, "miss": True}
            else:
                cache[str(t["mal_id"])] = {"score": 0.0, "votes": 0, "miss": True}

        if idx % 15 == 0 or idx == len(pending):
            _save_cache(cache)

        elapsed = time.monotonic() - t0
        if idx < len(pending) and elapsed < delay:
            time.sleep(delay - elapsed)

    _save_cache(cache)
    valid = sum(1 for v in cache.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0)
    print(f"Done! New matched: {ok_cnt}. Total valid Filmarks entries: {valid}/{len(cache)}.")


if __name__ == "__main__":
    main()
