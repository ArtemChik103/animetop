"""
Polite batched Shikimori backfill for Reading Edition entries that have a `mal_id`
but lack a `shikimori` score (queries /api/mangas for comics and /api/ranobe for novels
in batches of 45 IDs). Merges authentic scores and Cyrillic Russian titles into
`data/reading_raw_cache.json["shikimori"]` and `public/data/reading_catalog.json`
without dropping ABSA/creator/reaction fields. Stops cleanly on HTTP 403/429.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
PUB_RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
DATA_RC_PATH = ROOT / "data" / "reading_catalog.json"
MANIFEST_PATH = ROOT / "public" / "data" / "reading_manifest.json"
UA = "AnimeTop/1.54 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")


def _fetch_batch(ids: List[str], endpoint: str) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    unique_ids = sorted({m for m in ids if m.isdigit()})
    for i in range(0, len(unique_ids), 45):
        chunk = unique_ids[i : i + 45]
        url = f"https://shikimori.one/api/{endpoint}?ids={','.join(chunk)}&limit=50"
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=22) as r:
                rows = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                print(f"  [STOP] Shikimori /{endpoint} HTTP {he.code}", flush=True)
                return out
            print(f"  [WARN] Shikimori /{endpoint} batch {i} HTTP {he.code}", flush=True)
            continue
        except Exception as exc:
            print(f"  [WARN] Shikimori /{endpoint} batch {i}: {exc}", flush=True)
            continue
        if isinstance(rows, list):
            for row in rows:
                mid = str(row.get("id") or "")
                if mid.isdigit():
                    out[mid] = {
                        "score": float(row.get("score") or 0),
                        "russian": str(row.get("russian") or "").strip(),
                        "japanese": str((row.get("japanese") or [""])[0] if isinstance(row.get("japanese"), list) else "").strip(),
                        "kind": str(row.get("kind") or ""),
                        "status": str(row.get("status") or ""),
                        "volumes": int(row.get("volumes") or 0),
                        "chapters": int(row.get("chapters") or 0),
                    }
        if i + 45 < len(unique_ids):
            time.sleep(0.8)
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    shiki_cache: Dict[str, Any] = dict(raw.get("shikimori") or {})
    rc: List[Dict[str, Any]] = json.loads(PUB_RC_PATH.read_text(encoding="utf-8"))

    manga_ids = [
        str(r["mal_id"]) for r in rc
        if r.get("mal_id") and str(r.get("format") or "").upper() != "NOVEL"
        and "shikimori" not in (r.get("observed_platforms") or [])
    ]
    novel_ids = [
        str(r["mal_id"]) for r in rc
        if r.get("mal_id") and str(r.get("format") or "").upper() == "NOVEL"
        and "shikimori" not in (r.get("observed_platforms") or [])
    ]
    print(f"Querying Shikimori: mangas={len(manga_ids)}, ranobe={len(novel_ids)}", flush=True)
    fetched: Dict[str, Dict[str, Any]] = {}
    if manga_ids:
        fetched.update(_fetch_batch(manga_ids, "mangas"))
    if novel_ids:
        fetched.update(_fetch_batch(novel_ids, "ranobe"))
    print(f"  Returned records: {len(fetched)} (scored>0: {sum(1 for v in fetched.values() if v.get('score', 0) > 0)})", flush=True)

    added_score = 0
    added_ru = 0
    for mid, ent in fetched.items():
        shiki_cache[mid] = ent
    for it in rc:
        mid = str(it.get("mal_id") or "")
        ent = fetched.get(mid)
        if not ent:
            continue
        sc = float(ent.get("score") or 0)
        if sc > 0 and "shikimori" not in (it.get("platforms") or {}):
            plats = dict(it.get("platforms") or {})
            plats["shikimori"] = {"score": round(sc, 2), "votes": int(it.get("popularity") or 0)}
            it["platforms"] = plats
            added_score += 1
        ru = str(ent.get("russian") or "").strip()
        if ru and _CYR_RE.search(ru) and not it.get("ru"):
            it["ru"] = ru
            added_ru += 1

    raw["shikimori"] = shiki_cache
    tmp_raw = RAW_PATH.with_suffix(".json.tmp")
    tmp_raw.write_text(json.dumps(raw, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp_raw, RAW_PATH)

    if added_score == 0 and added_ru == 0:
        print("[OK] No new Shikimori scores or RU titles available (all queried entries had score=0 or no Russian title).", flush=True)
        return

    scored = score_reading_catalog(rc)
    payload = json.dumps(scored, ensure_ascii=False, separators=(",", ":"))
    for p in (PUB_RC_PATH, DATA_RC_PATH):
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(payload, encoding="utf-8")
        os.replace(tmp, p)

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
    tmp_m = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_m.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_m, MANIFEST_PATH)
    print(f"[OK] Shikimori Reading backfill: +scores={added_score}, +ru={added_ru}, with_shiki={manifest['with_shikimori']}/{len(scored)}, with_ru={manifest['with_ru']}/{len(scored)}", flush=True)


if __name__ == "__main__":
    main()
