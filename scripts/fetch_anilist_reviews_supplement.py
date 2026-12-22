"""
Polite AniList GraphQL authored-reviews supplement fetcher (closes the Top-10
Reviewer Mean-Centering gap where real_mal_reviews.parquet & historical_reviews_cache.json
lack reviewer usernames upstream).

Uses nested `user { id name statistics { anime { count meanScore } } }` directly
inside Media.reviews (zero extra per-user requests!).
Computes AniList-calibrated author baselines shifted to the project's global review
mean so strict/generous AniList reviewers get zero-drift mean-centering without
artificially inflating classic titles across platforms.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALL_TIME_PATH = os.path.join(BASE_DIR, "data", "collections", "all_time_top100.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "anilist_reviews_supplement.json")
AL_URL = "https://graphql.anilist.co"

# Query 4 titles per aliased request -> ~19 calls total for 76 All-Time titles
def _build_batch_query(mal_ids: List[int]) -> str:
    blocks = []
    for i, mid in enumerate(mal_ids):
        blocks.append(
            f'm{i}: Media(idMal: {mid}, type: ANIME) {{ '
            f'idMal reviews(perPage: 25, sort: RATING_DESC) {{ '
            f'nodes {{ score rating createdAt summary '
            f'user {{ id name statistics {{ anime {{ count meanScore }} }} }} }} }} }}'
        )
    return "query { " + " ".join(blocks) + " }"


def _gql(query: str) -> Dict[str, Any]:
    payload = json.dumps({"query": query}).encode("utf-8")
    req = urllib.request.Request(
        AL_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "AnimeTop/1.4 (+https://github.com/animetop)",
        },
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = int(he.headers.get("Retry-After") or 20)
                time.sleep(min(wait_s + 2, 65))
                continue
            if he.code == 404:
                return {}
            raise
        except Exception:
            if attempt >= 3:
                raise
            time.sleep(2.0 + attempt * 2.0)
    return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    with open(ALL_TIME_PATH, encoding="utf-8") as f:
        all_time = json.load(f)

    # Preserve all existing full-body reviews & user baselines (never truncate/overwrite!)
    prev: Dict[str, Any] = {}
    if os.path.exists(OUT_PATH):
        try:
            prev = json.load(open(OUT_PATH, encoding="utf-8"))
        except Exception:
            prev = {}
    existing_reviews: Dict[str, List[Dict[str, Any]]] = dict(prev.get("reviews_by_mal") or {})
    existing_user_means: Dict[str, float] = dict(prev.get("user_means") or {})
    existing_user_counts: Dict[str, int] = dict(prev.get("user_counts") or {})

    # Target ONLY All-Time entries missing Reviewer Mean-Centering and not already cached
    target_set: set[int] = set()
    for it in all_time:
        mid = it.get("mal_id")
        if not mid or not str(mid).isdigit():
            continue
        centered = int((it.get("bayesian_core") or {}).get("centered_reviews_count") or 0)
        if centered == 0 and str(mid) not in existing_reviews:
            target_set.add(int(mid))

    targets = sorted(target_set)
    print(f"Fetching AniList authored reviews + nested author meanScores for {len(targets)} uncached All-Time titles (preserving {len(existing_reviews)} cached)...")
    if not targets:
        print("Nothing new to fetch.")
        return

    reviews_by_mal: Dict[str, List[Dict[str, Any]]] = dict(existing_reviews)
    raw_user_means: Dict[str, float] = {}
    user_counts: Dict[str, int] = dict(existing_user_counts)

    batch_size = 4
    for i in range(0, len(targets), batch_size):
        chunk = targets[i : i + batch_size]
        try:
            data = _gql(_build_batch_query(chunk))
            # On partial 404/error, fall back per title cleanly
            if not data or not data.get("data"):
                data = {"data": {}}
                for j, mid in enumerate(chunk):
                    single = _gql(_build_batch_query([mid]))
                    if single and single.get("data") and single["data"].get("m0"):
                        data["data"][f"m{j}"] = single["data"]["m0"]
                    time.sleep(0.5)
        except Exception:
            data = {"data": {}}
            for j, mid in enumerate(chunk):
                try:
                    single = _gql(_build_batch_query([mid]))
                    if single and single.get("data") and single["data"].get("m0"):
                        data["data"][f"m{j}"] = single["data"]["m0"]
                except Exception:
                    pass
                time.sleep(0.5)

        d_obj = data.get("data") or {}
        for j, mid in enumerate(chunk):
            media = d_obj.get(f"m{j}") or {}
            nodes = ((media.get("reviews") or {}).get("nodes") or [])
            rows: List[Dict[str, Any]] = []
            for n in nodes:
                raw_sc = n.get("score")
                u = n.get("user") or {}
                uname = str(u.get("name") or "").strip()
                if not uname or raw_sc is None or float(raw_sc) <= 0.0:
                    continue
                sc_10 = round(max(1.0, min(10.0, float(raw_sc) / 10.0)), 2)
                al_key = f"al:{uname.lower()}"
                stats = ((u.get("statistics") or {}).get("anime") or {})
                u_cnt = int(stats.get("count") or 0)
                u_ms = float(stats.get("meanScore") or 0.0)
                if u_cnt >= 10 and 10.0 <= u_ms <= 100.0:
                    raw_user_means[al_key] = round(u_ms / 10.0, 4)
                    user_counts[al_key] = u_cnt
                ts = n.get("createdAt")
                date_s = (
                    datetime.datetime.fromtimestamp(int(ts), tz=datetime.timezone.utc).strftime("%Y-%m-%d")
                    if ts
                    else ""
                )
                rows.append({
                    "username": al_key,
                    "score": sc_10,
                    "rating": sc_10,
                    "date": date_s,
                    "helpful_count": int(n.get("rating") or 0),
                    "text": str(n.get("summary") or "")[:400],
                    "source": "anilist_graphql",
                })
            reviews_by_mal[str(mid)] = rows

        if (i // batch_size + 1) % 5 == 0 or i + batch_size >= len(targets):
            print(
                f"  Batch {i // batch_size + 1}/{(len(targets) + batch_size - 1) // batch_size}: "
                f"{len(reviews_by_mal)} titles, {len(raw_user_means)} author baselines"
            )
        time.sleep(0.95)

    # Merge newly fetched raw AniList author means (shifted to MAL 7.5149) without clobbering existing baselines
    al_vals = sorted(raw_user_means.values())
    al_global_mean = (sum(al_vals) / float(len(al_vals))) if al_vals else float(prev.get("al_global_author_mean") or 7.0974)
    mal_ref_mean = 7.5149
    scale_shift = mal_ref_mean - al_global_mean
    aligned_user_means: Dict[str, float] = dict(existing_user_means)
    for uk, mv in raw_user_means.items():
        if uk not in aligned_user_means:
            aligned_user_means[uk] = round(max(1.0, min(10.0, mv + scale_shift)), 4)

    total_revs = sum(len(v) for v in reviews_by_mal.values())
    out = dict(prev)
    out.update({
        "source": "anilist_graphql",
        "al_global_author_mean": round(al_global_mean, 4),
        "mal_ref_mean": mal_ref_mean,
        "scale_shift_applied": round(scale_shift, 4),
        "reviews_by_mal": reviews_by_mal,
        "user_means": aligned_user_means,
        "user_counts": user_counts,
    })
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(
        f"Done! {len(reviews_by_mal)} titles, {total_revs} authored reviews, "
        f"{len(aligned_user_means)} zero-drift author baselines (al_mean={al_global_mean:.3f}, shift={scale_shift:+.3f})"
    )


if __name__ == "__main__":
    main()
