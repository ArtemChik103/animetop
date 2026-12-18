"""Fetch and cache real MAL 1-10 score histograms from public MyAnimeList /stats pages."""

import concurrent.futures
import glob
import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Dict, List, Tuple

from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLL_DIR = os.path.join(BASE_DIR, "data", "collections")
CACHE_PATH = os.path.join(BASE_DIR, "data", "mal_statistics_cache.json")

_TR_SCORE_RE = re.compile(r"^(10|[1-9])\s+\d+(?:\.\d+)?%\s*\((\d[\d,]*)\s+votes?\)$", re.I)


def fetch_mal_histogram(mal_id: int) -> Dict[str, int]:
    """Fetches MAL 1-10 score vote counts from https://myanimelist.net/anime/{mal_id}/_/stats."""
    url = f"https://myanimelist.net/anime/{mal_id}/_/stats"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    html = resp.read().decode("utf-8", errors="ignore")
                    soup = BeautifulSoup(html, "html.parser")
                    dist: Dict[str, int] = {}
                    for tr in soup.find_all("tr"):
                        txt = tr.get_text(" ", strip=True)
                        m = _TR_SCORE_RE.match(txt)
                        if m:
                            dist[str(int(m.group(1)))] = int(m.group(2).replace(",", ""))
                    if len(dist) >= 3:
                        return dist
                    return {}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            if e.code in (403, 405, 429):
                time.sleep(3.0 + attempt * 3.0)
            else:
                time.sleep(1.0 + attempt)
        except Exception:
            time.sleep(1.0 + attempt)
    return {}


def collect_target_mal_ids() -> List[int]:
    ids = set()
    for p in sorted(glob.glob(os.path.join(COLL_DIR, "*.json"))):
        with open(p, encoding="utf-8") as f:
            for it in json.load(f):
                mid = it.get("mal_id") or it.get("id")
                if mid and int(mid) < 10_000_000:
                    ids.add(int(mid))
    return sorted(ids)


def main() -> None:
    cache: Dict[str, Dict[str, int]] = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            raw = json.load(f)
        # Keep only non-empty valid histograms so transient empties are retried
        cache = {k: v for k, v in raw.items() if isinstance(v, dict) and len(v) >= 3}

    target_ids = collect_target_mal_ids()
    missing = [mid for mid in target_ids if str(mid) not in cache]
    print(f"Target MAL IDs across 12 collections: {len(target_ids)}, valid cached: {len(cache)}, to fetch: {len(missing)}", flush=True)

    def _worker(mid: int) -> Tuple[int, Dict[str, int]]:
        time.sleep(0.15)
        return mid, fetch_mal_histogram(mid)

    done_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for mid, dist in pool.map(_worker, missing):
            done_count += 1
            if dist:
                cache[str(mid)] = dist
            if done_count % 25 == 0:
                with open(CACHE_PATH, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False)
                print(f"  Progress: {done_count}/{len(missing)} fetched (valid histograms: {len(cache)})", flush=True)

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    print(f"Done! Saved {len(cache)} valid MAL histograms -> {CACHE_PATH}", flush=True)


if __name__ == "__main__":
    main()
