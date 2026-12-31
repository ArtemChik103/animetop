"""
Strict JP/CN/Romaji native-title Bangumi backfill (`api.bgm.tv/v0/search/subjects`)
for Anime catalog entries missing Bangumi scores (prioritizing `confidence_tier == "low"`,
then `members` descending).

Guards:
- Searches `type: [2]` (Anime) with JP native title first, then romaji/EN/synonyms.
- Requires exact normalized match against `name` or `name_cn` (min len >=2 CJK, >=4 ASCII).
- Requires `abs(bgm_year - target_year) <= 1` when release year is known.
- Rejects duplicate `bgm_id` already present in `data/bangumi_cache.json`.
- Requires `1.0 <= score <= 10.0` and `votes >= 5`.
- Stops politely on HTTP 403/429. Writes compact minified JSON atomically.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
BGM_CACHE_PATH = ROOT / "data" / "bangumi_cache.json"
AL_META_PATH = ROOT / "data" / "anilist_metadata_cache.json"
AL_TAGS_PATH = ROOT / "data" / "anilist_tags_cache.json"
REPORT_PATH = ROOT / "data" / "bangumi_jp_native_backfill_report.json"

UA = "AnimeTop/1.62 (+https://github.com/ArtemChik103/animetop)"
_CJK_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]+", "", str(s or "").lower())


def _is_cjk(s: str) -> bool:
    return bool(_CJK_RE.search(s))


def _post_json(url: str, body: Dict[str, Any]) -> Tuple[int, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    for att in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                return he.code, None
            if he.code >= 500 and att < 2:
                time.sleep(2.0 * (att + 1))
                continue
            return he.code, None
        except Exception:
            if att < 2:
                time.sleep(1.5 * (att + 1))
                continue
            return 0, None
    return 0, None


def _collect_titles(
    item: Dict[str, Any],
    al_meta: Dict[str, Any],
    al_tags: Dict[str, Any],
) -> Tuple[List[str], set[str]]:
    mid = str(item.get("mal_id") or item.get("id") or "")
    aid = str(item.get("id") or "")
    meta = al_meta.get(aid) or al_meta.get(mid) or {}
    t_meta_raw = meta.get("title") if isinstance(meta, dict) else None
    t_meta = t_meta_raw if isinstance(t_meta_raw, dict) else {}
    tags_ent = al_tags.get(mid) or al_tags.get(aid) or {}
    t_tags_raw = tags_ent.get("title") if isinstance(tags_ent, dict) else None
    t_tags = t_tags_raw if isinstance(t_tags_raw, dict) else {}
    syns = list(tags_ent.get("synonyms") or []) if isinstance(tags_ent, dict) else []

    ordered: List[str] = []
    for raw in (
        item.get("jp"),
        t_meta_raw if isinstance(t_meta_raw, str) else None,
        t_meta.get("native"),
        t_tags.get("native"),
        t_meta.get("romaji"),
        t_tags.get("romaji"),
        item.get("en"),
        t_meta.get("english"),
        t_tags.get("english"),
        *syns[:4],
    ):
        s = str(raw or "").strip()
        if s and s not in ordered:
            min_len = 2 if _is_cjk(s) else 4
            if len(_norm(s)) >= min_len:
                ordered.append(s)
    normed = {_norm(s) for s in ordered if _norm(s)}
    return ordered, normed


def _pick_exact(
    target_norms: set[str],
    target_year: int,
    candidates: List[Dict[str, Any]],
    used_bids: set[int],
) -> Optional[Dict[str, Any]]:
    best: Optional[Dict[str, Any]] = None
    best_votes = -1
    for row in candidates:
        bid = row.get("id")
        if not isinstance(bid, int) or bid in used_bids:
            continue
        date_str = str(row.get("date") or "")
        bgm_year = int(date_str[:4]) if len(date_str) >= 4 and date_str[:4].isdigit() else 0
        if target_year > 0 and (bgm_year == 0 or abs(bgm_year - target_year) > 1):
            continue
        rating = row.get("rating") or {}
        score = float(rating.get("score") or 0.0)
        votes = int(rating.get("total") or 0)
        if not (1.0 <= score <= 10.0) or votes < 5:
            continue
        c_names = {_norm(row.get("name") or ""), _norm(row.get("name_cn") or "")}
        c_names.discard("")
        if not (c_names & target_norms):
            continue
        if votes > best_votes:
            best_votes = votes
            best = row
    return best


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--low-only", action="store_true")
    ap.add_argument("--skip-low", action="store_true")
    ap.add_argument("--report-path", default="")
    args = ap.parse_args()

    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    bgm_cache: Dict[str, Any] = json.loads(BGM_CACHE_PATH.read_text(encoding="utf-8"))
    al_meta: Dict[str, Any] = json.loads(AL_META_PATH.read_text(encoding="utf-8")) if AL_META_PATH.exists() else {}
    al_tags: Dict[str, Any] = json.loads(AL_TAGS_PATH.read_text(encoding="utf-8")) if AL_TAGS_PATH.exists() else {}

    used_bids: set[int] = {
        int(v["bangumi_id"]) for v in bgm_cache.values() if isinstance(v, dict) and v.get("bangumi_id")
    }
    todo: List[Dict[str, Any]] = []
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if not mid.isdigit() or int(mid) >= 1_000_000:
            continue
        if isinstance(bgm_cache.get(mid), dict) and bgm_cache[mid].get("score"):
            continue
        miss = ((it.get("cultural") or {}).get("missing_platforms")) or []
        if "bangumi" not in miss:
            continue
        if args.low_only and it.get("confidence_tier") != "low":
            continue
        if args.skip_low and it.get("confidence_tier") == "low":
            continue
        todo.append(it)

    todo.sort(key=lambda x: (0 if (not args.skip_low and x.get("confidence_tier") == "low") else 1, -int(x.get("members") or 0)))
    targets = todo[: args.limit]
    print(f"Bangumi JP/CN native backfill: targeting {len(targets)}/{len(todo)} missing-BGM anime (used_bids={len(used_bids)})", flush=True)

    added: List[Dict[str, Any]] = []
    stopped = ""
    for idx, it in enumerate(targets):
        mid = str(it.get("mal_id") or it.get("id"))
        year = int(it.get("year") or 0)
        queries, target_norms = _collect_titles(it, al_meta, al_tags)
        if not queries:
            continue
        hit: Optional[Dict[str, Any]] = None
        for q in queries[:3]:
            st, data = _post_json(
                "https://api.bgm.tv/v0/search/subjects",
                {"keyword": q, "filter": {"type": [2]}, "limit": 8},
            )
            if st in (403, 429):
                stopped = f"http_{st}_at_{idx}"
                break
            if st == 200 and isinstance(data, dict):
                hit = _pick_exact(target_norms, year, data.get("data") or [], used_bids)
                if hit:
                    break
            time.sleep(0.45 + random.uniform(0.05, 0.2))
        if stopped:
            print(f"[STOP] {stopped}", flush=True)
            break
        if hit:
            bid = int(hit["id"])
            rating = hit.get("rating") or {}
            ent = {
                "bangumi_id": bid,
                "name": hit.get("name"),
                "name_cn": hit.get("name_cn") or "",
                "date": str(hit.get("date") or ""),
                "score": round(float(rating["score"]), 2),
                "votes": int(rating["total"]),
                "match_conf": 100.0,
            }
            bgm_cache[mid] = ent
            used_bids.add(bid)
            added.append({"mal_id": mid, "en": it.get("en"), "conf": it.get("confidence_tier"), **ent})
            print(f"  + [{len(added)}] [{idx+1}/{len(targets)}] {mid} {str(it.get('en'))[:34]} ({year}) -> bgm={bid} {ent['score']} (v={ent['votes']})", flush=True)
            if len(added) % 15 == 0:
                tmp_ck = BGM_CACHE_PATH.with_suffix(".json.tmp")
                tmp_ck.write_text(json.dumps(bgm_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                os.replace(tmp_ck, BGM_CACHE_PATH)
        elif (idx + 1) % 25 == 0:
            print(f"  [{idx+1}/{len(targets)}] matched={len(added)}", flush=True)

    if added:
        tmp = BGM_CACHE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(bgm_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, BGM_CACHE_PATH)

    rep = {
        "searched": len(targets),
        "matched": len(added),
        "stopped_reason": stopped or "completed",
        "low_conf_matched": sum(1 for a in added if a.get("conf") == "low"),
        "items": added,
    }
    out_rep = Path(args.report_path) if args.report_path else REPORT_PATH
    out_rep.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] searched={len(targets)}, matched={len(added)} (low_conf={rep['low_conf_matched']}), stop={rep['stopped_reason']}, report={out_rep}", flush=True)


if __name__ == "__main__":
    main()
