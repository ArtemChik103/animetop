"""
Targeted polite author backfill for the final 25 Reading Edition titles missing authors
using MangaDex title search, Shikimori detail/roles, and AniList staff fallback.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from fetch_reading_authors_anilist import build_report  # noqa: E402

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_authors_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_creators_report.json")
UA = "AnimeTop/1.39 (+https://github.com/ArtemChik103/animetop)"


def _get_json(url: str, timeout: int = 15) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _md_search_authors(title: str) -> List[Dict[str, str]]:
    if not title or len(title) < 2:
        return []
    q = urllib.parse.urlencode({"title": title, "limit": 3, "includes[]": ["author", "artist"]}, doseq=True)
    res = _get_json(f"https://api.mangadex.org/manga?{q}")
    rows = (res or {}).get("data") or []
    t_norm = "".join(ch for ch in title.lower() if ch.isalnum())
    for row in rows:
        attrs = row.get("attributes") or {}
        cand_titles = list((attrs.get("title") or {}).values())
        for alt in attrs.get("altTitles") or []:
            if isinstance(alt, dict):
                cand_titles.extend(alt.values())
        if not any(
            (c_norm := _norm_title(ct)) and len(c_norm) >= 4 and c_norm == t_norm
            for ct in cand_titles
        ):
            continue
        by_name: Dict[str, set[str]] = {}
        for rel in row.get("relationships") or []:
            rt = str(rel.get("type") or "")
            if rt not in ("author", "artist"):
                continue
            nm = str(((rel.get("attributes") or {}).get("name")) or "").strip()
            if nm:
                by_name.setdefault(nm, set()).add(rt)
        if by_name:
            found = [
                {"name": nm, "role": "Story & Art" if len(rs) >= 2 else ("Story" if "author" in rs else "Art")}
                for nm, rs in list(by_name.items())[:5]
            ]
            print(f"    [md exact] '{title}' -> {[a['name'] for a in found]}", flush=True)
            return found
    return []


def _norm_title(s: str) -> str:
    return "".join(ch for ch in str(s or "").lower() if ch.isalnum())


def _bgm_search_authors(title: str, expected_titles: List[str] | None = None) -> List[Dict[str, str]]:
    if not title or len(title) < 3:
        return []
    targets = {_norm_title(t) for t in (expected_titles or [title]) if _norm_title(t)}
    req = urllib.request.Request(
        "https://api.bgm.tv/v0/search/subjects",
        data=json.dumps({"keyword": title, "filter": {"type": [1]}}).encode("utf-8"),
        headers={"User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        rows = (json.loads(r.read().decode("utf-8"))).get("data") or []
    for row in rows[:5]:
        cands = [_norm_title(row.get("name") or ""), _norm_title(row.get("name_cn") or "")]
        if not any(c and len(c) >= 4 and c in targets for c in cands):
            continue
        bid = row.get("id")
        if not bid:
            continue
        persons = _get_json(f"https://api.bgm.tv/v0/subjects/{bid}/persons")
        if not isinstance(persons, list):
            continue
        out = []
        seen = set()
        for p in persons:
            rel = str(p.get("relation") or "")
            if any(k in rel for k in ("作者", "原作", "作画", "插画", "イラスト")):
                nm = str(p.get("name") or "").strip()
                if nm and nm not in seen:
                    seen.add(nm)
                    out.append({"name": nm, "role": "Art" if any(k in rel for k in ("作画", "插画", "イラスト")) else "Story"})
        if out:
            print(f"    [bgm exact] '{row.get('name') or row.get('name_cn')}' (id={bid})", flush=True)
            return out[:5]
    return []


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading = json.load(open(READING_PATH, encoding="utf-8"))
    cache = json.load(open(CACHE_PATH, encoding="utf-8"))
    todo = [x for x in reading if not cache.get(str(x.get("anilist_id") or x.get("id") or ""))]
    print(f"Final Reading author search: {len(todo)} remaining", flush=True)
    md_hits = 0
    bgm_hits = 0
    for it in todo:
        ckey = str(it.get("anilist_id") or it.get("id") or "")
        titles = [str(t) for t in (it.get("en"), it.get("romaji"), it.get("native")) if t]
        found: List[Dict[str, str]] = []
        for t in titles[:2]:
            try:
                found = _md_search_authors(t)
                if found:
                    md_hits += 1
                    break
            except urllib.error.HTTPError as he:
                if he.code in (403, 429):
                    break
            except Exception:
                pass
            time.sleep(0.35)
        if not found:
            for t in titles[:2]:
                try:
                    found = _bgm_search_authors(t, expected_titles=titles)
                    if found:
                        bgm_hits += 1
                        break
                except Exception:
                    pass
                time.sleep(0.35)
        if found:
            cache[ckey] = found
            print(f"  + {it['en']}: {[a['name'] for a in found]}", flush=True)
        else:
            print(f"  - {it['en']} (not found)", flush=True)
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, CACHE_PATH)
    rep = build_report(reading, cache)
    with open(OUT_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    os.replace(OUT_PATH + ".tmp", OUT_PATH)
    print(f"[OK] Final authors done: md=+{md_hits}, bgm=+{bgm_hits} | covered={rep['titles_with_authors']}/{rep['total_reading_titles']}", flush=True)


if __name__ == "__main__":
    main()
