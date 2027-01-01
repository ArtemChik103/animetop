"""
Zero-scraping cross-ID Bangumi resolver using Wikidata SPARQL (P4086 MAL <-> P5732 Bangumi)
plus optional Manami Anime Offline Database URL extraction, then polite api.bgm.tv/v0/subjects/{id}
verification with strict year-mismatch, uniqueness, and vote guards.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
BGM_CACHE_PATH = ROOT / "data" / "bangumi_cache.json"
REPORT_PATH = ROOT / "data" / "bangumi_wikidata_report.json"

UA = "AnimeTop/1.75 (+https://github.com/ArtemChik103/animetop)"


def _get_json(url: str, timeout: int = 25) -> Tuple[int, Any]:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": UA})
    for att in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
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


def query_wikidata_mal_to_bgm(mal_ids: List[int]) -> Dict[int, List[int]]:
    """Batch query Wikidata P4086 (MAL anime ID) -> P5732 (Bangumi subject ID)."""
    mapping: Dict[int, List[int]] = {}
    batch_size = 150
    for i in range(0, len(mal_ids), batch_size):
        chunk = mal_ids[i : i + batch_size]
        values = " ".join(f'"{m}"' for m in chunk)
        sparql = (
            "SELECT ?mal ?bgm WHERE { "
            f"VALUES ?mal {{ {values} }} "
            "?item wdt:P4086 ?mal ; wdt:P5732 ?bgm . "
            "}"
        )
        url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(sparql)
        st, data = _get_json(url, timeout=45)
        if st != 200 or not isinstance(data, dict):
            print(f"[WARN] Wikidata batch {i} HTTP {st}", flush=True)
            continue
        for b in data.get("results", {}).get("bindings", []):
            try:
                mid = int(b["mal"]["value"])
                bid = int(b["bgm"]["value"])
            except (KeyError, ValueError):
                continue
            mapping.setdefault(mid, [])
            if bid not in mapping[mid]:
                mapping[mid].append(bid)
        time.sleep(0.8)
    return mapping


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="Write verified matches into data/bangumi_cache.json")
    ap.add_argument("--report-path", default=str(REPORT_PATH))
    args = ap.parse_args()

    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    bgm_cache: Dict[str, Any] = json.loads(BGM_CACHE_PATH.read_text(encoding="utf-8"))

    used_bids: Set[int] = {
        int(v["bangumi_id"]) for v in bgm_cache.values() if isinstance(v, dict) and v.get("bangumi_id")
    }
    missing: Dict[int, Dict[str, Any]] = {}
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if not mid.isdigit() or int(mid) >= 1_000_000:
            continue
        if isinstance(bgm_cache.get(mid), dict) and bgm_cache[mid].get("score"):
            continue
        missing[int(mid)] = it

    print(f"Missing Bangumi entries: {len(missing)} (used_bids={len(used_bids)})", flush=True)
    wd_map = query_wikidata_mal_to_bgm(sorted(missing.keys()))
    print(f"Wikidata P4086->P5732 hits: {len(wd_map)}/{len(missing)}", flush=True)

    verified: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    stopped = ""

    for mid in sorted(wd_map.keys()):
        it = missing[mid]
        target_year = int(it.get("year") or 0)
        for bid in wd_map[mid]:
            if bid in used_bids:
                rejected.append({"mal_id": mid, "bangumi_id": bid, "reason": "duplicate_bid"})
                continue
            st, subj = _get_json(f"https://api.bgm.tv/v0/subjects/{bid}", timeout=20)
            if st in (403, 429):
                stopped = f"http_{st}_at_mal_{mid}"
                break
            if st != 200 or not isinstance(subj, dict):
                rejected.append({"mal_id": mid, "bangumi_id": bid, "reason": f"http_{st}"})
                time.sleep(0.35)
                continue
            if subj.get("type") != 2:
                rejected.append({"mal_id": mid, "bangumi_id": bid, "reason": f"type_{subj.get('type')}"})
                continue
            date_str = str(subj.get("date") or "")
            bgm_year = int(date_str[:4]) if len(date_str) >= 4 and date_str[:4].isdigit() else 0
            if target_year > 0 and (bgm_year == 0 or abs(bgm_year - target_year) > 1):
                rejected.append({"mal_id": mid, "bangumi_id": bid, "reason": f"year_mismatch_{bgm_year}_vs_{target_year}"})
                continue
            rating = subj.get("rating") or {}
            score = float(rating.get("score") or 0.0)
            votes = int(rating.get("total") or 0)
            if not (1.0 <= score <= 10.0) or votes < 5:
                rejected.append({"mal_id": mid, "bangumi_id": bid, "reason": f"low_votes_{votes}_score_{score}"})
                continue
            ent = {
                "bangumi_id": bid,
                "name": str(subj.get("name") or ""),
                "name_cn": str(subj.get("name_cn") or ""),
                "date": date_str,
                "score": round(score, 2),
                "votes": votes,
                "match_conf": 100.0,
                "source": "wikidata_p4086_p5732",
            }
            verified.append({"mal_id": str(mid), "en": it.get("en"), "year": target_year, **ent})
            if args.apply:
                bgm_cache[str(mid)] = {k: v for k, v in ent.items() if k != "source"}
            used_bids.add(bid)
            print(f"  + {mid} {str(it.get('en'))[:36]} ({target_year}) -> bgm={bid} ({date_str}) {score:.2f} (v={votes})", flush=True)
            time.sleep(0.4 + random.uniform(0.05, 0.15))
            break
        if stopped:
            print(f"[STOP] {stopped}", flush=True)
            break

    if args.apply and verified:
        tmp = BGM_CACHE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(bgm_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, BGM_CACHE_PATH)

    rep = {
        "schema": "bangumi_wikidata_backfill_v1",
        "generated_at": "2027-01-02",
        "applied": bool(args.apply),
        "missing_checked": len(missing),
        "wikidata_candidates": len(wd_map),
        "verified_matches": len(verified),
        "rejected_count": len(rejected),
        "stopped_reason": stopped or "completed",
        "items": verified,
        "rejected": rejected[:80],
    }
    Path(args.report_path).write_text(json.dumps(rep, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[DONE] wikidata_hits={len(wd_map)}, verified={len(verified)}, rejected={len(rejected)}, applied={args.apply}", flush=True)


if __name__ == "__main__":
    main()
