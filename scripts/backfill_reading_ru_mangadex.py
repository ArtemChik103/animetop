"""
Polite batched Russian title backfill for Reading Edition via MangaDex API.
Uses existing verified MangaDex UUIDs stored in data/reading_raw_cache.json["mangadex"]
to fetch authentic Cyrillic `altTitles["ru"]` / `title["ru"]` in chunks of 100 IDs.

Zero synthetic titles. Stops cleanly on HTTP 403/429.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
OUT_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
OUT_PUB_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "reading_manifest.json")
UA = "AnimeTop/1.30 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _extract_ru(attrs: Dict[str, Any]) -> str:
    title = attrs.get("title") or {}
    if isinstance(title, dict) and title.get("ru") and _CYR_RE.search(str(title["ru"])):
        return str(title["ru"]).strip()
    for alt in attrs.get("altTitles") or []:
        if isinstance(alt, dict) and alt.get("ru"):
            cand = str(alt["ru"]).strip()
            if _CYR_RE.search(cand):
                return cand
    return ""


def _write_json(path: str, payload: Any, *, indent: int | None = None) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if indent is None:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(payload, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.load(open(RAW_CACHE_PATH, encoding="utf-8"))
    md_cache = dict(raw.get("mangadex") or {})
    items: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8"))

    uuid_to_ids: Dict[str, List[str]] = {}
    for it in items:
        if it.get("ru"):
            continue
        rid_s = str(it["id"])
        ent = md_cache.get(rid_s)
        if isinstance(ent, dict) and ent.get("mangadex_id"):
            uuid_to_ids.setdefault(str(ent["mangadex_id"]), []).append(rid_s)

    uuids = sorted(uuid_to_ids.keys())
    print(f"MangaDex RU backfill: querying {len(uuids)} verified UUIDs in batches of 100...", flush=True)
    ru_by_rid: Dict[str, str] = {}
    for i in range(0, len(uuids), 100):
        chunk = uuids[i : i + 100]
        params = [("limit", "100")] + [("ids[]", u) for u in chunk]
        url = "https://api.mangadex.org/manga?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                payload = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [WARN] MangaDex HTTP {he.code} — stopping politely.", flush=True)
                break
            print(f"  [WARN] MangaDex HTTP {he.code}: {he}", flush=True)
            continue
        except Exception as exc:
            print(f"  [WARN] MangaDex batch error: {exc}", flush=True)
            continue
        rows = payload.get("data") or []
        hits = 0
        for row in rows:
            uid = str(row.get("id") or "")
            ru_txt = _extract_ru(row.get("attributes") or {})
            if ru_txt:
                for rid_s in uuid_to_ids.get(uid, []):
                    ru_by_rid[rid_s] = ru_txt
                    hits += 1
        print(f"  Batch {i // 100 + 1}: queried={len(chunk)}, returned={len(rows)}, ru_hits={hits}", flush=True)
        if i + 100 < len(uuids):
            time.sleep(0.8)

    if not ru_by_rid:
        print("[OK] No new RU titles found on MangaDex.", flush=True)
        return

    updated = 0
    for it in items:
        rid_s = str(it["id"])
        if not it.get("ru") and rid_s in ru_by_rid:
            it["ru"] = ru_by_rid[rid_s]
            updated += 1
            if isinstance(md_cache.get(rid_s), dict):
                md_cache[rid_s]["ru"] = ru_by_rid[rid_s]

    raw["mangadex"] = md_cache
    _write_json(RAW_CACHE_PATH, raw)
    _write_json(OUT_DATA_PATH, items)
    _write_json(OUT_PUB_PATH, items)
    if os.path.exists(OUT_MANIFEST_PATH):
        man = json.load(open(OUT_MANIFEST_PATH, encoding="utf-8"))
        man["with_ru"] = sum(1 for x in items if x.get("ru"))
        _write_json(OUT_MANIFEST_PATH, man, indent=2)
    print(f"[OK] Added +{updated} authentic MangaDex RU titles (total with_ru={sum(1 for x in items if x.get('ru'))}/{len(items)})", flush=True)


if __name__ == "__main__":
    main()
