"""
Targeted high-precision Filmarks recovery for obs=4 anime missing Filmarks in
data/filmarks_cache.json (prioritizes highest-member titles first).

Fixes missed blockbusters caused by:
- Horizontal bar / dash variants ('―', '‐', '—') in titles like '86―エイティシックス―'
- Full-width digits ('２', '３') and season-1 markers ('第1期' vs bare title)
- Parent/sibling URL deduplication: strictly skips URLs already assigned in cache
  (so Kaguya-sama S2 '?' never collides with S1).
- Exact movie_id / anime_season_id vote parsing with /vod stripping.

Stops immediately on HTTP 403/429 or CAPTCHA challenges.
"""

from __future__ import annotations

import argparse
import html as _html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
FM_PATH = ROOT / "data" / "filmarks_cache.json"
REPORT_PATH = ROOT / "data" / "filmarks_obs4_recovery_report.json"

# Known live-action film collisions on Filmarks (must never be written into filmarks_cache.json)
LIVE_ACTION_BLOCKLIST = {"12893"}  # Daily Lives of High School Boys live-action movie (movies/54286, 2.9/5)

HEADERS = {
    "User-Agent": "AnimeTop/1.65 (+https://github.com/ArtemChik103/animetop)",
    "Accept-Language": "ja,en-US;q=0.7,en;q=0.3",
}
ROMAN = {"Ⅰ": "i", "Ⅱ": "ii", "Ⅲ": "iii", "Ⅳ": "iv", "Ⅴ": "v", "Ⅵ": "vi"}


def _nfkc(s: str) -> str:
    t = unicodedata.normalize("NFKC", str(s or ""))
    for k, v in ROMAN.items():
        t = t.replace(k, v)
    return t.strip()


def _norm(s: str) -> str:
    t = _nfkc(s).lower()
    return re.sub(r"[\s\-‐‑‒–—―−:：!！?？・〜~()（）\[\]【】『』「」/／'\".,。、×]+", "", t)


def _season_num(s: str) -> int:
    t = _nfkc(s).lower()
    for pat in (
        r"第\s*(\d+)\s*(?:期|シーズン|クール)",
        r"(\d+)(?:st|nd|rd|th)\s*season",
        r"\bseason\s*(\d+)\b",
        r"(\d+)\s*期",
        r"\bpart\s*(\d+)\b",
        r"\bcour\s*(\d+)\b",
    ):
        m = re.search(pat, t)
        if m:
            return int(m.group(1))
    m_rom = re.search(r"(?:^|[\s:!\-―])(ii|iii|iv|v)(?:$|[\s:!\-―])", t)
    if m_rom:
        return {"ii": 2, "iii": 3, "iv": 4, "v": 5}[m_rom.group(1)]
    if "第二期" in t or "弐" in t:
        return 2
    if "第三期" in t or "参" in t:
        return 3
    return 1


def _strip_s1_marker(s: str) -> str:
    return re.sub(r"(?:第\s*1\s*期|season\s*1|1st\s*season|\(tv\))", "", _nfkc(s), flags=re.I).strip()


def _fetch_votes(sess: requests.Session, clean_url: str, delay: float) -> tuple[str, int]:
    time.sleep(delay)
    try:
        r = sess.get(clean_url, timeout=14)
    except requests.RequestException as exc:
        return f"ERR:{exc}", 0
    if r.status_code in (403, 429):
        return f"BLOCKED_{r.status_code}", 0
    if r.status_code >= 400:
        return f"HTTP_{r.status_code}", 0
    body = r.text
    if "cf-challenge" in body.lower() or "captcha" in body.lower():
        return "BLOCKED_CAPTCHA", 0
    id_m = re.search(r"/(?:movies|animes)(?:/\d+)?/(\d+)", clean_url)
    target_id = id_m.group(1) if id_m else ""
    fallback = 0
    for dm in re.finditer(r'data-mark="([^"]+)"', body):
        try:
            pl = json.loads(_html.unescape(dm.group(1)))
            cnt = int(pl.get("count") or 0)
            if cnt <= 0:
                continue
            iid = str(pl.get("anime_season_id") or pl.get("movie_id") or pl.get("anime_id") or pl.get("id") or "")
            if target_id and iid == target_id:
                return "OK", cnt
            if fallback == 0:
                fallback = cnt
        except Exception:
            pass
    return "OK", fallback


def _save_fm(fm: Dict[str, Any]) -> None:
    tmp = FM_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(fm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, FM_PATH)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--offset", type=int, default=0, help="Skip first N sorted targets")
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--all-missing", action="store_true", help="Target all titles missing Filmarks (not only obs=4)")
    ap.add_argument("--only-uncached", action="store_true", help="Restrict to titles not yet present in filmarks_cache.json")
    ap.add_argument("--year-min", type=int, default=0)
    ap.add_argument("--year-max", type=int, default=0)
    ap.add_argument("--report-path", type=str, default=str(REPORT_PATH))
    args = ap.parse_args()

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    fm = json.loads(FM_PATH.read_text(encoding="utf-8"))
    used_urls = {
        re.sub(r"/vod/?$", "", str(v["url"]).rstrip("/"))
        for v in fm.values()
        if isinstance(v, dict) and float(v.get("score") or 0) > 0 and v.get("url")
    }

    def _keep(x: Dict[str, Any]) -> bool:
        obs = (x.get("cultural") or {}).get("observed_platforms") or []
        if "filmarks" in obs:
            return False
        if args.only_uncached and str(x.get("mal_id")) in fm:
            return False
        if not args.all_missing and len(obs) != 4:
            return False
        yr = int(x.get("year") or 0)
        if args.year_min and yr < args.year_min:
            return False
        if args.year_max and yr > args.year_max:
            return False
        return True

    todo = [x for x in cat if _keep(x)]
    todo.sort(key=lambda x: -int(x.get("members") or 0))
    sliced = todo[args.offset :] if args.offset > 0 else todo
    targets = sliced[: args.limit] if args.limit > 0 else sliced
    mode_lbl = "all-missing" if args.all_missing else "obs=4"
    yr_lbl = f" years={args.year_min or '*'}-{args.year_max or '*'}" if (args.year_min or args.year_max) else ""
    off_lbl = f" offset={args.offset}" if args.offset > 0 else ""
    print(f"Filmarks {mode_lbl}{yr_lbl}{off_lbl} recovery: {len(targets)}/{len(todo)} targets (used_urls={len(used_urls)}, apply={args.apply})", flush=True)

    sess = requests.Session()
    sess.headers.update(HEADERS)
    hits: List[Dict[str, Any]] = []
    stopped = ""

    for idx, it in enumerate(targets, 1):
        mid = str(it["mal_id"])
        if mid in LIVE_ACTION_BLOCKLIST:
            continue
        en = str(it.get("en") or "")
        jp = str(it.get("jp") or "")
        yr = int(it.get("year") or 0)
        fmt = str(it.get("format_type") or "")
        is_movie = (fmt == "movie_special") or any(w in en.lower() for w in ("movie", "film"))
        sections = ("movies", "animes") if is_movie else ("animes", "movies")

        want_s = _season_num(jp)
        if want_s == 1:
            want_s = _season_num(en)
        jp_clean = _strip_s1_marker(jp)
        jp_base = re.sub(r"[〜~ー―].*$", "", jp_clean).strip()
        n_jp = _norm(jp_clean)
        n_jp_base = _norm(jp_base)
        n_en = _norm(_strip_s1_marker(en))

        queries: List[str] = []
        for q in (jp_clean, jp_base, en):
            q = _nfkc(q).strip()
            if q and len(q) >= 2 and q not in queries:
                queries.append(q)

        matched: Optional[Dict[str, Any]] = None
        for sec in sections:
            if matched or stopped:
                break
            for q in queries[:2]:
                time.sleep(args.delay)
                url = f"https://filmarks.com/search/{sec}?q=" + urllib.parse.quote(q)
                try:
                    r = sess.get(url, timeout=14)
                except requests.RequestException as exc:
                    print(f"  [warn] {mid} {sec} q={q!r}: {exc}", flush=True)
                    continue
                if r.status_code in (403, 429):
                    stopped = f"BLOCKED_{r.status_code}"
                    break
                if r.status_code >= 400:
                    continue
                if "cf-challenge" in r.text.lower() or "captcha" in r.text.lower():
                    stopped = "BLOCKED_CAPTCHA"
                    break
                soup = BeautifulSoup(r.text, "html.parser")
                best_conf = -1.0
                best_rec: Optional[Dict[str, Any]] = None
                for card in soup.select(".p-content-cassette")[:10]:
                    t_el = card.select_one(".p-content-cassette__title")
                    sc_el = card.select_one(".c-rating__score")
                    a_el = card.select_one("a[href*='/animes/'], a[href*='/movies/']")
                    if not t_el or not sc_el or not a_el:
                        continue
                    sc_txt = sc_el.get_text(strip=True)
                    if not re.match(r"^[0-5]\.\d$", sc_txt):
                        continue
                    sc_val = float(sc_txt)
                    if sc_val <= 0:
                        continue
                    href_raw = a_el.get("href") or ""
                    if not isinstance(href_raw, str):
                        continue
                    full_url = ("https://filmarks.com" + href_raw) if href_raw.startswith("/") else href_raw
                    full_url = re.sub(r"/vod/?$", "", full_url.rstrip("/"))
                    if full_url in used_urls:
                        continue
                    ct = t_el.get_text(" ", strip=True)
                    c_clean = _strip_s1_marker(ct)
                    c_norm = _norm(c_clean)
                    c_base = _norm(re.sub(r"[〜~ー―].*$", "", c_clean))
                    c_s = _season_num(ct)
                    # Extract year from card text
                    meta_txt = card.get_text(" ", strip=True)
                    ym = re.search(r"(19\d\d|20\d\d)年", meta_txt)
                    cy = int(ym.group(1)) if ym else 0
                    if yr and cy and abs(yr - cy) > 1:
                        continue
                    if c_s != want_s:
                        continue
                    conf = 0.0
                    if n_jp and c_norm == n_jp:
                        conf = 100.0
                    elif (
                        n_jp_base
                        and len(n_jp_base) >= 4
                        and c_base == n_jp_base
                        and len(n_jp) <= len(n_jp_base) + 3
                        and len(c_norm) <= len(c_base) + 2
                        and (yr and cy and yr == cy)
                    ):
                        conf = 95.0
                    elif n_en and len(n_en) >= 5 and c_norm == n_en:
                        conf = 90.0
                    else:
                        continue
                    # Bonus for exact year & avoid matching wrong subtitle when JP explicitly has subtitle
                    if yr and cy and yr == cy:
                        conf += 40.0
                    elif not cy:
                        conf -= 10.0
                    if conf > best_conf and conf >= 95.0:
                        best_conf = conf
                        best_rec = {
                            "score": round(sc_val, 2),
                            "votes": 0,
                            "name": ct,
                            "year": cy or None,
                            "url": full_url,
                            "match_conf": conf,
                        }
                if best_rec:
                    st_v, det_votes = _fetch_votes(sess, best_rec["url"], args.delay)
                    if st_v.startswith("BLOCKED_"):
                        stopped = st_v
                        break
                    best_rec["votes"] = det_votes
                    matched = best_rec
                    break
        if stopped:
            print(f"[STOP] {stopped} at {idx}/{len(targets)} — aborting cleanly.", flush=True)
            break
        if matched:
            used_urls.add(matched["url"])
            hits.append({"mal_id": mid, "en": en, "year": yr, **matched})
            if args.apply:
                fm[mid] = matched
                if len(hits) % 10 == 0:
                    _save_fm(fm)
            print(f"  + [{len(hits):2d}] [{idx:3d}/{len(targets)}] {mid:>5s} ({yr}) {en[:32]:32s} -> {matched['score']:.1f}/5 ({matched['votes']} marks) {matched['name']!r}", flush=True)
        elif idx % 20 == 0:
            print(f"  [{idx}/{len(targets)}] hits={len(hits)}", flush=True)

    Path(args.report_path).write_text(json.dumps({"targets": len(targets), "matched": len(hits), "stopped": stopped or "completed", "applied": args.apply, "items": hits}, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.apply and hits:
        _save_fm(fm)
    valid = sum(1 for v in fm.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0)
    print(f"[DONE] matched={len(hits)}/{len(targets)}, stopped={stopped or 'completed'}, total_valid={valid}/{len(fm)}", flush=True)


if __name__ == "__main__":
    main()
