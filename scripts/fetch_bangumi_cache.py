"""Fetch and cache real Bangumi scores and vote counts for all 12 collections via api.bgm.tv."""

import argparse
import concurrent.futures
import datetime
import glob
import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLL_DIR = os.path.join(BASE_DIR, "data", "collections")
AL_CACHE_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
CACHE_PATH = os.path.join(BASE_DIR, "data", "bangumi_cache.json")
BGM_SEARCH_URL = "https://api.bgm.tv/v0/search/subjects?limit=8"

_STRIP_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def _norm(s: str) -> str:
    # Fullwidth ASCII -> ASCII digits/letters + Roman numerals
    roman_map = {
        "Ⅰ": "i", "Ⅱ": "ii", "Ⅲ": "iii", "Ⅳ": "iv", "Ⅴ": "v",
        "Ⅵ": "vi", "Ⅶ": "vii", "Ⅷ": "viii", "Ⅸ": "ix", "Ⅹ": "x",
    }
    out = []
    for ch in s or "":
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        elif ch in roman_map:
            out.append(roman_map[ch])
        else:
            out.append(ch)
    return _STRIP_RE.sub("", "".join(out)).lower()


def _parse_date(date_str: Optional[str]) -> Optional[datetime.date]:
    if not date_str:
        return None
    try:
        return datetime.date.fromisoformat(str(date_str)[:10])
    except Exception:
        return None


def _bgm_query(keyword: str, air_date_range: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    payload: Dict[str, Any] = {
        "keyword": keyword,
        "sort": "heat",
        "filter": {"type": [2]},
    }
    if air_date_range:
        payload["filter"]["air_date"] = air_date_range
    req = urllib.request.Request(
        BGM_SEARCH_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "AnimeTop/1.0 (https://github.com/animetop)",
        },
    )
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                if resp.status == 200:
                    return (json.loads(resp.read().decode("utf-8")).get("data")) or []
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2.0 + attempt * 2.0)
            else:
                return []
        except Exception:
            if attempt == 0:
                time.sleep(0.6)
    return []


def _score_candidate(
    cand: Dict[str, Any],
    en: str,
    jp: str,
    al_date: Optional[datetime.date],
    al_format: str,
) -> float:
    rating = cand.get("rating") or {}
    votes = int(rating.get("total") or 0)
    sc = float(rating.get("score") or 0.0)
    if sc <= 0.0 or votes < 20:
        return -1.0

    c_name = _norm(cand.get("name") or "")
    c_cn = _norm(cand.get("name_cn") or "")
    n_jp = _norm(jp)
    n_en = _norm(en)

    title_sim = 0.0
    if n_jp and (c_name == n_jp or c_cn == n_jp):
        title_sim = 100.0
    elif n_en and (c_name == n_en or c_cn == n_en):
        title_sim = 95.0
    elif n_jp and len(n_jp) >= 3 and (n_jp in c_name or c_name in n_jp):
        ratio = min(len(n_jp), len(c_name)) / max(1, max(len(n_jp), len(c_name)))
        if ratio >= 0.55:
            title_sim = 70.0 * ratio
    elif n_en and len(n_en) >= 4 and (n_en in c_name or n_en in c_cn):
        ratio = min(len(n_en), len(c_name or c_cn)) / max(1, max(len(n_en), len(c_name or c_cn)))
        if ratio >= 0.50:
            title_sim = 60.0 * ratio

    if title_sim == 0.0:
        return -1.0

    c_date = _parse_date(cand.get("date"))
    date_bonus = 0.0
    if al_date and c_date:
        diff_days = abs((c_date - al_date).days)
        if diff_days <= 14:
            date_bonus = 60.0
        elif diff_days <= 60:
            date_bonus = 40.0
        elif diff_days <= 365:
            date_bonus = 15.0
        elif diff_days > 730:
            return -1.0

    c_plat = str(cand.get("platform") or "").upper()
    fmt_bonus = 0.0
    if al_format == "MOVIE" and ("劇場" in c_plat or "MOVIE" in c_plat):
        fmt_bonus = 15.0
    elif al_format == "TV" and c_plat == "TV":
        fmt_bonus = 15.0
    elif al_format == "OVA" and c_plat == "OVA":
        fmt_bonus = 15.0
    elif al_format == "ONA" and c_plat in ("WEB", "ONA"):
        fmt_bonus = 15.0

    # Mild tie-breaker toward popular mainline entries
    pop_bonus = min(15.0, (votes ** 0.25))
    return title_sim + date_bonus + fmt_bonus + pop_bonus


def fetch_one(item: Dict[str, Any], al_cache: Dict[str, Any]) -> Tuple[str, Optional[Dict[str, Any]]]:
    mid = str(item.get("mal_id") or item.get("id"))
    en = str(item.get("en") or "")
    jp = str(item.get("jp") or "")
    aid = str(item.get("anilist_id") or "")
    al_raw = al_cache.get(aid)
    al: Dict[str, Any] = al_raw if isinstance(al_raw, dict) else {}

    sd = al.get("startDate") or {}
    al_date = None
    air_range = None
    if sd.get("year"):
        y = int(sd["year"])
        m = int(sd.get("month") or 1)
        d = int(sd.get("day") or 15)
        try:
            al_date = datetime.date(y, m, min(28, d))
        except ValueError:
            al_date = datetime.date(y, 6, 15)
        air_range = [f">={y - 1}-01-01", f"<={y + 1}-12-31"]

    al_format = str(al.get("format") or item.get("category") or "").upper()

    candidates: List[Dict[str, Any]] = []
    keywords = []
    if jp:
        keywords.append(jp)
    if en and en != jp:
        keywords.append(en)
    # Also retry without date filter when JP matches closely
    jp_clean = re.sub(r"[（(][^）)]*[）)]", "", jp).strip()
    if jp_clean and jp_clean not in keywords:
        keywords.append(jp_clean)
    if en and ":" in en:
        en_short = en.split(":", 1)[0].strip()
        if len(en_short) >= 4 and en_short not in keywords:
            keywords.append(en_short)

    for kw in keywords[:3]:
        res = _bgm_query(kw, air_range)
        candidates.extend(res)
        if any(_score_candidate(c, en, jp, al_date, al_format) >= 120.0 for c in res):
            break
        time.sleep(0.10)

    if not any(_score_candidate(c, en, jp, al_date, al_format) > 45.0 for c in candidates):
        for kw in keywords[:2]:
            candidates.extend(_bgm_query(kw, None))
            time.sleep(0.10)

    seen_ids = set()
    best_cand = None
    best_score = 45.0  # Require solid match confidence
    for c in candidates:
        cid = c.get("id")
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        s = _score_candidate(c, en, jp, al_date, al_format)
        if s > best_score:
            best_score = s
            best_cand = c

    if not best_cand:
        return mid, None

    r = best_cand.get("rating") or {}
    return mid, {
        "bangumi_id": best_cand.get("id"),
        "name": best_cand.get("name"),
        "name_cn": best_cand.get("name_cn"),
        "date": best_cand.get("date"),
        "score": round(float(r.get("score") or 0.0), 2),
        "votes": int(r.get("total") or 0),
        "match_conf": round(best_score, 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Max missing titles to query (0 = all)")
    ap.add_argument("--prefer-prefix", default="", help="Prioritize collection JSON filenames starting with this prefix (e.g. year_201)")
    args = ap.parse_args()

    with open(AL_CACHE_PATH, encoding="utf-8") as f:
        al_cache = json.load(f)

    cache: Dict[str, Any] = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            cache = json.load(f)

    unique_items: Dict[str, Dict[str, Any]] = {}
    paths = sorted(glob.glob(os.path.join(COLL_DIR, "*.json")))
    if args.prefer_prefix:
        paths.sort(key=lambda p: (0 if os.path.basename(p).startswith(args.prefer_prefix) else 1, os.path.basename(p)))
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for it in json.load(f):
                mid = str(it.get("mal_id") or it.get("id"))
                if mid not in unique_items:
                    unique_items[mid] = it

    missing = [it for mid, it in unique_items.items() if mid not in cache]
    if args.limit and args.limit > 0:
        missing = missing[: args.limit]
    print(f"Unique collection titles: {len(unique_items)}, cached: {len(cache)}, to fetch: {len(missing)}", flush=True)

    done = 0
    def _worker(it: Dict[str, Any]) -> Tuple[str, Optional[Dict[str, Any]]]:
        time.sleep(0.12)
        return fetch_one(it, al_cache)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(_worker, it) for it in missing]
        for fut in concurrent.futures.as_completed(futs):
            mid, entry = fut.result()
            done += 1
            if entry is not None:
                cache[mid] = entry
            if done % 25 == 0:
                tmp_p = CACHE_PATH + ".tmp"
                with open(tmp_p, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False, indent=2)
                os.replace(tmp_p, CACHE_PATH)
                print(f"  Progress: {done}/{len(missing)} fetched (matched: {len(cache)})", flush=True)

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    print(f"Done! Matched {len(cache)}/{len(unique_items)} titles on Bangumi -> {CACHE_PATH}", flush=True)


if __name__ == "__main__":
    main()
