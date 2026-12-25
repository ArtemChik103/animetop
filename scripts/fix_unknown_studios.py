"""
Backfills missing / 'Unknown' anime studio metadata from authentic AniList GraphQL
(`studios(isMain: true)`) and Shikimori `/api/animes/{id}` responses.

Updates matching entries in data/candidates/*.json only when studio is empty or 'Unknown',
and persists data/studios_cache.json (mal_id -> studio) as a reusable cache.
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND_DIR = os.path.join(BASE_DIR, "data", "candidates")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
AL_META_PATH = os.path.join(BASE_DIR, "data", "anilist_metadata_cache.json")
OUT_CACHE = os.path.join(BASE_DIR, "data", "studios_cache.json")
AL_URL = "https://graphql.anilist.co"
UA = "AnimeTop/1.20 (+https://github.com/ArtemChik103/animetop)"


def _fetch_al_studios(mal_ids: List[int]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    blocks = [
        f'm{i}: Media(idMal: {mid}, type: ANIME) {{ idMal studios(sort: FAVOURITES_DESC) {{ edges {{ isMain node {{ name }} }} }} }}'
        for i, mid in enumerate(mal_ids)
    ]
    query = "query { " + " ".join(blocks) + " }"
    req = urllib.request.Request(
        AL_URL,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                data = (json.loads(r.read().decode("utf-8")).get("data")) or {}
            for node in data.values():
                if not isinstance(node, dict) or not node.get("idMal"):
                    continue
                edges = ((node.get("studios") or {}).get("edges")) or []
                main = [e["node"]["name"] for e in edges if e.get("isMain") and (e.get("node") or {}).get("name")]
                fallback = [e["node"]["name"] for e in edges if (e.get("node") or {}).get("name")]
                st = (main or fallback or [""])[0].strip()
                if st:
                    out[str(node["idMal"])] = st
            return out
        except urllib.error.HTTPError as he:
            if he.code == 429:
                time.sleep(min(int(he.headers.get("Retry-After") or 15) + 2, 45))
                continue
            return out
        except Exception:
            if attempt == 2:
                return out
            time.sleep(1.5)
    return out


def _fetch_shiki_studio(mal_id: str) -> str:
    req = urllib.request.Request(
        f"https://shikimori.one/api/animes/{mal_id}",
        headers={"User-Agent": UA, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            row = json.loads(r.read().decode("utf-8"))
        studios = row.get("studios") or []
        if isinstance(studios, list) and studios and studios[0].get("name"):
            return str(studios[0]["name"]).strip()
    except Exception:
        return ""
    return ""


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
    cache: Dict[str, str] = json.load(open(OUT_CACHE, encoding="utf-8")) if os.path.exists(OUT_CACHE) else {}

    unknown_ids = sorted({
        int(x["mal_id"])
        for x in catalog
        if x.get("mal_id")
        and (not x.get("studio") or str(x.get("studio")).strip() in ("Unknown", "—", ""))
    })
    print(f"Found {len(unknown_ids)} active anime with Unknown/empty studio (cached={len(cache)})...", flush=True)

    pending = [mid for mid in unknown_ids if str(mid) not in cache]
    for i in range(0, len(pending), 15):
        batch = pending[i : i + 15]
        got = _fetch_al_studios(batch)
        for mid in batch:
            cache[str(mid)] = got.get(str(mid), "")
        print(f"  AL studios {min(i + 15, len(pending))}/{len(pending)}: +{len(got)} resolved", flush=True)
        time.sleep(0.8)

    # Polite Shikimori detail fallback for any still empty (bounded to 40)
    still_empty = [str(mid) for mid in unknown_ids if not cache.get(str(mid))][:40]
    sh_hits = 0
    for mid_s in still_empty:
        st = _fetch_shiki_studio(mid_s)
        if st:
            cache[mid_s] = st
            sh_hits += 1
        time.sleep(0.4)

    with open(OUT_CACHE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(OUT_CACHE + ".tmp", OUT_CACHE)

    resolved = {k: v for k, v in cache.items() if v}
    print(f"Resolved {len(resolved)}/{len(unknown_ids)} studios (Shikimori fallback +{sh_hits}). Patching candidate pools...", flush=True)

    patched_files = 0
    patched_rows = 0
    for cpath in sorted(glob.glob(os.path.join(CAND_DIR, "candidates_*.json"))):
        rows = json.load(open(cpath, encoding="utf-8"))
        if not isinstance(rows, list):
            continue
        dirty = False
        for row in rows:
            mid_s = str(row.get("mal_id") or row.get("id") or "")
            if mid_s in resolved and (not row.get("studio") or str(row.get("studio")).strip() in ("Unknown", "—", "")):
                st = resolved[mid_s]
                row["studio"] = st
                if isinstance(row.get("info"), str) and "Unknown" in row["info"]:
                    row["info"] = row["info"].replace("Unknown", st)
                dirty = True
                patched_rows += 1
        if dirty:
            with open(cpath + ".tmp", "w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False, indent=2)
            os.replace(cpath + ".tmp", cpath)
            patched_files += 1

    print(f"[OK] Patched {patched_rows} rows across {patched_files} candidate files -> {OUT_CACHE}", flush=True)


if __name__ == "__main__":
    main()
