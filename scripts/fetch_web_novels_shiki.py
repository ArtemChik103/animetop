"""
Augments Reading Edition with real novel / web-novel records from Shikimori /api/ranobe
(covering CN/KR/JP web novels & prose novels absent from AniList format:NOVEL, such as
Lord of Mysteries / Guimi Zhi Zhu, Omniscient Reader's Viewpoint, Three Days of Happiness,
Hyouka / Koten-bu, and Legend of the Galactic Heroes).

Saves raw entries into data/reading_raw_cache.json["shiki_web_novels"], downloads authentic
covers into public/posters_reading/shiki_<mal_id>.jpg, cross-links anime adaptations from
public/data/catalog_index.json, and re-scores public/data/reading_catalog.json + reading_manifest.json.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import urllib.request
from typing import Any, Dict, List

from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

RAW_CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
ANIME_CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
POSTERS_DIR = os.path.join(BASE_DIR, "public", "posters_reading")
OUT_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
OUT_PUB_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "reading_manifest.json")

UA = "AnimeTop/1.17 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _get_json(url: str, timeout: int = 22) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=3, help="Pages per sort order (50 rows/page)")
    ap.add_argument("--max-new", type=int, default=0, help="Optional cap on newly added web novels (0 = all found)")
    ap.add_argument("--min-score", type=float, default=6.5, help="Minimum Shikimori score for newly added entries")
    args = ap.parse_args()
    os.makedirs(POSTERS_DIR, exist_ok=True)

    raw_cache: Dict[str, Any] = json.load(open(RAW_CACHE_PATH, encoding="utf-8")) if os.path.exists(RAW_CACHE_PATH) else {}
    rows_by_id: Dict[str, Dict[str, Any]] = dict(raw_cache.get("shiki_web_novels") or {})
    max_pages = max(1, min(12, int(args.pages)))
    for order in ("ranked", "popularity"):
        for page in range(1, max_pages + 1):
            url = f"https://shikimori.one/api/ranobe?kind=novel&order={order}&limit=50&page={page}"
            try:
                rows = _get_json(url)
                if not isinstance(rows, list) or not rows:
                    break
                for r in rows:
                    rid = str(r.get("id") or "")
                    sc = float(r.get("score") or 0)
                    if rid.isdigit() and sc > 0 and rid not in rows_by_id:
                        rows_by_id[rid] = r
                print(f"Shikimori /api/ranobe ({order} p{page}): total unique={len(rows_by_id)}", flush=True)
                if len(rows) < 50:
                    break
            except Exception as exc:
                print(f"WARN {order} p{page}: {exc}", flush=True)
                break
            time.sleep(0.9)

    # Save raw into reading_raw_cache.json
    raw_cache["shiki_web_novels"] = rows_by_id
    with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(raw_cache, f, ensure_ascii=False)
    os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    # Preserve ALL existing entries (including already enriched wn_* rows!) for idempotency
    existing: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8")) if os.path.exists(OUT_PUB_PATH) else []
    base_items = list(existing)
    existing_mal = {str(x.get("mal_id")) for x in base_items if x.get("mal_id")}
    existing_ids = {str(x.get("id")) for x in base_items if x.get("id")}

    # Build anime adaptation matcher by normalized EN / JP / RU title
    anime_cat = json.load(open(ANIME_CATALOG_PATH, encoding="utf-8")) if os.path.exists(ANIME_CATALOG_PATH) else []
    anime_by_title: Dict[str, Dict[str, Any]] = {}
    for a in anime_cat:
        for k in (a.get("en"), a.get("jp")):
            nk = _norm_title(str(k or ""))
            if len(nk) >= 5 and nk not in anime_by_title:
                anime_by_title[nk] = a

    # Map known aliases for canonical masterpieces
    KNOWN_ANIME = {
        "162032": "49818",  # Guimi Zhi Zhu -> Lord of Mysteries
        "6978": "820",      # Ginga Eiyuu Densetsu -> LoGH
        "35513": "12189",   # Koten-bu Series -> Hyouka
        "121781": "32281",  # Shousetsu Kimi no Na wa. -> Your Name.
        "117077": "36098",  # Kimi no Suizou wo Tabetai -> I Want to Eat Your Pancreas
    }
    anime_by_mal = {str(a.get("mal_id") or a.get("id")): a for a in anime_cat}

    added = 0
    covers_ok = 0
    sorted_rows = sorted(rows_by_id.items(), key=lambda kv: -float(kv[1].get("score") or 0.0))
    for rid, r in sorted_rows:
        if rid in existing_mal or f"wn_{rid}" in existing_ids:
            continue
        if args.max_new > 0 and added >= args.max_new:
            break
        sc = float(r.get("score") or 0)
        if sc < float(args.min_score):
            continue
        name = str(r.get("name") or "").strip()
        ru_raw = str(r.get("russian") or "").strip()
        ru = ru_raw if _CYR_RE.search(ru_raw) else ""
        status_map = {"released": "FINISHED", "ongoing": "RELEASING", "paused": "HIATUS", "discontinued": "CANCELLED", "anons": "NOT_YET_RELEASED"}
        status = status_map.get(str(r.get("status") or "").lower(), "FINISHED")
        aired_on = str(r.get("aired_on") or "")
        year = int(aired_on[:4]) if len(aired_on) >= 4 and aired_on[:4].isdigit() else None

        # Download authentic cover from Shikimori
        img_rel = ((r.get("image") or {}).get("original")) or ""
        poster_path = ""
        if img_rel:
            img_url = "https://shikimori.one" + img_rel if img_rel.startswith("/") else img_rel
            out_jpg = os.path.join(POSTERS_DIR, f"shiki_{rid}.jpg")
            if not (os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 1500):
                try:
                    raw_bytes = urllib.request.urlopen(urllib.request.Request(img_url, headers={"User-Agent": UA}), timeout=18).read()
                    Image.open(io.BytesIO(raw_bytes)).convert("RGB").save(out_jpg, "JPEG", quality=88, optimize=True)
                except Exception:
                    pass
            if os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 1500:
                poster_path = f"/posters_reading/shiki_{rid}.jpg"
                covers_ok += 1

        # Match anime adaptation
        anime_adapt = None
        hit = anime_by_mal.get(KNOWN_ANIME.get(rid, "")) or anime_by_title.get(_norm_title(name))
        if hit:
            rc = hit.get("cqi_rank")
            anime_adapt = {
                "mal_id": str(hit.get("mal_id") or hit.get("id")),
                "en": str(hit.get("en") or ""),
                "ru": str(hit.get("ru") or ""),
                "cqi_rank": round(float(rc) if rc is not None else float(hit.get("cqi") or 0.0), 3),
                "year": hit.get("year"),
            }

        # Keep vote/popularity counters strictly 0 when Shikimori list endpoint omits them
        base_items.append({
            "id": f"wn_{rid}",
            "anilist_id": None,
            "mal_id": rid,
            "en": name,
            "romaji": name,
            "ru": ru,
            "native": "",
            "country": "CN" if "guimi" in name.lower() or "zhu" in name.lower() else ("KR" if "omniscient" in name.lower() or "solo" in name.lower() else "JP"),
            "format": "NOVEL",
            "source": "WEB_NOVEL",
            "is_web_novel": True,
            "status": status,
            "chapters": int(r.get("chapters") or 0) or None,
            "volumes": int(r.get("volumes") or 0) or None,
            "year": year,
            "popularity": 0,
            "favourites": 0,
            "genres": ["Novel", "Web Novel"],
            "tags_top": ["Web Novel"],
            "status_dist": {},
            "platforms": {
                "shikimori": {"score": round(sc, 2), "votes": 0},
            },
            "poster": poster_path,
            "anime_adaptation": anime_adapt,
        })
        added += 1

    # Re-score cleanly across all 5 categories
    scored = score_reading_catalog(base_items)
    cat_counts: Dict[str, int] = {c: 0 for c in READING_CATEGORIES}
    for x in scored:
        cat_counts[x["reading_category"]] = cat_counts.get(x["reading_category"], 0) + 1
    manifest = {
        "total_titles": len(scored),
        "categories": cat_counts,
        "linked_anime_adaptations": sum(1 for x in scored if x.get("anime_adaptation")),
        "multi_platform_titles": sum(1 for x in scored if len(x.get("observed_platforms") or []) >= 2),
        "with_bangumi": sum(1 for x in scored if "bangumi" in (x.get("observed_platforms") or [])),
        "with_mangadex": sum(1 for x in scored if "mangadex" in (x.get("observed_platforms") or [])),
        "with_shikimori": sum(1 for x in scored if "shikimori" in (x.get("observed_platforms") or [])),
        "with_ru": sum(1 for x in scored if x.get("ru")),
    }
    for p in (OUT_DATA_PATH, OUT_PUB_PATH):
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(scored, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(p + ".tmp", p)
    with open(OUT_MANIFEST_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    os.replace(OUT_MANIFEST_PATH + ".tmp", OUT_MANIFEST_PATH)
    print(f"[OK] Added {added} real Shikimori novel/web-novel entries (covers={covers_ok}). Manifest: {manifest}")


if __name__ == "__main__":
    main()
