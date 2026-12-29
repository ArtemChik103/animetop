"""
Audit and deduplicate shared `bgm_id` collisions in `data/reading_raw_cache.json["bangumi"]`.
Queries official `https://api.bgm.tv/v0/subjects/{bgm_id}` for every shared `bgm_id` (read-only,
polite delay, stops immediately on HTTP 403/429), scores candidate Reading entries by medium/title
similarity, keeps the single canonical entry per `bgm_id`, and removes mismatched siblings/sequels.

Writes an auditable log to `data/reading_bangumi_dedup_report.json`.
"""

from __future__ import annotations

import collections
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
REPORT_PATH = ROOT / "data" / "reading_bangumi_dedup_report.json"

UA = "AnimeTop/1.48 (+https://github.com/ArtemChik103/animetop)"


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff\u3040-\u30ff]+", "", str(s or "").lower())


def _fetch_subject(bid: int) -> tuple[int, Dict[str, Any]]:
    req = urllib.request.Request(
        f"https://api.bgm.tv/v0/subjects/{bid}",
        headers={"User-Agent": UA, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as he:
        return he.code, {}
    except Exception:
        return 0, {}


def _match_score(entry: Dict[str, Any], subj: Dict[str, Any], aid: str) -> tuple[float, str]:
    cat = str(entry.get("reading_category") or "")
    platform = str(subj.get("platform") or "")  # e.g. 漫画, 小说, 画集
    name_orig = _norm(subj.get("name") or "")
    name_cn = _norm(subj.get("name_cn") or "")
    en = _norm(entry.get("en") or "")
    romaji = _norm(entry.get("romaji") or "")
    native = _norm(entry.get("native") or "")
    pop = int(entry.get("popularity") or 0)
    score = 0.0
    notes: List[str] = []

    # 1. Medium/platform alignment
    if platform == "漫画":
        if cat in ("manga", "manhwa", "manhua"):
            score += 3.0
            notes.append("comic_match")
        elif cat in ("light_novel", "web_novel"):
            score -= 2.5
            notes.append("comic_vs_novel")
    elif platform == "小说":
        if cat in ("light_novel", "web_novel"):
            score += 3.0
            notes.append("novel_match")
        elif cat in ("manga", "manhwa", "manhua"):
            score -= 2.5
            notes.append("novel_vs_comic")

    # 2. Exact / near-exact title alignment
    cand_titles = [t for t in (native, romaji, en) if t]
    subj_titles = [t for t in (name_orig, name_cn) if t]
    if any(ct == st for ct in cand_titles for st in subj_titles):
        score += 4.0
        notes.append("exact_title")
    elif any((ct in st or st in ct) and min(len(ct), len(st)) >= 4 for ct in cand_titles for st in subj_titles):
        # Penalize obvious side stories / numbered sequels carrying extra suffix tokens
        extra_len = min(
            abs(len(ct) - len(st))
            for ct in cand_titles
            for st in subj_titles
            if ct in st or st in ct
        )
        score += max(0.2, 2.5 - extra_len * 0.15)
        notes.append(f"substr_diff={extra_len}")

    # 3. Penalize side-story / sequel markers when subject title lacks them
    raw_en = str(entry.get("en") or "").lower()
    raw_subj = f"{subj.get('name') or ''} {subj.get('name_cn') or ''}".lower()
    for tok in ("side story", "beyond", "beast", "ace's story", "law's story", "55 minutes", "act ii", "shinen no kami", "saigo no manga", "soul land 3", "soul land 4", "gold, silver", "ruby & sapphire"):
        if tok in raw_en and tok not in raw_subj:
            score -= 3.5
            notes.append(f"spinoff:{tok}")

    # 4. In active reading_catalog + modest popularity tiebreaker
    if not aid.startswith("wn_"):
        score += 0.15
    score += min(0.5, pop / 400_000.0)
    return round(score, 3), ",".join(notes)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    bgm = raw.get("bangumi") or {}
    rc = json.loads(RC_PATH.read_text(encoding="utf-8"))
    rc_by_aid: Dict[str, Dict[str, Any]] = {}
    for r in rc:
        rc_by_aid[str(r.get("anilist_id") or r["id"])] = r
        rc_by_aid[str(r["id"])] = r

    bid_to_aids: Dict[int, List[str]] = collections.defaultdict(list)
    for aid, ent in bgm.items():
        if isinstance(ent, dict) and ent.get("bgm_id"):
            bid_to_aids[int(ent["bgm_id"])].append(str(aid))

    dups = {bid: aids for bid, aids in sorted(bid_to_aids.items()) if len(aids) > 1}
    print(f"Auditing {len(dups)} shared bgm_id collisions...", flush=True)

    decisions: List[Dict[str, Any]] = []
    removed_keys: List[str] = []
    stopped = ""

    for bid, aids in dups.items():
        st, subj = _fetch_subject(bid)
        if st in (403, 429):
            stopped = f"http_{st}_at_{bid}"
            print(f"[STOP] {stopped}", flush=True)
            break
        if st != 200:
            subj = {}
        scored = []
        for aid in aids:
            in_rc = aid in rc_by_aid
            ent = rc_by_aid.get(aid) or {}
            sc, note = _match_score(ent, subj, aid) if in_rc else (-10.0, "not_in_catalog")
            scored.append((sc, aid, ent.get("reading_category", "unknown"), ent.get("en", aid), note))
        scored.sort(key=lambda x: x[0], reverse=True)
        keeper = scored[0]
        dropped = scored[1:]
        for _, d_aid, _, _, _ in dropped:
            removed_keys.append(d_aid)
        decisions.append(
            {
                "bgm_id": bid,
                "subject_name": subj.get("name"),
                "subject_name_cn": subj.get("name_cn"),
                "subject_platform": subj.get("platform"),
                "kept": {"id": keeper[1], "cat": keeper[2], "en": keeper[3], "score": keeper[0], "reason": keeper[4]},
                "removed": [
                    {"id": d[1], "cat": d[2], "en": d[3], "score": d[0], "reason": d[4]}
                    for d in dropped
                ],
            }
        )
        print(
            f"  bgm={bid} [{subj.get('platform')}] {subj.get('name_cn') or subj.get('name')}: "
            f"KEEP {keeper[1]}({keeper[2]}, {keeper[0]}) | DROP {[d[1] for d in dropped]}",
            flush=True,
        )
        time.sleep(0.35)

    if not stopped:
        for k in removed_keys:
            bgm.pop(k, None)
        raw["bangumi"] = bgm
        tmp = RAW_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(raw, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(RAW_PATH)

    report = {
        "collisions_audited": len(decisions),
        "entries_removed": len(removed_keys) if not stopped else 0,
        "stopped_reason": stopped or "completed",
        "decisions": decisions,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] audited={len(decisions)}, removed={report['entries_removed']}, stop={report['stopped_reason']}", flush=True)


if __name__ == "__main__":
    main()
