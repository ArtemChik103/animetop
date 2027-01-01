"""
Strict, polite Bangumi subject-search backfill (`api.bgm.tv/v0/search/subjects`)
for Reading Edition entries missing both ABSA and `bgm_id` (especially `manhua: 126`).

Guards:
- Filters strictly to `type: [1]` (Books / manga / novels).
- Verifies medium alignment (`漫画` for manga/manhwa/manhua, `小说` for light_novel/web_novel).
- Requires exact normalized title match (native / romaji / en) OR very tight substring + year check.
- Never assigns a `bgm_id` already present in `data/reading_raw_cache.json["bangumi"]`.
- Stops cleanly on HTTP 403/429. Writes compact minified JSON.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
REPORT_PATH = ROOT / "data" / "reading_bangumi_search_report.json"
ALL_REPORT_PATH = ROOT / "data" / "reading_bangumi_all_search_report.json"

UA = "AnimeTop/1.52 (+https://github.com/ArtemChik103/animetop)"


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]+", "", str(s or "").lower())


def _post_json(url: str, body: Dict[str, Any]) -> Tuple[int, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    for att in range(3):
        try:
            with urllib.request.urlopen(req, timeout=22) as r:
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
                time.sleep(2.0 * (att + 1))
                continue
            return 0, None
    return 0, None


def _get_json(url: str) -> Tuple[int, Any]:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": UA})
    for att in range(3):
        try:
            with urllib.request.urlopen(req, timeout=22) as r:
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
                time.sleep(2.0 * (att + 1))
                continue
            return 0, None
    return 0, None


def _pick_best(entry: Dict[str, Any], candidates: List[Dict[str, Any]], used_bids: set[int]) -> Optional[Tuple[int, Dict[str, Any], str]]:
    cat = str(entry.get("reading_category") or "")
    target_year = entry.get("year")
    want_comic = cat in ("manga", "manhwa", "manhua")
    want_novel = cat in ("light_novel", "web_novel")
    en_n = _norm(entry.get("en") or "")
    rom_n = _norm(entry.get("romaji") or "")
    nat_n = _norm(entry.get("native") or "")
    cand_titles = [t for t in (nat_n, rom_n, en_n) if len(t) >= 2]
    if not cand_titles:
        return None

    best_sc = -99.0
    best_pair: Optional[Tuple[int, Dict[str, Any], str]] = None
    for s in candidates:
        bid = s.get("id")
        if not isinstance(bid, int) or bid in used_bids:
            continue
        plat = str(s.get("platform") or "")
        # Strict medium filter
        if want_comic and plat and plat not in ("漫画", "绘本"):
            continue
        if want_novel and plat and plat not in ("小说",):
            continue
        sn = _norm(s.get("name") or "")
        scn = _norm(s.get("name_cn") or "")
        subj_titles = [t for t in (sn, scn) if t]
        if not subj_titles:
            continue
        exact = any(ct == st for ct in cand_titles for st in subj_titles)
        tight_sub = False
        if not exact:
            for ct in cand_titles:
                for st in subj_titles:
                    if min(len(ct), len(st)) >= 4 and (ct in st or st in ct) and abs(len(ct) - len(st)) <= 4:
                        tight_sub = True
                        break
        if not exact and not tight_sub:
            continue
        sc = 6.0 if exact else 3.2
        reason = "exact" if exact else "tight_sub"
        # Year check when both sides provide a year
        dt = str(s.get("date") or "")
        ym = re.match(r"(\d{4})", dt)
        if target_year and ym:
            dy = abs(int(ym.group(1)) - int(target_year))
            if dy > 3 and not exact:
                continue
            if dy <= 1:
                sc += 1.5
            elif dy <= 2:
                sc += 0.5
            elif dy > 4:
                sc -= 2.0
        if sc >= 4.0 and sc > best_sc:
            best_sc = sc
            best_pair = (bid, s, reason)
    return best_pair


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--all-missing-bgm", action="store_true", help="Search ALL Reading entries lacking bgm_id (not only missing-ABSA)")
    ap.add_argument("--report-path", default="", help="Optional override path for the JSON match report")
    args = ap.parse_args()

    rc = json.loads(RC_PATH.read_text(encoding="utf-8"))
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    bgm = raw.get("bangumi") or {}
    used_bids: set[int] = {
        int(ent["bgm_id"]) for ent in bgm.values() if isinstance(ent, dict) and ent.get("bgm_id")
    }

    targets = []
    for r in rc:
        if not args.all_missing_bgm and (r.get("aspects") or r.get("why_loved")):
            continue
        aid = str(r.get("anilist_id") or r["id"])
        rid = str(r["id"])
        if isinstance(bgm.get(aid), dict) and bgm[aid].get("bgm_id"):
            continue
        if isinstance(bgm.get(rid), dict) and bgm[rid].get("bgm_id"):
            continue
        targets.append(r)
    targets = targets[: args.limit]
    mode_lbl = "all missing-bgm_id" if args.all_missing_bgm else "missing-ABSA"
    print(f"Searching Bangumi for {len(targets)} {mode_lbl} Reading entries (used_bids={len(used_bids)})...", flush=True)

    matched = []
    stopped = ""
    for idx, r in enumerate(targets):
        aid = str(r.get("anilist_id") or r["id"])
        queries = []
        for q in (r.get("native"), r.get("en"), r.get("romaji")):
            qs = str(q or "").strip()
            if len(qs) >= 2 and qs not in queries:
                queries.append(qs)
        hit = None
        for q in queries[:2]:
            st, data = _post_json(
                "https://api.bgm.tv/v0/search/subjects",
                {"keyword": q, "filter": {"type": [1]}, "limit": 8},
            )
            if st in (403, 429):
                stopped = f"http_{st}_at_{idx}"
                break
            if st == 200 and isinstance(data, dict):
                hit = _pick_best(r, data.get("data") or [], used_bids)
                if hit:
                    break
            time.sleep(0.55 + random.uniform(0.05, 0.25))
        if stopped:
            print(f"[STOP] {stopped}", flush=True)
            break
        if hit:
            bid, subj, reason = hit
            # Verify rating from /v0/subjects/{bid}
            st_d, detail = _get_json(f"https://api.bgm.tv/v0/subjects/{bid}")
            if st_d in (403, 429):
                stopped = f"detail_http_{st_d}_at_{idx}"
                print(f"[STOP] {stopped}", flush=True)
                break
            rating = (detail.get("rating") or {}) if isinstance(detail, dict) else {}
            score = float(rating["score"]) if rating.get("score") else None
            votes = int(rating.get("total") or 0)
            entry_out: Dict[str, Any] = {"bgm_id": bid}
            if score and 1.0 <= score <= 10.0 and votes > 0:
                entry_out["score"] = round(score, 2)
                entry_out["votes"] = votes
            bgm[aid] = entry_out
            used_bids.add(bid)
            matched.append(
                {
                    "id": str(r["id"]),
                    "aid": aid,
                    "cat": r["reading_category"],
                    "en": str(r.get("en") or "")[:60],
                    "bgm_id": bid,
                    "bgm_name": subj.get("name_cn") or subj.get("name"),
                    "platform": subj.get("platform"),
                    "score": entry_out.get("score"),
                    "votes": votes,
                    "reason": reason,
                }
            )
            print(f"  [MATCH {len(matched)}] [{idx+1}/{len(targets)}] {r['reading_category']} {r['en'][:30]} -> bgm={bid} ({subj.get('platform')}, score={entry_out.get('score')}, v={votes}, {reason})", flush=True)
        elif (idx + 1) % 25 == 0:
            print(f"  [{idx+1}/{len(targets)}] matched={len(matched)}", flush=True)
        time.sleep(0.55 + random.uniform(0.05, 0.25))

    raw["bangumi"] = bgm
    tmp = RAW_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(raw, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(RAW_PATH)

    report = {
        "targets": len(targets),
        "matched": len(matched),
        "stopped_reason": stopped or "completed",
        "by_category": {
            c: sum(1 for m in matched if m["cat"] == c)
            for c in sorted({m["cat"] for m in matched})
        },
        "items": matched,
    }
    out_report = Path(args.report_path) if args.report_path else (ALL_REPORT_PATH if args.all_missing_bgm else REPORT_PATH)
    out_report.write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[DONE] searched={len(targets)}, matched={len(matched)}, by_cat={report['by_category']}, stop={report['stopped_reason']}, report={out_report}", flush=True)


if __name__ == "__main__":
    main()
