"""
Polite MangaDex title-search backfill for Reading Edition entries lacking a mangadex_id UUID
(targets single-platform titles and entries missing Russian Cyrillic titles).
Extracts authentic Bayesian rating (when follows/votes >= 15) and authentic Cyrillic altTitles["ru"].
Strict normalized title similarity matching; stops cleanly on HTTP 403/429.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

RAW_CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
OUT_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
OUT_PUB_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "reading_manifest.json")
UA = "AnimeTop/1.32 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u0400-\u04ff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]+", "", (s or "").lower())


def _extract_ru(attrs: Dict[str, Any]) -> str:
    t = attrs.get("title") or {}
    if isinstance(t, dict) and t.get("ru") and _CYR_RE.search(str(t["ru"])):
        return str(t["ru"]).strip()
    for alt in attrs.get("altTitles") or []:
        if isinstance(alt, dict) and alt.get("ru"):
            cand = str(alt["ru"]).strip()
            if _CYR_RE.search(cand):
                return cand
    return ""


def _http_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def _match_candidates(item: Dict[str, Any], rows: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    targets = {_norm(str(item.get(k) or "")) for k in ("en", "romaji", "native")}
    targets = {t for t in targets if len(t) >= 3}
    for row in rows:
        attrs = row.get("attributes") or {}
        names: set[str] = set()
        t_obj = attrs.get("title") or {}
        if isinstance(t_obj, dict):
            names.update(_norm(str(v)) for v in t_obj.values() if v)
        for alt in attrs.get("altTitles") or []:
            if isinstance(alt, dict):
                names.update(_norm(str(v)) for v in alt.values() if v)
        names = {n for n in names if len(n) >= 3}
        if targets & names:
            return row
    return None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.load(open(RAW_CACHE_PATH, encoding="utf-8"))
    md_cache = dict(raw.get("mangadex") or {})
    items: List[Dict[str, Any]] = json.load(open(OUT_PUB_PATH, encoding="utf-8"))

    # Focus on manga/manhwa/manhua lacking mangadex_id AND lacking either a 2nd platform or RU title (or missing mangadex score with --all-missing)
    all_missing = "--all-missing" in sys.argv
    targets = [
        x for x in items
        if x.get("reading_category") in ("manga", "manhwa", "manhua")
        and not (isinstance(md_cache.get(str(x["id"])), dict) and md_cache[str(x["id"])].get("mangadex_id"))
        and (all_missing or len(x.get("observed_platforms") or []) < 2 or not x.get("ru"))
    ]
    print(f"MangaDex title-search backfill: {len(targets)} manga/manhwa/manhua targets...", flush=True)
    new_md = 0
    new_ru = 0
    found_rows: Dict[str, tuple[str, str]] = {}  # rid -> (uuid, ru)

    for idx, it in enumerate(targets, 1):
        rid_s = str(it["id"])
        q_title = re.split(r"[:：(\[～~]", str(it.get("en") or it.get("romaji") or ""), maxsplit=1)[0].strip()
        if len(q_title) < 3:
            continue
        url = "https://api.mangadex.org/manga?" + urllib.parse.urlencode({"title": q_title, "limit": "5"})
        try:
            payload = _http_json(url)
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [WARN] MangaDex HTTP {he.code} at {idx}/{len(targets)} — stopping politely.", flush=True)
                break
            continue
        except Exception:
            continue
        hit = _match_candidates(it, payload.get("data") or [])
        if hit and hit.get("id"):
            uid = str(hit["id"])
            ru_txt = _extract_ru(hit.get("attributes") or {})
            found_rows[rid_s] = (uid, ru_txt)
        if idx % 20 == 0 or idx == len(targets):
            print(f"  Search [{idx}/{len(targets)}] matched UUIDs={len(found_rows)}", flush=True)
        time.sleep(0.35)

    # Batch-fetch real Bayesian ratings for all newly matched UUIDs (100/request!)
    uids = sorted({u for u, _ in found_rows.values()})
    stats_map: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(uids), 100):
        chunk = uids[i : i + 100]
        s_url = "https://api.mangadex.org/statistics/manga?" + urllib.parse.urlencode([("manga[]", u) for u in chunk])
        try:
            sp = _http_json(s_url)
            for uid, ent in (sp.get("statistics") or {}).items():
                if isinstance(ent, dict):
                    stats_map[uid] = ent
        except Exception:
            break
        if i + 100 < len(uids):
            time.sleep(0.5)

    for it in items:
        rid_s = str(it["id"])
        if rid_s not in found_rows:
            continue
        uid, ru_txt = found_rows[rid_s]
        ent = dict(md_cache.get(rid_s) or {}) if isinstance(md_cache.get(rid_s), dict) else {}
        ent["mangadex_id"] = uid
        if ru_txt and not it.get("ru"):
            it["ru"] = ru_txt
            ent["ru"] = ru_txt
            new_ru += 1
        st = stats_map.get(uid) or {}
        rating_obj = st.get("rating") or {}
        bay = float(rating_obj.get("bayesian") or 0.0)
        follows = int(st.get("follows") or 0)
        if bay > 0 and follows >= 15 and "mangadex" not in (it.get("platforms") or {}):
            ent["score"] = round(bay, 2)
            ent["votes"] = follows
            plats = dict(it.get("platforms") or {})
            plats["mangadex"] = {"score": round(bay, 2), "votes": follows}
            it["platforms"] = plats
            new_md += 1
        md_cache[rid_s] = ent

    if new_md == 0 and new_ru == 0:
        print("[OK] No new MangaDex scores or RU titles added.", flush=True)
        return

    raw["mangadex"] = md_cache
    with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, separators=(",", ":"))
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
    print(f"[OK] MangaDex search backfill: +scores={new_md}, +ru={new_ru}, multi={manifest['multi_platform_titles']}/{len(scored)}, with_ru={manifest['with_ru']}/{len(scored)}", flush=True)


if __name__ == "__main__":
    main()
