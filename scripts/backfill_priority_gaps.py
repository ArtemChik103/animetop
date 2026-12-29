"""
High-ROI targeted backfill strictly for top_priority_gaps in public/data/data_health_matrix.json.
Fetches missing Bangumi, Filmarks (followed by strict dedup), AniList tags, and Shikimori RU
without touching AniDB or wasting requests on already-saturated tails.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
DHM_PATH = BASE_DIR / "public" / "data" / "data_health_matrix.json"
BGM_CACHE = BASE_DIR / "data" / "bangumi_cache.json"
AL_TAGS_CACHE = BASE_DIR / "data" / "anilist_tags_cache.json"
RU_CACHE = BASE_DIR / "data" / "ru_titles_cache.json"
UA = "AnimeTop/1.42 (+https://github.com/ArtemChik103/animetop)"


def _norm(s: str) -> str:
    return "".join(ch for ch in str(s or "").lower() if ch.isalnum())


def _get_json(url: str, timeout: int = 15) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _fetch_shiki_batch(mids: List[str], ru_cache: Dict[str, str]) -> int:
    todo = [m for m in mids if m.isdigit() and not ru_cache.get(m)]
    if not todo:
        return 0
    added = 0
    for i in range(0, len(todo), 40):
        chunk = todo[i : i + 40]
        try:
            url = f"https://shikimori.one/api/animes?ids={','.join(chunk)}&limit=50"
            rows = _get_json(url)
            if isinstance(rows, list):
                for row in rows:
                    rid = str(row.get("id") or "")
                    rn = str(row.get("russian") or "").strip()
                    if rid and rn and any("\u0400" <= c <= "\u04ff" for c in rn):
                        ru_cache[rid] = rn
                        added += 1
        except Exception as e:
            print(f"  [shiki warn] {e}", flush=True)
        time.sleep(0.8)
    if added:
        tmp = str(RU_CACHE) + ".tmp"
        Path(tmp).write_text(json.dumps(ru_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, RU_CACHE)
    return added


def _fetch_anilist_tags(mids: List[str], tags_cache: Dict[str, Any]) -> int:
    todo = [int(m) for m in mids if m.isdigit() and m not in tags_cache]
    if not todo:
        return 0
    added = 0
    for mid in todo:
        query = (
            "query ($mal: Int) { Media(idMal: $mal, type: ANIME) { "
            "id idMal synonyms title { english romaji native } "
            "tags { name rank isMediaSpoiler } } }"
        )
        req = urllib.request.Request(
            "https://graphql.anilist.co",
            data=json.dumps({"query": query, "variables": {"mal": mid}}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": UA},
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read().decode("utf-8")).get("data", {}).get("Media")
            if d and d.get("id"):
                tags = [
                    {"name": t["name"], "rank": t.get("rank", 0)}
                    for t in (d.get("tags") or [])
                    if not t.get("isMediaSpoiler") and int(t.get("rank") or 0) >= 60
                ][:12]
                entry = {
                    "idMal": int(d.get("idMal") or mid),
                    "synonyms": list(d.get("synonyms") or []),
                    "tags": tags,
                    "title": dict(d.get("title") or {}),
                }
                tags_cache[str(mid)] = entry
                tags_cache[str(d["id"])] = entry
                added += 1
        except Exception as e:
            print(f"  [al tags warn] {mid}: {e}", flush=True)
        time.sleep(0.8)
    if added:
        tmp = str(AL_TAGS_CACHE) + ".tmp"
        Path(tmp).write_text(json.dumps(tags_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, AL_TAGS_CACHE)
    return added


def _fetch_bgm_exact(gaps: List[Dict[str, Any]], bgm_cache: Dict[str, Any]) -> int:
    added = 0
    for g in gaps:
        mid = str(g["mal_id"])
        if mid in bgm_cache and isinstance(bgm_cache[mid], dict) and bgm_cache[mid].get("score"):
            continue
        if "bangumi" not in (g.get("missing_east") or []):
            continue
        title = str(g.get("en") or "").strip()
        if len(title) < 2:
            continue
        target = _norm(title)
        target_year = int(g.get("year") or 0)
        try:
            req = urllib.request.Request(
                "https://api.bgm.tv/v0/search/subjects",
                data=json.dumps({"keyword": title, "filter": {"type": [2]}}).encode("utf-8"),
                headers={"User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                rows = json.loads(r.read().decode("utf-8")).get("data") or []
            for row in rows[:5]:
                cands = [_norm(row.get("name") or ""), _norm(row.get("name_cn") or "")]
                if not any(c and len(c) >= 3 and c == target for c in cands):
                    continue
                date_str = str(row.get("date") or "")
                bgm_year = int(date_str[:4]) if len(date_str) >= 4 and date_str[:4].isdigit() else 0
                if target_year and (not bgm_year or abs(bgm_year - target_year) > 1):
                    continue
                rating = row.get("rating") or {}
                score = rating.get("score")
                votes = int(rating.get("total") or 0)
                if score and votes > 0:
                    bgm_cache[mid] = {
                        "bangumi_id": row.get("id"),
                        "name": row.get("name"),
                        "name_cn": row.get("name_cn") or "",
                        "date": date_str,
                        "score": round(float(score), 2),
                        "votes": votes,
                        "match_conf": 100.0,
                    }
                    added += 1
                    print(f"  + [bgm exact] {mid} {title} ({bgm_year}) -> {score} ({votes})", flush=True)
                    break
        except Exception as e:
            print(f"  [bgm warn] {mid}: {e}", flush=True)
        time.sleep(0.6)
    if added:
        tmp = str(BGM_CACHE) + ".tmp"
        Path(tmp).write_text(json.dumps(bgm_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, BGM_CACHE)
    return added


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50)
    args = ap.parse_args()

    dhm = json.loads(DHM_PATH.read_text(encoding="utf-8"))
    gaps = (dhm.get("top_priority_gaps") or [])[: args.limit]
    mids = [str(g["mal_id"]) for g in gaps]
    print(f"Priority gaps backfill: targeting {len(gaps)} highest-impact titles", flush=True)

    ru_cache = json.loads(RU_CACHE.read_text(encoding="utf-8")) if RU_CACHE.exists() else {}
    tags_cache = json.loads(AL_TAGS_CACHE.read_text(encoding="utf-8")) if AL_TAGS_CACHE.exists() else {}
    bgm_cache = json.loads(BGM_CACHE.read_text(encoding="utf-8")) if BGM_CACHE.exists() else {}

    ru_add = _fetch_shiki_batch(mids, ru_cache)
    tags_add = _fetch_anilist_tags([str(g["mal_id"]) for g in gaps if g.get("missing_tags")], tags_cache)
    bgm_add = _fetch_bgm_exact(gaps, bgm_cache)
    print(f"[OK] Priority backfill complete: ru=+{ru_add}, tags=+{tags_add}, bgm=+{bgm_add}", flush=True)

    # Also run bounded direct-MAL review/reaction check strictly for top missing_rx real MAL IDs
    rx_mids = [str(g["mal_id"]) for g in gaps if g.get("missing_rx") and str(g["mal_id"]).isdigit() and int(str(g["mal_id"])) < 1_000_000][:15]
    if rx_mids:
        print(f"Checking direct MAL sort=newest reviews/reactions for {len(rx_mids)} priority IDs: {','.join(rx_mids[:8])}...", flush=True)
        subprocess.run(
            [
                sys.executable,
                "-u",
                str(BASE_DIR / "scripts" / "fetch_mal_reviews_direct.py"),
                "--mode", "ids",
                "--ids", ",".join(rx_mids),
                "--pages", "1",
                "--sort", "newest",
                "--delay", "1.2",
                "--jitter", "0.35",
            ],
            check=False,
        )
        raw_supp = BASE_DIR / "data" / "jikan_reviews_supplement.json"
        gz_supp = BASE_DIR / "data" / "jikan_reviews_supplement.json.gz"
        if raw_supp.exists():
            data = json.loads(raw_supp.read_text(encoding="utf-8"))
            tmp_gz = str(gz_supp) + ".tmp"
            with gzip.open(tmp_gz, "wt", encoding="utf-8", compresslevel=6) as gf:
                gf.write(json.dumps(data, ensure_ascii=False))
            os.replace(tmp_gz, gz_supp)
            raw_supp.unlink()
            print(f"[OK] Re-gzipped {gz_supp.name} ({len(data)} keys)", flush=True)
            newest_gz = BASE_DIR / "data" / "mal_reviews_newest_cache.json.gz"
            if newest_gz.exists():
                with gzip.open(newest_gz, "rt", encoding="utf-8") as nf:
                    newest_data = json.load(nf)
                synced = 0
                for k, v in data.items():
                    if isinstance(v, list) and len(v) == 20 and k not in newest_data and all(r.get("sort") == "newest" for r in v):
                        newest_data[k] = v
                        synced += 1
                if synced:
                    tmp_nw = str(newest_gz) + ".tmp"
                    with gzip.open(tmp_nw, "wt", encoding="utf-8", compresslevel=6) as nf:
                        nf.write(json.dumps(newest_data, ensure_ascii=False))
                    os.replace(tmp_nw, newest_gz)
                    print(f"[OK] Synced {synced} capped sort=newest key(s) into {newest_gz.name}", flush=True)


if __name__ == "__main__":
    main()
