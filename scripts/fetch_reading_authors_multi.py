"""
Polite multi-source author/artist backfill for Reading Edition titles missing from
data/reading_authors_cache.json (especially web_novel 79/79, manhua, light_novel, manhwa).

Sources (strictly read-only, zero synthetic entries):
  1. Bangumi API v0: /v0/subjects/{bgm_id}/persons (author/illustrator/original)
  2. Shikimori detail API: /api/ranobe/{mal_id}/roles or /api/mangas/{mal_id}/roles
  3. MangaDex author relationships (for titles with mangadex ID in raw cache)

Merges cleanly into data/reading_authors_cache.json keyed by str(anilist_id or id) and
updates public/data/reading_creators_report.json. Stops cleanly on HTTP 403/429.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from fetch_reading_authors_anilist import build_report  # noqa: E402

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
RAW_CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_authors_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_creators_report.json")
UA = "AnimeTop/1.38 (+https://github.com/ArtemChik103/animetop)"


def _get_json(url: str, timeout: int = 18) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _clean_bgm_role(rel: str) -> str:
    low = (rel or "").lower()
    if any(k in low for k in ("作者", "原作", "story", "original", "脚本", "原案")):
        return "Story"
    if any(k in low for k in ("作画", "插画", "イラスト", "art", "illust")):
        return "Art"
    return ""


def _fetch_bgm_persons(bgm_id: int) -> List[Dict[str, str]]:
    rows = _get_json(f"https://api.bgm.tv/v0/subjects/{bgm_id}/persons")
    if not isinstance(rows, list):
        return []
    out: List[Dict[str, str]] = []
    seen: set[str] = set()
    for p in rows:
        if not isinstance(p, dict):
            continue
        role = _clean_bgm_role(str(p.get("relation") or ""))
        if not role:
            continue
        nm = str(p.get("name") or "").strip()
        if nm and nm not in seen:
            seen.add(nm)
            out.append({"name": nm, "role": role})
    return out[:6]


def _fetch_shiki_roles(mal_id: str, is_novel: bool) -> List[Dict[str, str]]:
    ep = "ranobe" if is_novel else "mangas"
    rows = _get_json(f"https://shikimori.one/api/{ep}/{mal_id}/roles")
    if not isinstance(rows, list):
        return []
    out: List[Dict[str, str]] = []
    seen: set[str] = set()
    for r in rows:
        if not isinstance(r, dict):
            continue
        person = r.get("person") or {}
        nm = str(person.get("name") or "").strip()
        if not nm or nm in seen:
            continue
        roles = [str(x).lower() for x in (r.get("roles") or [])]
        has_story = any("story" in x or "author" in x for x in roles)
        has_art = any("art" in x or "illust" in x for x in roles)
        if not has_story and not has_art:
            continue
        seen.add(nm)
        out.append({"name": nm, "role": "Story & Art" if (has_story and has_art) else ("Story" if has_story else "Art")})
    return out[:6]


def _fetch_mangadex_authors(md_id: str) -> List[Dict[str, str]]:
    res = _get_json(f"https://api.mangadex.org/manga/{md_id}?includes[]=author&includes[]=artist")
    rels = (((res or {}).get("data") or {}).get("relationships")) or []
    by_name: Dict[str, set[str]] = {}
    for rel in rels:
        if not isinstance(rel, dict):
            continue
        rt = str(rel.get("type") or "")
        if rt not in ("author", "artist"):
            continue
        nm = str(((rel.get("attributes") or {}).get("name")) or "").strip()
        if nm:
            by_name.setdefault(nm, set()).add(rt)
    out: List[Dict[str, str]] = []
    for nm, roles in by_name.items():
        r_lbl = "Story & Art" if len(roles) >= 2 else ("Story" if "author" in roles else "Art")
        out.append({"name": nm, "role": r_lbl})
    return out[:6]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    raw_cache: Dict[str, Any] = json.load(open(RAW_CACHE_PATH, encoding="utf-8")) if os.path.exists(RAW_CACHE_PATH) else {}
    bgm_raw: Dict[str, Any] = raw_cache.get("bangumi") or {}
    md_raw: Dict[str, Any] = raw_cache.get("mangadex") or {}
    cache: Dict[str, List[Dict[str, str]]] = json.load(open(CACHE_PATH, encoding="utf-8")) if os.path.exists(CACHE_PATH) else {}

    todo: List[Dict[str, Any]] = []
    for it in reading:
        ckey = str(it.get("anilist_id") or it.get("id") or "")
        if not ckey or cache.get(ckey):
            continue
        todo.append(it)
    print(f"Reading multi-source authors backfill: {len(todo)} missing titles (cached non-empty={sum(1 for v in cache.values() if v)})", flush=True)

    bgm_hits = 0
    shiki_hits = 0
    md_hits = 0
    bgm_blocked = False
    shiki_blocked = False
    md_blocked = False

    for idx, it in enumerate(todo, 1):
        ckey = str(it.get("anilist_id") or it.get("id") or "")
        rid = str(it.get("id") or "")
        mal_id = str(it.get("mal_id") or "")
        cat = str(it.get("reading_category") or "")
        is_novel = cat in ("light_novel", "web_novel") or str(it.get("format") or "").upper() == "NOVEL"
        found: List[Dict[str, str]] = []

        # 1. Try Shikimori roles (best English canonical romanized names!)
        if not shiki_blocked and mal_id.isdigit():
            try:
                found = _fetch_shiki_roles(mal_id, is_novel=is_novel)
                if found:
                    shiki_hits += 1
            except urllib.error.HTTPError as he:
                if he.code in (403, 429):
                    print(f"  [WARN] Shikimori HTTP {he.code} at {idx}/{len(todo)} — disabling Shikimori for rest of run.", flush=True)
                    shiki_blocked = True
            except Exception:
                pass
            time.sleep(0.35)

        # 2. Try MangaDex author/artist relationships
        if not found and not md_blocked:
            md_ent = md_raw.get(str(it.get("anilist_id") or "")) or md_raw.get(rid) or md_raw.get(mal_id) or {}
            md_id = str((md_ent or {}).get("mangadex_id") or (md_ent or {}).get("id") or "")
            if md_id and "-" in md_id:
                try:
                    found = _fetch_mangadex_authors(md_id)
                    if found:
                        md_hits += 1
                except urllib.error.HTTPError as he:
                    if he.code in (403, 429):
                        print(f"  [WARN] MangaDex HTTP {he.code} — disabling MangaDex.", flush=True)
                        md_blocked = True
                except Exception:
                    pass
                time.sleep(0.25)

        # 3. Try Bangumi persons
        if not found and not bgm_blocked:
            bgm_ent = bgm_raw.get(mal_id) or bgm_raw.get(rid) or bgm_raw.get(str(it.get("anilist_id") or "")) or {}
            bgm_id = (bgm_ent or {}).get("bgm_id")
            if bgm_id and str(bgm_id).isdigit():
                try:
                    found = _fetch_bgm_persons(int(bgm_id))
                    if found:
                        bgm_hits += 1
                except urllib.error.HTTPError as he:
                    if he.code in (403, 429):
                        print(f"  [WARN] Bangumi HTTP {he.code} — disabling Bangumi.", flush=True)
                        bgm_blocked = True
                except Exception:
                    pass
                time.sleep(0.3)

        if found:
            cache[ckey] = found
        if idx % 30 == 0 or idx == len(todo):
            print(f"  Progress {idx}/{len(todo)}: shiki=+{shiki_hits}, md=+{md_hits}, bgm=+{bgm_hits}", flush=True)
            tmp = CACHE_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp, CACHE_PATH)

    report = build_report(reading, cache)
    tmp_r = OUT_PATH + ".tmp"
    with open(tmp_r, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp_r, OUT_PATH)
    print(
        f"[OK] Multi-source authors done: shiki=+{shiki_hits}, md=+{md_hits}, bgm=+{bgm_hits} | "
        f"total covered={report['titles_with_authors']}/{report['total_reading_titles']} | "
        f"creators={report['creators_indexed']} ({report['creators_2plus']} with >=2)",
        flush=True,
    )


if __name__ == "__main__":
    main()
