"""
Polite batch fetcher for canonical Russian anime titles from Shikimori REST API.
Writes data/ru_titles_cache.json keyed by mal_id.
Uses batched ?ids=...&limit=50 requests (~10 requests total for the entire catalog)
with >= 0.8s delay between batches. Stops cleanly on 403/429.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "ru_titles_cache.json")
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cache: Dict[str, str] = _load_json(OUT_PATH, {})
    catalog: List[Dict[str, Any]] = _load_json(CATALOG_PATH, [])
    needed: List[str] = []
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if not mid.isdigit() or mid in cache:
            continue
        ru = str(it.get("ru") or "").strip()
        en = str(it.get("en") or "").strip()
        if not ru or ru == en or not _CYR_RE.search(ru):
            needed.append(mid)

    print(f"RU titles cache: {len(cache)} cached, fetching {len(needed)} missing IDs from Shikimori...")
    batch_size = 45
    fetched = 0
    for i in range(0, len(needed), batch_size):
        chunk = needed[i : i + batch_size]
        url = f"https://shikimori.one/api/animes?ids={','.join(chunk)}&limit=50"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "AnimeTop/1.3 (+https://github.com/animetop)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                rows = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"HTTP {he.code} — aborting politely.")
                break
            print(f"Batch {i // batch_size + 1} HTTP error: {he.code}")
            continue
        except Exception as exc:
            print(f"Batch {i // batch_size + 1} error: {exc}")
            continue

        cnt_b = 0
        for row in rows:
            mid = str(row.get("id") or "")
            ru_name = str(row.get("russian") or "").strip()
            if mid.isdigit() and ru_name and _CYR_RE.search(ru_name):
                cache[mid] = ru_name
                cnt_b += 1
        fetched += cnt_b
        print(f"  Batch {i // batch_size + 1}/{(len(needed) + batch_size - 1) // batch_size}: +{cnt_b} RU titles")
        if i + batch_size < len(needed):
            time.sleep(0.9)

    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, OUT_PATH)
    print(f"Done! Saved {len(cache)} RU titles (+{fetched} new) to data/ru_titles_cache.json")


if __name__ == "__main__":
    main()
