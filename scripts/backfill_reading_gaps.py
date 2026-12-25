"""
Targeted polite backfill for Reading Edition coverage gaps:
  - Shikimori batched /api/mangas?ids=... for missing RU Cyrillic titles & missing Shikimori scores
  - Bangumi books (type=1) matching on authentic native titles for manhwa / manhua / light_novel / manga
  - Re-scores public/data/reading_catalog.json and reading_manifest.json atomically.

Zero synthetic scores/votes/titles. Stops cleanly on HTTP 403/429.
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
UA = "AnimeTop/1.20 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _http_json(url: str, data: Optional[bytes] = None, headers: Optional[Dict[str, str]] = None, timeout: int = 20) -> Any:
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _norm(s: str) -> str:
    return re.sub(r"[\s\-:：!！?？・〜~()（）\[\]【】『』「」/／'\".,。、]+", "", (s or "").lower())


def _bgm_book(keywords: List[str]) -> Optional[Dict[str, Any]]:
    for kw in keywords:
        kw_s = (kw or "").strip()
        if len(kw_s) < 2:
            continue
        payload = json.dumps({"keyword": kw_s, "filter": {"type": [1]}}).encode("utf-8")
        try:
            res = _http_json("https://api.bgm.tv/v0/search/subjects", data=payload, headers={"Content-Type": "application/json"}, timeout=18)
            rows = res.get("data") or []
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                return {"__blocked__": True}
            continue
        except Exception:
            continue
        nk = _norm(kw_s)
        best = None
        for r in rows[:6]:
            nm = _norm(str(r.get("name") or ""))
            ncn = _norm(str(r.get("name_cn") or ""))
            if nk and ((nm and (nk == nm or nk in nm or nm in nk)) or (ncn and (nk == ncn or nk in ncn or ncn in nk))):
                best = r
                break
        if not best:
            continue
        rt = best.get("rating") or {}
        sc = float(rt.get("score") or 0)
        votes = int(rt.get("total") or 0)
        if sc > 0 and votes >= 15:
            return {"score": round(sc, 2), "votes": votes, "bgm_id": best.get("id")}
    return None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw_cache: Dict[str, Any] = json.load(open(RAW_CACHE_PATH, encoding="utf-8")) if os.path.exists(RAW_CACHE_PATH) else {}
    shiki_cache: Dict[str, Any] = dict(raw_cache.get("shikimori") or {})
    bgm_cache: Dict[str, Any] = dict(raw_cache.get("bangumi") or {})
    items: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8"))

    # 1. Shikimori batched RU + score backfill for titles with mal_id missing RU or Shikimori
    need_shiki = sorted({
        str(x["mal_id"])
        for x in items
        if x.get("mal_id")
        and str(x["mal_id"]).isdigit()
        and (not str(x["id"]).startswith("wn_"))
        and (not x.get("ru") or "shikimori" not in (x.get("observed_platforms") or []))
    })
    sh_ru_added = 0
    sh_sc_added = 0
    print(f"Reading gap backfill: Shikimori manga batch for {len(need_shiki)} IDs...", flush=True)
    for i in range(0, len(need_shiki), 45):
        chunk = need_shiki[i : i + 45]
        try:
            rows = _http_json(f"https://shikimori.one/api/mangas?ids={','.join(chunk)}&limit=50")
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [WARN] Shikimori HTTP {he.code} — stopping batch politely.")
                break
            continue
        except Exception as exc:
            print(f"  [WARN] Shikimori batch error: {exc}")
            continue
        if isinstance(rows, list):
            for row in rows:
                mid = str(row.get("id") or "")
                if not mid.isdigit():
                    continue
                ru_val = str(row.get("russian") or "").strip()
                sc = float(row.get("score") or 0)
                ent = dict(shiki_cache.get(mid) or {})
                if ru_val and _CYR_RE.search(ru_val) and not ent.get("russian"):
                    ent["russian"] = ru_val
                    sh_ru_added += 1
                if sc > 0 and not ent.get("score"):
                    ent["score"] = round(sc, 2)
                    sh_sc_added += 1
                shiki_cache[mid] = ent
        time.sleep(0.8)

    # Also apply newly found Shikimori RU/scores into items
    for it in items:
        mid = str(it.get("mal_id") or "")
        if not mid or str(it["id"]).startswith("wn_"):
            continue
        sh_ent = shiki_cache.get(mid)
        if isinstance(sh_ent, dict):
            if not it.get("ru") and sh_ent.get("russian") and _CYR_RE.search(str(sh_ent["russian"])):
                it["ru"] = str(sh_ent["russian"]).strip()
            if sh_ent.get("score") and "shikimori" not in (it.get("platforms") or {}):
                sh_plats = dict(it.get("platforms") or {})
                sh_plats["shikimori"] = {"score": float(sh_ent["score"]), "votes": int(sh_ent.get("votes") or 0)}
                it["platforms"] = sh_plats

    # 2. Polite Bangumi book backfill for missing manhwa/manhua/light_novel/manga
    need_bgm = [
        x for x in items
        if "bangumi" not in (x.get("platforms") or {})
        and not str(x["id"]).startswith("wn_")
        and str(x["id"]) not in bgm_cache
    ]
    # Also retry prior misses ONLY with native title for manhua/manhwa where keyword differs
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-retry", action="store_true", help="Skip Bangumi native-title retries for previously missed entries")
    ap.add_argument("--skip-bangumi", action="store_true", help="Skip Bangumi book requests completely")
    args = ap.parse_args()
    retry_bgm = [] if (args.skip_retry or args.skip_bangumi) else [
        x for x in items
        if "bangumi" not in (x.get("platforms") or {})
        and not str(x["id"]).startswith("wn_")
        and isinstance(bgm_cache.get(str(x["id"])), dict)
        and bgm_cache[str(x["id"])].get("miss")
        and x.get("reading_category") in ("manhua", "manhwa", "light_novel")
        and x.get("native")
    ][:120] if not args.skip_retry else []
    bgm_targets = [] if args.skip_bangumi else (need_bgm + retry_bgm)
    print(f"Reading gap backfill: Bangumi type=1 for {len(bgm_targets)} titles (new={len(need_bgm)}, retry_native={len(retry_bgm)})...", flush=True)
    bgm_added = 0
    for idx, it in enumerate(bgm_targets, 1):
        kws = [str(it.get("native") or ""), str(it.get("en") or ""), str(it.get("romaji") or "")]
        res = _bgm_book(kws)
        if isinstance(res, dict) and res.get("__blocked__"):
            print(f"  [WARN] Bangumi rate-limited at {idx}/{len(bgm_targets)} — stopping politely.")
            break
        rid_s = str(it["id"])
        if res and res.get("score"):
            bgm_cache[rid_s] = res
            bg_plats: Dict[str, Any] = dict(it.get("platforms") or {})
            bg_plats["bangumi"] = {"score": float(res["score"]), "votes": int(res.get("votes") or 0)}
            it["platforms"] = bg_plats
            bgm_added += 1
        else:
            bgm_cache[rid_s] = {"miss": True}
        if idx % 25 == 0 or idx == len(bgm_targets):
            print(f"  Bangumi {idx}/{len(bgm_targets)}: +{bgm_added} matched", flush=True)
        time.sleep(0.35)

    # Save raw cache & re-score
    raw_cache["shikimori"] = shiki_cache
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
    print(f"[OK] Reading gaps updated (Shiki RU +{sh_ru_added}, Shiki score +{sh_sc_added}, Bangumi +{bgm_added}). Manifest: {manifest}", flush=True)


if __name__ == "__main__":
    main()
