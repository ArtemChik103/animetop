"""
Fixes rounded AniList integer scores masquerading as mal_score in annual candidate pools
(especially 2000-2009 and 1995-1999 classic eras generated via fetch_year_candidates.py).

Queries Shikimori /api/animes?ids=... in polite batches (50 IDs/req) to fetch authentic
2-decimal MyAnimeList scores and updates score, mal_score, cross_platform_scores.mal,
and ru (only when missing Cyrillic) across ALL candidate pools where the ID appears,
preserving 0.000 cross-collection drift.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND_DIR = os.path.join(BASE_DIR, "data", "candidates")
RU_CACHE_PATH = os.path.join(BASE_DIR, "data", "ru_titles_cache.json")
UA = "AnimeTop/1.19 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _is_rounded_al_score(item: Dict[str, Any]) -> bool:
    if item.get("source") == "anilist_graphql":
        return True
    ms = float(item.get("mal_score") or item.get("score") or 0.0)
    if ms <= 0:
        return False
    # Exact tenth (e.g. 7.9, 8.0, 7.5) may be AniList rounded integer/10
    return abs(ms * 10.0 - round(ms * 10.0)) < 1e-6


def _fetch_batch(mal_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    url = f"https://shikimori.one/api/animes?ids={','.join(mal_ids)}&limit=50"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=22) as r:
                rows = json.loads(r.read().decode("utf-8"))
            if isinstance(rows, list):
                for row in rows:
                    mid = str(row.get("id") or "")
                    sc = float(row.get("score") or 0.0)
                    if mid.isdigit() and sc > 0:
                        out[mid] = {
                            "score": round(sc, 2),
                            "russian": str(row.get("russian") or "").strip(),
                        }
            return out
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [WARN] Shikimori HTTP {he.code} — stopping politely.")
                return out
            if attempt == 2:
                print(f"  [WARN] HTTP {he.code}: {he}")
        except Exception as exc:
            if attempt == 2:
                print(f"  [WARN] batch failed: {exc}")
            time.sleep(1.5)
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, nargs="*", default=[])
    ap.add_argument("--all-rounded", action="store_true")
    args = ap.parse_args()

    target_files: List[str] = []
    if args.years:
        for y in args.years:
            p = os.path.join(CAND_DIR, f"candidates_{y}_year.json")
            if os.path.exists(p):
                target_files.append(p)
    else:
        target_files = sorted(glob.glob(os.path.join(CAND_DIR, "candidates_*_year.json")))

    todo_ids: set[str] = set()
    for fp in target_files:
        for it in json.load(open(fp, encoding="utf-8")):
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid.isdigit() and (args.all_rounded or _is_rounded_al_score(it)):
                todo_ids.add(mid)

    ids_sorted = sorted(todo_ids)
    print(f"Querying Shikimori exact MAL scores for {len(ids_sorted)} candidate IDs...")
    fetched: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(ids_sorted), 45):
        chunk = ids_sorted[i : i + 45]
        got = _fetch_batch(chunk)
        fetched.update(got)
        print(f"  Batch {i // 45 + 1}/{(len(ids_sorted) + 44) // 45}: +{len(got)}/{len(chunk)} (total {len(fetched)})")
        if i + 45 < len(ids_sorted):
            time.sleep(0.85)

    # Update ru_titles_cache.json opportunistically
    ru_cache: Dict[str, str] = json.load(open(RU_CACHE_PATH, encoding="utf-8")) if os.path.exists(RU_CACHE_PATH) else {}
    ru_added = 0
    for mid, info in fetched.items():
        if info["russian"] and _CYR_RE.search(info["russian"]) and mid not in ru_cache:
            ru_cache[mid] = info["russian"]
            ru_added += 1
    if ru_added:
        with open(RU_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
            json.dump(ru_cache, f, ensure_ascii=False, indent=2)
        os.replace(RU_CACHE_PATH + ".tmp", RU_CACHE_PATH)

    # Apply exact MAL scores uniformly across ALL candidate files (preserves 0.000 drift!)
    all_cands = sorted(glob.glob(os.path.join(CAND_DIR, "candidates_*.json")))
    files_changed = 0
    entries_updated = 0
    for fp in all_cands:
        arr = json.load(open(fp, encoding="utf-8"))
        if not isinstance(arr, list):
            continue
        changed = False
        for it in arr:
            if not isinstance(it, dict):
                continue
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid not in fetched:
                continue
            # Only overwrite rounded/AniList fallback entries; preserve non-tenth MAL values if already richer
            old_sc = float(it.get("mal_score") or it.get("score") or 0.0)
            new_sc = fetched[mid]["score"]
            if it.get("source") == "anilist_graphql" or abs(old_sc * 10.0 - round(old_sc * 10.0)) < 1e-6:
                if abs(old_sc - new_sc) >= 0.005:
                    it["score"] = new_sc
                    it["mal_score"] = new_sc
                    cps = dict(it.get("cross_platform_scores") or {})
                    cps["mal"] = new_sc
                    it["cross_platform_scores"] = cps
                    if it.get("source") == "anilist_graphql":
                        it["source"] = "anilist_graphql+shikimori_mal_score"
                    changed = True
                    entries_updated += 1
                ru_val = fetched[mid]["russian"]
                if ru_val and _CYR_RE.search(ru_val) and not _CYR_RE.search(str(it.get("ru") or "")):
                    it["ru"] = ru_val
                    changed = True
        if changed:
            tmp = fp + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(arr, f, ensure_ascii=False, indent=2)
            os.replace(tmp, fp)
            files_changed += 1

    print(f"[OK] Updated {entries_updated} entries across {files_changed} candidate files (+{ru_added} RU titles cached).")


if __name__ == "__main__":
    main()
