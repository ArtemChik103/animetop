"""
Polite Shikimori title-search backfill for Reading Edition entries missing `mal_id`
(primarily CN manhua & LN/manhwa entries from AniList lacking `idMal`).

Uses strict normalized exact/core matching (ratio >= 0.88 or exact normalized equality),
stops cleanly on HTTP 403/429, saves raw hits into data/reading_raw_cache.json["shiki_id_search"],
attaches real `mal_id`, authentic Cyrillic `ru` title, and Shikimori score/votes (zero synthetic!).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))
from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

RAW_CACHE_PATH = BASE_DIR / "data" / "reading_raw_cache.json"
OUT_DATA_PATH = BASE_DIR / "data" / "reading_catalog.json"
OUT_PUB_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
OUT_MANIFEST_PATH = BASE_DIR / "public" / "data" / "reading_manifest.json"
UA = "AnimeTop/1.46 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]+", "", (s or "").lower())


def _is_strict_match(cand_names: List[str], row: Dict[str, Any]) -> bool:
    row_names = [
        _norm(str(row.get("name") or "")),
        _norm(str(row.get("russian") or "")),
    ]
    for cn in cand_names:
        if len(cn) < 4:
            continue
        for rn in row_names:
            if not rn:
                continue
            if cn == rn:
                return True
            short_l, long_l = min(len(cn), len(rn)), max(len(cn), len(rn))
            if short_l >= 8 and (cn in rn or rn in cn) and (short_l / long_l) >= 0.88:
                return True
    return False


def _search_shiki(query: str, endpoint: str) -> List[Dict[str, Any]]:
    url = f"https://shikimori.one/api/{endpoint}?search={urllib.parse.quote(query)}&limit=8"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=18) as r:
        data = json.loads(r.read().decode("utf-8"))
        return data if isinstance(data, list) else []


def _fetch_detail(mal_id: str, endpoint: str) -> Optional[Dict[str, Any]]:
    url = f"https://shikimori.one/api/{endpoint}/{mal_id}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=18) as r:
        data = json.loads(r.read().decode("utf-8"))
        return data if isinstance(data, dict) else None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=80)
    ap.add_argument("--delay", type=float, default=0.85)
    args = ap.parse_args()

    raw_cache: Dict[str, Any] = json.loads(RAW_CACHE_PATH.read_text(encoding="utf-8")) if RAW_CACHE_PATH.exists() else {}
    checked: Dict[str, Any] = dict(raw_cache.get("shiki_id_search") or {})
    items: List[Dict[str, Any]] = json.loads(OUT_PUB_PATH.read_text(encoding="utf-8"))
    existing_mids = {str(it.get("mal_id")) for it in items if it.get("mal_id")}

    todo = [
        it for it in items
        if not it.get("mal_id") and str(it["id"]) not in checked
    ]
    # Prioritize popular items and light_novel/manhwa/manga before long-tail manhua
    cat_prio = {"manga": 0, "light_novel": 1, "manhwa": 2, "manhua": 3, "web_novel": 4}
    todo.sort(key=lambda x: (cat_prio.get(str(x.get("reading_category")), 5), -int(x.get("popularity") or 0)))
    todo = todo[: max(0, args.limit)]
    print(f"Shikimori Reading mal_id search: cached={len(checked)}, targeting={len(todo)}...", flush=True)

    hits = 0
    ru_added = 0
    for idx, it in enumerate(todo, 1):
        rid = str(it["id"])
        cat = str(it.get("reading_category") or "manga")
        endpoint = "ranobe" if cat in ("light_novel", "web_novel") else "mangas"
        queries = [q for q in (str(it.get("en") or "").strip(), str(it.get("romaji") or "").strip()) if len(q) >= 3]
        cand_norms = list({_norm(q) for q in (it.get("en"), it.get("romaji"), it.get("native")) if q})
        matched_row: Optional[Dict[str, Any]] = None
        blocked = False

        for q in queries[:2]:
            try:
                rows = _search_shiki(q, endpoint)
            except urllib.error.HTTPError as he:
                if he.code in (403, 429):
                    print(f"  [WARN] Shikimori HTTP {he.code} — stopping politely.", flush=True)
                    blocked = True
                    break
                rows = []
            except Exception:
                rows = []
            for row in rows:
                mid_c = str(row.get("id") or "")
                if not mid_c.isdigit() or mid_c in existing_mids:
                    continue
                if _is_strict_match(cand_norms, row):
                    matched_row = row
                    break
            time.sleep(max(0.75, float(args.delay)))
            if matched_row:
                break
        if blocked:
            break

        if matched_row:
            mid = str(matched_row["id"])
            ru_raw = str(matched_row.get("russian") or "").strip()
            ru = ru_raw if _CYR_RE.search(ru_raw) else ""
            sc = float(matched_row.get("score") or 0.0)
            votes = 0
            try:
                det = _fetch_detail(mid, endpoint)
                if det:
                    votes = sum(int(x.get("value") or 0) for x in (det.get("rates_scores_stats") or []))
                    if sc <= 0:
                        sc = float(det.get("score") or 0.0)
                time.sleep(max(0.75, float(args.delay)))
            except Exception:
                pass
            checked[rid] = {"mal_id": mid, "ru": ru, "score": round(sc, 2) if sc > 0 else 0.0, "votes": votes, "endpoint": endpoint}
            it["mal_id"] = mid
            existing_mids.add(mid)
            if not it.get("ru") and ru:
                it["ru"] = ru
                ru_added += 1
            if sc > 0:
                plats = dict(it.get("platforms") or {})
                if "shikimori" not in plats:
                    plats["shikimori"] = {"score": round(sc, 2), "votes": votes}
                    it["platforms"] = plats
            hits += 1
            print(f"  [{idx}/{len(todo)}] MATCH {it.get('en')[:34]} -> mal_id={mid} sc={sc:.2f} votes={votes} ru={'Y' if ru else 'N'}", flush=True)
        else:
            checked[rid] = {"miss": True}
            if idx % 20 == 0 or idx == len(todo):
                print(f"  [{idx}/{len(todo)}] checked (hits={hits}, ru+={ru_added})", flush=True)

        if idx % 15 == 0:
            raw_cache["shiki_id_search"] = checked
            tmp_r = RAW_CACHE_PATH.with_suffix(".json.tmp")
            tmp_r.write_text(json.dumps(raw_cache, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp_r, RAW_CACHE_PATH)

    raw_cache["shiki_id_search"] = checked
    tmp_r = RAW_CACHE_PATH.with_suffix(".json.tmp")
    tmp_r.write_text(json.dumps(raw_cache, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_r, RAW_CACHE_PATH)

    if hits > 0:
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
        for p in (OUT_DATA_PATH, OUT_PUB_PATH):
            tmp = p.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(scored, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            os.replace(tmp, p)
        tmp_m = OUT_MANIFEST_PATH.with_suffix(".json.tmp")
        tmp_m.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_m, OUT_MANIFEST_PATH)
    print(f"[OK] Shikimori Reading mal_id search done: +{hits} matches, +{ru_added} RU (total cached={len(checked)})", flush=True)


if __name__ == "__main__":
    main()
