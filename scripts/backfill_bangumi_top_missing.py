"""
High-precision Bangumi matcher for high-popularity anime missing from data/bangumi_cache.json.
Handles:
- NFKC full-width -> ASCII normalization (e.g. '４' -> '4', '！' -> '!')
- Canonical season number matching ('第2期', '2nd Season', 'Season 2', 'S2', '2期', '２')
- Exact release-year + arc-subtitle containment (e.g. '呪術廻戦' + 2023 -> '呪術廻戦 懐玉・玉折／渋谷事変')
- Bilingual hyphenated titles (e.g. 'バッカーノ！' -> 'BACCANO! -バッカーノ!-')

Supports --apply (writes only when explicitly passed; default is dry-run audit report).
Never assigns a bangumi_id already present in data/bangumi_cache.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
BGM_CACHE_PATH = ROOT / "data" / "bangumi_cache.json"
REPORT_PATH = ROOT / "data" / "bangumi_top_missing_report.json"
UA = "AnimeTop/1.64 (+https://github.com/ArtemChik103/animetop)"


def _nfkc(s: str) -> str:
    return unicodedata.normalize("NFKC", str(s or "")).strip()


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]+", "", _strip_accents(_nfkc(s)).lower())


def _split_season(s: str) -> Tuple[str, int]:
    """Extract canonical base title (normalized) and season/part number (default 1)."""
    t = _strip_accents(_nfkc(s))
    # Match Japanese/English season, cour, part markers
    patterns = [
        (r"第\s*(\d+)\s*(?:期|シーズン|クール|部)", None),
        (r"season\s*(\d+)", None),
        (r"(\d+)(?:st|nd|rd|th)\s*(?:season|stage|cour)", None),
        (r"(\d+)\s*期", None),
        (r"\bseries\s*(\d+)\b", None),
        (r"\bpart\s*(\d+)\b", None),
        (r"\bcour\s*(\d+)\b", None),
        (r"\s+(\d+)$", None),
    ]
    s_num = 1
    for pat, _ in patterns:
        m = re.search(pat, t, flags=re.IGNORECASE)
        if m:
            s_num = int(m.group(1))
            t = t[: m.start()] + " " + t[m.end() :]
            break
    # Map trailing roman numerals II/III/IV when standalone
    m_rom = re.search(r"(?:^|[\s:!\-])(ii|iii|iv)(?:$|[\s:!\-])", t, flags=re.IGNORECASE)
    if s_num == 1 and m_rom:
        s_num = {"ii": 2, "iii": 3, "iv": 4}[m_rom.group(1).lower()]
        t = t[: m_rom.start(1)] + " " + t[m_rom.end(1) :]
    return _norm(t), s_num


def _post_search(keyword: str) -> List[Dict[str, Any]]:
    req = urllib.request.Request(
        "https://api.bgm.tv/v0/search/subjects",
        data=json.dumps({"keyword": keyword, "filter": {"type": [2]}, "limit": 10}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=18) as r:
        return json.loads(r.read().decode("utf-8", errors="replace")).get("data") or []


def _pick_candidate(
    item: Dict[str, Any],
    candidates: List[Dict[str, Any]],
    used_bids: set[int],
) -> Optional[Tuple[Dict[str, Any], str]]:
    en = str(item.get("en") or "")
    jp = str(item.get("jp") or "")
    target_yr = int(item.get("year") or 0)
    if target_yr <= 0:
        return None
    base_en, s_en = _split_season(en)
    base_jp, s_jp = _split_season(jp)
    want_s = s_jp if s_jp > 1 else s_en
    en_norm = _norm(en)
    jp_norm = _norm(jp)

    en_wants_movie = any(tok in en.lower() for tok in ("movie", "film", "gekijouban", "theatrical")) or "劇場版" in jp
    en_wants_ova = any(tok in en.lower() for tok in ("ova", "oad", "special", "recap", "4-koma"))

    best: Optional[Tuple[Dict[str, Any], str, int]] = None
    for row in candidates:
        bid = row.get("id")
        if not isinstance(bid, int) or bid in used_bids:
            continue
        date_str = str(row.get("date") or "")
        by = int(date_str[:4]) if len(date_str) >= 4 and date_str[:4].isdigit() else 0
        if by == 0 or abs(by - target_yr) > 0:
            continue
        rating = row.get("rating") or {}
        score = float(rating.get("score") or 0.0)
        votes = int(rating.get("total") or 0)
        if not (1.0 <= score <= 10.0) or votes < 30:
            continue
        rn = str(row.get("name") or "")
        rcn = str(row.get("name_cn") or "")
        rn_norm = _norm(rn)
        rcn_norm = _norm(rcn)
        r_base, r_s = _split_season(rn)
        r_is_movie = ("劇場版" in rn) or ("映画" in rn) or ("movie" in rn.lower()) or ("film" in rn.lower())
        r_is_ova = any(bad in rn.upper() for bad in ("OAD", "OVA", "SPECIAL", "ミニアニメ", "総集編", "特典", "4コマ"))
        if r_is_movie and not en_wants_movie:
            continue
        if r_is_ova and not en_wants_ova:
            continue
        if en_wants_ova and not r_is_ova and not r_is_movie:
            # Avoid accidentally matching main TV season for an OVA/Special entry
            continue
        reason = ""
        # 1. Exact NFKC + accent-folded match
        if (jp_norm and jp_norm in (rn_norm, rcn_norm)) or (en_norm and en_norm in (rn_norm, rcn_norm)):
            reason = "exact_nfkc"
        # 2. Same canonical base + same season/part number
        elif base_jp and len(base_jp) >= 3 and r_base == base_jp and r_s == want_s:
            reason = "base_season_jp"
        elif base_en and len(base_en) >= 5 and r_base == base_en and r_s == want_s:
            reason = "base_season_en"
        # 3. Movie/OVA prefix match on exact year
        elif en_wants_movie and base_jp and len(base_jp) >= 3 and base_jp in rn_norm and r_is_movie and votes >= 150:
            reason = "exact_yr_movie_jp"
        # 4. Containment on exact year + high votes (arc subtitle / bilingual hyphenated title)
        elif jp_norm and len(jp_norm) >= 4 and jp_norm in rn_norm and votes >= 150 and r_s == want_s:
            reason = "exact_yr_contains_jp"
        elif base_jp and len(base_jp) >= 4 and rn_norm.startswith(base_jp) and r_s == 1 and want_s >= 2 and votes >= 400 and not en_wants_ova:
            reason = "exact_yr_arc_jp"
        if reason and (best is None or votes > best[2]):
            best = (row, reason, votes)
    return (best[0], best[1]) if best else None


def _save_bgm(bgm: Dict[str, Any]) -> None:
    tmp = BGM_CACHE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(bgm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, BGM_CACHE_PATH)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=80, help="0 = all eligible missing entries")
    ap.add_argument("--all-tiers", action="store_true", help="Include low tier entries too")
    ap.add_argument("--year-max", type=int, default=0, help="Filter year <= year-max when > 0")
    ap.add_argument("--prefer-obs4", action="store_true", help="Filter to obs=4 entries missing Bangumi")
    ap.add_argument("--report-path", type=str, default="", help="Optional custom report path")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    bgm = json.loads(BGM_CACHE_PATH.read_text(encoding="utf-8"))
    used_bids = {int(v["bangumi_id"]) for v in bgm.values() if isinstance(v, dict) and v.get("bangumi_id")}

    tiers = ("high", "medium", "low") if args.all_tiers else ("high", "medium")
    todo = [
        x for x in catalog
        if x.get("confidence_tier") in tiers
        and str(x.get("mal_id") or x.get("id")) not in bgm
        and str(x.get("mal_id") or x.get("id")).isdigit()
        and int(str(x.get("mal_id") or x.get("id"))) < 1_000_000
        and (args.year_max <= 0 or int(x.get("year") or 9999) <= args.year_max)
        and (not args.prefer_obs4 or len((x.get("cultural") or {}).get("observed_platforms") or []) == 4)
    ]
    todo.sort(key=lambda x: -int(x.get("members") or 0))
    targets = todo if args.limit <= 0 else todo[: args.limit]
    report_path = Path(args.report_path) if args.report_path else REPORT_PATH
    print(f"Smart Bangumi top-missing search: {len(targets)}/{len(todo)} missing anime (apply={args.apply}, all_tiers={args.all_tiers})", flush=True)

    hits: List[Dict[str, Any]] = []
    for idx, it in enumerate(targets, 1):
        mid = str(it.get("mal_id") or it.get("id"))
        en = str(it.get("en") or "")
        jp = str(it.get("jp") or "")
        base_jp_raw = re.sub(r"(?:第?\s*\d+\s*(?:期|シーズン|クール|部)|[\s　]*[０-９0-9]+$)", "", _nfkc(jp)).strip()
        queries = []
        for q in (jp, base_jp_raw, en):
            if q and len(q) >= 2 and q not in queries:
                queries.append(q)
        found = None
        for q in queries[:3]:
            try:
                rows = _post_search(q)
                found = _pick_candidate(it, rows, used_bids)
                if found:
                    break
            except Exception as e:
                print(f"  [warn] {mid} q={q!r}: {e}", flush=True)
            time.sleep(0.45)
        if found:
            row, reason = found
            bid = int(row["id"])
            rating = row.get("rating") or {}
            rec = {
                "mal_id": mid,
                "en": en,
                "jp": jp,
                "year": it.get("year"),
                "members": it.get("members"),
                "bangumi_id": bid,
                "name": row.get("name"),
                "name_cn": row.get("name_cn") or "",
                "date": str(row.get("date") or ""),
                "score": round(float(rating["score"]), 2),
                "votes": int(rating["total"]),
                "match_conf": 100.0 if "exact" in reason else 95.0,
                "reason": reason,
            }
            used_bids.add(bid)
            hits.append(rec)
            if args.apply:
                bgm[mid] = {
                    "bangumi_id": bid,
                    "name": rec["name"],
                    "name_cn": rec["name_cn"],
                    "date": rec["date"],
                    "score": rec["score"],
                    "votes": rec["votes"],
                    "match_conf": rec["match_conf"],
                }
                if len(hits) % 15 == 0:
                    _save_bgm(bgm)
            print(f"  + [{len(hits):2d}] [{idx:3d}/{len(targets)}] {mid:>5s} {en[:32]:32s} ({it.get('year')}) -> bgm={bid} {row.get('name')!r} {rec['score']} (v={rec['votes']}, {reason})", flush=True)
        elif idx % 25 == 0:
            print(f"  [{idx}/{len(targets)}] hits={len(hits)}", flush=True)

    report_path.write_text(json.dumps({"limit": len(targets), "matched": len(hits), "applied": args.apply, "items": hits}, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.apply and hits:
        _save_bgm(bgm)
        print(f"[APPLIED] Wrote +{len(hits)} matches to {BGM_CACHE_PATH.name} (total={len(bgm)})", flush=True)
    print(f"[DONE] matched={len(hits)}/{len(targets)} -> {report_path.name}", flush=True)


if __name__ == "__main__":
    main()
