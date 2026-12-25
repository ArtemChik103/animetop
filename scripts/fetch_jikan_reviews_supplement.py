"""
Polite resumable supplement fetcher for Jikan v4 (MAL) authored reviews.

Modes:
- Default: targets All-Time titles missing reviewer-mean-centered baselines.
- --missing-only: targets active catalog titles that have ZERO reviews in
  full_aggregated_reviews.json, historical_reviews_cache.json, AND
  anilist_reviews_supplement.json (biggest leverage on 1990-2014 classics).

Records empty lists for verified 0-review titles so subsequent runs skip them.
Stops immediately on HTTP 403/429 (zero anti-bot bypass).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json")
TOP_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
REV_PATH = os.path.join(BASE_DIR, "data", "full_aggregated_reviews.json")
HIST_REV_PATH = os.path.join(BASE_DIR, "data", "historical_reviews_cache.json")
AL_SUPP_PATH = os.path.join(BASE_DIR, "data", "anilist_reviews_supplement.json")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    gz = path + ".gz"
    if os.path.exists(gz):
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _save_cache(out: Dict[str, List[Dict[str, Any]]]) -> None:
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)


def _select_targets(args: argparse.Namespace, out: Dict[str, List[Dict[str, Any]]]) -> List[tuple[int, str, int]]:
    if not args.missing_only:
        items = _load_json(TOP_PATH, [])
        targets = [
            (int(x["mal_id"]), str(x.get("en") or x["mal_id"]), int(x.get("year") or 0))
            for x in items
            if x.get("mal_id")
            and int((x.get("bayesian_core") or {}).get("centered_reviews_count") or 0) == 0
            and str(x["mal_id"]) not in out
        ]
        return targets[: args.limit]

    has_reviews: set[str] = set()
    for ent in _load_json(REV_PATH, []):
        mid = str(ent.get("mal_id") or ent.get("id") or "")
        if mid and (ent.get("reviews") or []):
            has_reviews.add(mid)
    for mid, ent in _load_json(HIST_REV_PATH, {}).items():
        if isinstance(ent, dict) and (ent.get("reviews") or []):
            has_reviews.add(str(mid))
    al_sup = _load_json(AL_SUPP_PATH, {})
    for mid, revs in (al_sup.get("reviews_by_mal") or {}).items():
        if revs:
            has_reviews.add(str(mid))

    catalog = _load_json(CATALOG_PATH, [])
    candidates: List[tuple[int, float, int, str]] = []
    for x in catalog:
        mid_raw = x.get("mal_id") or x.get("id")
        if not mid_raw or not str(mid_raw).isdigit():
            continue
        mid_s = str(mid_raw)
        if mid_s in has_reviews or mid_s in out:
            continue
        yr = int(x.get("year") or 0)
        if args.year_min and yr < args.year_min:
            continue
        if args.year_max and yr > args.year_max:
            continue
        cqi = float(x.get("cqi_rank") or x.get("cqi") or 0.0)
        candidates.append((int(mid_raw), cqi, yr, str(x.get("en") or mid_s)))

    # Prioritize highest-quality classics first (so limited runs maximize catalog impact)
    candidates.sort(key=lambda t: (-t[1], t[2], t[0]))
    return [(mid, title, yr) for mid, _cqi, yr, title in candidates[: args.limit]]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--delay", type=float, default=1.2)
    parser.add_argument("--missing-only", action="store_true", help="Target catalog titles with 0 reviews across MAL & AniList")
    parser.add_argument("--year-min", type=int, default=0)
    parser.add_argument("--year-max", type=int, default=0)
    args = parser.parse_args()

    out: Dict[str, List[Dict[str, Any]]] = _load_json(OUT_PATH, {})
    targets = _select_targets(args, out)

    mode_lbl = f"missing-only ({args.year_min or 'any'}-{args.year_max or 'any'})" if args.missing_only else "all-time uncentered"
    print(f"Jikan MAL supplement [{mode_lbl}]: {len(out)} cached, targeting {len(targets)} titles (delay={args.delay:.1f}s)...", flush=True)
    ok = 0
    with_revs = 0
    total_revs = 0
    for idx, (mid, title, yr) in enumerate(targets, 1):
        url = f"https://api.jikan.moe/v4/anime/{mid}/reviews?preliminary=false"
        req = urllib.request.Request(url, headers={"User-Agent": "AnimeTop/1.20 (+https://github.com/ArtemChik103/animetop)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                payload = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [{idx}/{len(targets)}] HTTP {he.code} at mal_id={mid} — stopping politely.", flush=True)
                break
            if he.code == 404:
                out[str(mid)] = []
                ok += 1
                continue
            print(f"  [{idx}/{len(targets)}] HTTP {he.code} at mal_id={mid} — skipping.", flush=True)
            time.sleep(max(1.0, float(args.delay)))
            continue
        except Exception as exc:
            print(f"  [{idx}/{len(targets)}] mal_id={mid} unreachable ({exc}) — stopping.", flush=True)
            break

        rows: List[Dict[str, Any]] = []
        for rev in (payload.get("data") or [])[:15]:
            u = (rev.get("user") or {}).get("username")
            sc = rev.get("score")
            txt = str(rev.get("review") or "").strip()
            if txt and (sc is not None or u):
                rows.append({
                    "username": str(u or "MAL Reviewer"),
                    "score": float(sc) if sc is not None else None,
                    "date": str(rev.get("date") or "")[:10],
                    "helpful_count": int((rev.get("reactions") or {}).get("overall") or 0),
                    "text": txt[:900],
                    "source": "jikan_v4",
                })
        out[str(mid)] = rows
        ok += 1
        if rows:
            with_revs += 1
            total_revs += len(rows)
        if rows or idx % 20 == 0 or idx == len(targets):
            print(f"  [{idx}/{len(targets)}] {title[:38]:38s} ({yr}, mid={mid}): +{len(rows)} MAL reviews", flush=True)
        if ok % 15 == 0:
            _save_cache(out)
        if idx < len(targets):
            time.sleep(max(1.0, float(args.delay)))

    if ok > 0:
        _save_cache(out)
    print(f"Done! Checked {ok} titles, {with_revs} had reviews (+{total_revs} MAL reviews) -> data/jikan_reviews_supplement.json (total keys={len(out)})", flush=True)


if __name__ == "__main__":
    main()
