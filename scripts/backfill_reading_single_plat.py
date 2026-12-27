"""
Targeted polite Bangumi type=1 retry for the 106 single-platform Reading Edition titles
whose full subtitle-laden native title previously missed (e.g. Ascendance of a Bookworm parts,
tilde/wave-dash subtitles, Korean/Chinese titles). Uses strict core-title matching + votes >= 15.
Zero synthetic scores. Stops cleanly on HTTP 403/429.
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
UA = "AnimeTop/1.31 (+https://github.com/ArtemChik103/animetop)"


def _norm(s: str) -> str:
    return re.sub(r"[\s\-:：!！?？・〜~()（）\[\]【】『』「」/／'\".,。、]+", "", (s or "").lower())


def _core_candidates(item: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    seen: set[str] = set()
    for raw in (item.get("native"), item.get("romaji"), item.get("en")):
        s = str(raw or "").strip()
        if len(s) < 2:
            continue
        variants = [
            re.split(r"[～~「『\(（:]", s, maxsplit=1)[0].strip(),
            re.split(r"\s+-\s+|\s+Part\s+\d|\s+Season\s+\d", s, maxsplit=1, flags=re.I)[0].strip(),
            s,
        ]
        for v in variants:
            nv = _norm(v)
            if len(nv) >= 2 and nv not in seen:
                seen.add(nv)
                out.append(v)
    return out[:4]


def _query_bgm(kw: str) -> Optional[Dict[str, Any]]:
    payload = json.dumps({"keyword": kw, "filter": {"type": [1]}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.bgm.tv/v0/search/subjects",
        data=payload,
        headers={"User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=18) as r:
            rows = (json.loads(r.read().decode("utf-8"))).get("data") or []
    except urllib.error.HTTPError as he:
        if he.code in (403, 429):
            return {"__blocked__": True}
        return None
    except Exception:
        return None

    nk = _norm(kw)
    if len(nk) < 2:
        return None
    for row in rows[:8]:
        nm = _norm(str(row.get("name") or ""))
        ncn = _norm(str(row.get("name_cn") or ""))
        matched = False
        for target in (nm, ncn):
            if not target:
                continue
            if nk == target:
                matched = True
                break
            # Strict substring match only when core length ratio is high (avoid generic short collisions)
            short_l, long_l = min(len(nk), len(target)), max(len(nk), len(target))
            if short_l >= 4 and (nk in target or target in nk) and (short_l / long_l) >= 0.55:
                matched = True
                break
        if not matched:
            continue
        rt = row.get("rating") or {}
        sc = float(rt.get("score") or 0.0)
        votes = int(rt.get("total") or 0)
        if sc > 0 and votes >= 15:
            return {"score": round(sc, 2), "votes": votes, "bgm_id": row.get("id")}
    return None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.load(open(RAW_CACHE_PATH, encoding="utf-8"))
    bgm_cache = dict(raw.get("bangumi") or {})
    items: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8"))

    targets = [
        x for x in items
        if len(x.get("observed_platforms") or []) < 2
        and "bangumi" not in (x.get("observed_platforms") or [])
    ]
    print(f"Targeted Bangumi retry for {len(targets)} single-platform Reading titles...", flush=True)
    added = 0
    for idx, it in enumerate(targets, 1):
        rid_s = str(it["id"])
        hit: Optional[Dict[str, Any]] = None
        for kw in _core_candidates(it):
            res = _query_bgm(kw)
            if isinstance(res, dict) and res.get("__blocked__"):
                print(f"  [WARN] Bangumi HTTP block at {idx}/{len(targets)} — stopping politely.", flush=True)
                hit = {"__blocked__": True}
                break
            if res and res.get("score"):
                hit = res
                break
            time.sleep(0.28)
        if isinstance(hit, dict) and hit.get("__blocked__"):
            break
        if hit and hit.get("score"):
            bgm_cache[rid_s] = hit
            plats = dict(it.get("platforms") or {})
            plats["bangumi"] = {"score": float(hit["score"]), "votes": int(hit["votes"])}
            it["platforms"] = plats
            added += 1
        if idx % 20 == 0 or idx == len(targets):
            print(f"  [{idx}/{len(targets)}] +{added} new Bangumi matches", flush=True)
        time.sleep(0.35)

    if added == 0:
        print("[OK] No new Bangumi matches on single-platform tail.", flush=True)
        return

    raw["bangumi"] = bgm_cache
    with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False)
    os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    scored = score_reading_catalog(items)
    cat_counts = {c: sum(1 for x in scored if x["reading_category"] == c) for c in READING_CATEGORIES}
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
    print(f"[OK] Added +{added} Bangumi Reading matches! multi_platform={manifest['multi_platform_titles']}/{len(scored)}", flush=True)


if __name__ == "__main__":
    main()
