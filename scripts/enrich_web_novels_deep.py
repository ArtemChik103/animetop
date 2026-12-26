"""
Deep enrichment for Reading Edition web novels & prose novels via Shikimori /api/ranobe/{id}
plus Bangumi books (type=1) matching on authentic native Japanese/Chinese titles.

Strictly zero synthetic values:
  - Extracts real Shikimori `rates_scores_stats` sum as observed votes
  - Extracts real `rates_statuses_stats` mapped to AniList-equivalent status_dist (drop_rate / ret_adj)
  - Extracts real `japanese[0]` native title and real `genres`
  - Matches Bangumi book ratings (type=1, votes >= 15) using the real native title
  - Re-scores public/data/reading_catalog.json and reading_manifest.json atomically.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

RAW_CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
OUT_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
OUT_PUB_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "reading_manifest.json")
UA = "AnimeTop/1.19 (+https://github.com/ArtemChik103/animetop)"

_STATUS_MAP = {
    "Запланировано": "PLANNING",
    "Прочитано": "COMPLETED",
    "Читаю": "CURRENT",
    "Брошено": "DROPPED",
    "Отложено": "PAUSED",
    "Planned": "PLANNING",
    "Completed": "COMPLETED",
    "Watching": "CURRENT",
    "Reading": "CURRENT",
    "Dropped": "DROPPED",
    "On Hold": "PAUSED",
}


def _http_json(url: str, data: Optional[bytes] = None, headers: Optional[Dict[str, str]] = None, timeout: int = 20) -> Any:
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _fetch_bangumi_book(kw: str) -> Optional[Dict[str, Any]]:
    if not kw or len(kw.strip()) < 2:
        return None
    payload = json.dumps({"keyword": kw.strip(), "filter": {"type": [1]}}).encode("utf-8")
    try:
        res = _http_json("https://api.bgm.tv/v0/search/subjects", data=payload, headers={"Content-Type": "application/json"}, timeout=20)
        rows = res.get("data") or []
        if not rows:
            return None
        norm_kw = re.sub(r"\s+", "", kw.lower())
        best = None
        for r in rows[:5]:
            nm = re.sub(r"\s+", "", str(r.get("name") or "").lower())
            ncn = re.sub(r"\s+", "", str(r.get("name_cn") or "").lower())
            if norm_kw and (norm_kw in nm or nm in norm_kw or (ncn and (norm_kw in ncn or ncn in norm_kw))):
                best = r
                break
        if not best:
            best = rows[0]
            nm_s = re.sub(r"\s+", "", str(best.get("name") or "").lower())
            if len(set(norm_kw) & set(nm_s)) / max(1, len(set(norm_kw))) < 0.65:
                return None
        rt = best.get("rating") or {}
        sc = float(rt.get("score") or 0)
        votes = int(rt.get("total") or 0)
        if sc > 0 and votes >= 15:
            return {"score": round(sc, 2), "votes": votes, "bgm_id": best.get("id")}
    except Exception:
        return None
    return None


def main() -> None:
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-bangumi", action="store_true")
    args = ap.parse_args()
    raw_cache: Dict[str, Any] = json.load(open(RAW_CACHE_PATH, encoding="utf-8")) if os.path.exists(RAW_CACHE_PATH) else {}
    shiki_det: Dict[str, Any] = dict(raw_cache.get("shiki_ranobe_details") or {})
    bgm_cache: Dict[str, Any] = dict(raw_cache.get("bangumi") or {})

    items: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8"))
    wn_items = [x for x in items if str(x.get("id")).startswith("wn_")]
    print(f"Deep-enriching {len(wn_items)} web novels via Shikimori /api/ranobe/{{id}} + Bangumi...")

    sh_ok = 0
    bgm_ok = 0
    for idx, it in enumerate(wn_items, 1):
        mid = str(it.get("mal_id") or "")
        if not mid.isdigit():
            continue
        det = shiki_det.get(mid)
        if det is None:
            try:
                det = _http_json(f"https://shikimori.one/api/ranobe/{mid}")
                shiki_det[mid] = det
                time.sleep(0.55)
            except urllib.error.HTTPError as he:
                if he.code in (403, 429):
                    print(f"  [WARN] Shikimori HTTP {he.code} — stopping politely.")
                    break
                det = {}
            except Exception:
                det = {}
        if isinstance(det, dict) and det:
            jp_list = det.get("japanese") or []
            native = str(jp_list[0]).strip() if isinstance(jp_list, list) and jp_list else ""
            if native:
                it["native"] = native
            sc_stats = det.get("rates_scores_stats") or []
            real_votes = sum(int(r.get("value") or 0) for r in sc_stats if isinstance(r, dict))
            st_dist: Dict[str, int] = {}
            for r in det.get("rates_statuses_stats") or []:
                if isinstance(r, dict) and r.get("name") in _STATUS_MAP:
                    k_st = _STATUS_MAP[r["name"]]
                    st_dist[k_st] = st_dist.get(k_st, 0) + int(r.get("value") or 0)
            if real_votes > 0:
                plats = dict(it.get("platforms") or {})
                sh_ent = dict(plats.get("shikimori") or {})
                sh_ent["votes"] = real_votes
                plats["shikimori"] = sh_ent
                it["platforms"] = plats
                it["popularity"] = max(int(it.get("popularity") or 0), sum(st_dist.values()))
                sh_ok += 1
            if st_dist:
                it["status_dist"] = st_dist
            genres_raw = [str(g.get("name") or "") for g in (det.get("genres") or []) if isinstance(g, dict) and g.get("name")]
            if genres_raw:
                it["genres"] = genres_raw[:6]
                it["tags_top"] = list(dict.fromkeys(["Web Novel"] + genres_raw[:5]))[:8]

            # Bangumi lookup using authentic native title (or fallback EN/romaji)
            bk = str(it["id"])
            if not args.skip_bangumi and bk not in bgm_cache:
                kw = native or str(it.get("en") or "")
                res = _fetch_bangumi_book(kw)
                bgm_cache[bk] = res or {"miss": True}
                time.sleep(0.4)
            bgm_ent = bgm_cache.get(bk)
            if isinstance(bgm_ent, dict) and bgm_ent.get("score"):
                plats = dict(it.get("platforms") or {})
                plats["bangumi"] = {"score": float(bgm_ent["score"]), "votes": int(bgm_ent.get("votes") or 0)}
                it["platforms"] = plats
                bgm_ok += 1

        if idx % 15 == 0 or idx == len(wn_items):
            print(f"  WN {idx}/{len(wn_items)}: shiki_votes={sh_ok}, bgm_hits={bgm_ok}")

    raw_cache["shiki_ranobe_details"] = shiki_det
    raw_cache["bangumi"] = bgm_cache
    with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(raw_cache, f, ensure_ascii=False)
    os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    scored = score_reading_catalog(items)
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
    for path in (OUT_DATA_PATH, OUT_PUB_PATH):
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(scored, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)
    with open(OUT_MANIFEST_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    os.replace(OUT_MANIFEST_PATH + ".tmp", OUT_MANIFEST_PATH)
    print(f"[OK] Web novels enriched (shiki_votes={sh_ok}, bgm={bgm_ok}). Manifest: {manifest}")


if __name__ == "__main__":
    main()
