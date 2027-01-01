"""
Audit and deduplicate shared `bangumi_id` collisions in `data/bangumi_cache.json`.
Uses the cached Bangumi subject title (`name`, `name_cn`) and release date (`date`)
against `public/data/catalog_index.json` metadata (`en`, `jp`, `year`, `format_type`,
`members`). Keeps exactly one canonical `mal_id` per `bangumi_id`, removes duplicate
siblings/OVAs/4-Koma/sequels when `--apply` is passed, and records every decision in
`data/anime_bangumi_dedup_report.json` (plus `public/data/anime_bangumi_dedup_report.json`
when `--apply` is used for open dataset transparency).

Dropped `mal_id`s can then be re-queried via `backfill_bangumi_top_missing.py` so real
separate seasons (e.g. Spice and Wolf II, Higurashi Kai, Gundam 00 S2) acquire their
own true `bangumi_id` instead of sharing their sibling's score.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
BGM_CACHE_PATH = ROOT / "data" / "bangumi_cache.json"
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
DATA_REPORT_PATH = ROOT / "data" / "anime_bangumi_dedup_report.json"
PUB_REPORT_PATH = ROOT / "public" / "data" / "anime_bangumi_dedup_report.json"

SPINOFF_TOKENS = (
    "ova",
    "oad",
    "special",
    "4-koma",
    "4koma",
    "four-panel",
    "episode 0",
    "scene 00",
    "recap",
    "mini",
    "theater",
    "特典",
    "未放送",
    "総集編",
    "前夜祭",
    "夢語り",
    "猫殺し",
    "星のはざま",
    "桜の花の満開の下",
    "secret couple",
    "summer never ends",
    "after-phase",
    "nekogoroshi",
    "yumegatari",
    "zenyasai",
    "sono futatabi",
    "little secret",
    "beneath cherry blossoms",
    "4コマ",
    "picture drama",
    "ピクチャードラマ",
    "chibi",
    "omake",
)

ROMAN_TAIL = {"ii": 2, "iii": 3, "iv": 4, "v": 5}


def _nfkc(s: str) -> str:
    return unicodedata.normalize("NFKC", str(s or "")).strip()


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]+", "", _nfkc(s).lower())


def _extract_season(s: str) -> int:
    t = _nfkc(s).lower()
    patterns = (
        r"第\s*(\d+)\s*(?:期|シーズン)",
        r"(\d+)(?:st|nd|rd|th)\s*season",
        r"\bseason\s*(\d+)\b",
        r"\bseries\s*(\d+)\b",
        r"(\d+)\s*期",
        r"\bpart\s*(\d+)\b",
        r"\bcour\s*(\d+)\b",
    )
    for pat in patterns:
        m = re.search(pat, t)
        if m:
            return int(m.group(1))
    m_rom = re.search(r"(?:^|[\s:!\-])(ii|iii|iv|v)(?:$|[\s:!\-])", t)
    if m_rom:
        return ROMAN_TAIL[m_rom.group(1)]
    m_num = re.search(r"\s([2-6])$", t)
    if m_num:
        return int(m_num.group(1))
    return 1


def _score_candidate(
    mid: str,
    bgm_entry: Dict[str, Any],
    cat_item: Dict[str, Any],
) -> Tuple[float, str]:
    subj_name = str(bgm_entry.get("name") or "")
    subj_cn = str(bgm_entry.get("name_cn") or "")
    subj_date = str(bgm_entry.get("date") or "")
    subj_yr = int(subj_date[:4]) if len(subj_date) >= 4 and subj_date[:4].isdigit() else 0

    subj_n_norm = _norm(subj_name)
    subj_cn_norm = _norm(subj_cn)
    subj_raw_lo = f"{_nfkc(subj_name)} {_nfkc(subj_cn)}".lower()
    subj_s = _extract_season(subj_name)
    if subj_s == 1:
        subj_s = _extract_season(subj_cn)

    en = str(cat_item.get("en") or "")
    jp = str(cat_item.get("jp") or "")
    yr = int(cat_item.get("year") or 0)
    members = int(cat_item.get("members") or 0)
    fmt = str(cat_item.get("format_type") or "")

    en_norm = _norm(en)
    jp_norm = _norm(jp)
    cand_raw_lo = f"{_nfkc(en)} {_nfkc(jp)}".lower()
    cand_s = _extract_season(jp)
    if cand_s == 1:
        cand_s = _extract_season(en)

    score = 0.0
    reasons: List[str] = []

    if not cat_item:
        return -20.0, "not_in_catalog"

    # 1. Exact title match (JP or EN vs Bangumi name / name_cn)
    if (jp_norm and jp_norm in (subj_n_norm, subj_cn_norm)) or (
        en_norm and en_norm in (subj_n_norm, subj_cn_norm)
    ):
        score += 5.0
        reasons.append("exact_title")
    elif jp_norm and subj_n_norm and (jp_norm == subj_n_norm):
        score += 5.0
        reasons.append("exact_jp")
    else:
        # Substring overlap ratio tie-breaker favoring tighter match
        best_ov = 0.0
        for ct in (jp_norm, en_norm):
            for st in (subj_n_norm, subj_cn_norm):
                if ct and st and (ct in st or st in ct) and min(len(ct), len(st)) >= 3:
                    ov = min(len(ct), len(st)) / max(len(ct), len(st))
                    best_ov = max(best_ov, ov)
        if best_ov > 0:
            score += round(3.0 * best_ov, 3)
            reasons.append(f"ov={best_ov:.2f}")

    # 2. Release year alignment
    if yr > 0 and subj_yr > 0:
        dy = abs(yr - subj_yr)
        if dy == 0:
            score += 4.0
            reasons.append("exact_yr")
        elif dy == 1:
            score += 0.5
            reasons.append("yr±1")
        else:
            score -= 3.5
            reasons.append(f"yr_diff={dy}")

    # 3. Season number alignment
    if cand_s == subj_s:
        score += 2.0
        reasons.append(f"s={cand_s}")
    else:
        score -= 4.0
        reasons.append(f"s_mismatch:{cand_s}!={subj_s}")

    # 4. Penalize spin-off/OVA/special/4-koma markers missing from Bangumi title
    for tok in SPINOFF_TOKENS:
        if tok in cand_raw_lo and tok not in subj_raw_lo:
            score -= 4.5
            reasons.append(f"spinoff:{tok}")
            break

    # 5. Penalize Part/Cour >= 2 suffixes missing from Bangumi title
    m_cour = re.search(r"\b(?:cour|part)\s*([2-9]|ii|iii)\b", cand_raw_lo)
    if m_cour and not re.search(r"(?:cour|part|クール|パート)\s*[2-9]|第\s*[2-9]\s*(?:クール|部)", subj_raw_lo):
        score -= 2.5
        reasons.append(f"sub_cour:{m_cour.group(0)}")

    # 6. Prefer TV series over movie_special when title lacks movie/special markers
    if fmt == "tv_series":
        score += 0.35
    elif fmt == "movie_special" and not any(t in subj_raw_lo for t in ("ova", "oad", "sp", "劇場", "movie", "special", "映画")):
        score -= 0.4

    # 7. Gentle popularity tie-breaker (never overrides title/year/season)
    score += min(0.5, members / 200_000.0)
    return round(score, 3), ",".join(reasons)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="Write deduplicated bangumi_cache.json and public report")
    args = ap.parse_args()

    bgm = json.loads(BGM_CACHE_PATH.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    cat_map = {str(x.get("mal_id") or x.get("id")): x for x in catalog}

    bid_to_mids: Dict[int, List[str]] = collections.defaultdict(list)
    for mid, ent in bgm.items():
        if isinstance(ent, dict) and ent.get("bangumi_id"):
            bid_to_mids[int(ent["bangumi_id"])].append(str(mid))

    dups = {bid: mids for bid, mids in sorted(bid_to_mids.items()) if len(mids) > 1}
    print(f"Auditing {len(dups)} shared bangumi_id groups in bangumi_cache.json (apply={args.apply})...", flush=True)

    decisions: List[Dict[str, Any]] = []
    dropped_mids: List[str] = []

    for bid, mids in dups.items():
        scored = []
        sample = bgm[mids[0]]
        for mid in mids:
            sc, reason = _score_candidate(mid, bgm[mid], cat_map.get(mid) or {})
            ci = cat_map.get(mid) or {}
            scored.append(
                {
                    "mal_id": mid,
                    "en": ci.get("en") or mid,
                    "year": ci.get("year"),
                    "format_type": ci.get("format_type"),
                    "members": ci.get("members") or 0,
                    "score": sc,
                    "reason": reason,
                }
            )
        scored.sort(key=lambda r: (-r["score"], -int(r["members"] or 0)))
        keeper = scored[0]
        removed = scored[1:]
        for rem in removed:
            dropped_mids.append(rem["mal_id"])
        decisions.append(
            {
                "bangumi_id": bid,
                "subject_name": sample.get("name"),
                "subject_name_cn": sample.get("name_cn"),
                "subject_date": sample.get("date"),
                "bgm_score": sample.get("score"),
                "bgm_votes": sample.get("votes"),
                "kept": keeper,
                "removed": removed,
            }
        )

    # Preview top 15 biggest member drops for manual sanity review
    dropped_flat = sorted(
        [(int(r["members"] or 0), d["bangumi_id"], d["subject_name"], r["mal_id"], r["en"], r["reason"], d["kept"]["mal_id"], d["kept"]["en"])
         for d in decisions for r in d["removed"]],
        reverse=True,
    )
    print(f"Shared groups: {len(dups)}, entries to remove: {len(dropped_mids)}")
    print("Top 15 dropped entries by MAL members:")
    for mem, bid, sname, rmid, ren, rsn, kmid, ken in dropped_flat[:15]:
        print(f"  DROP {rmid:>8s} ({mem:>7d}) {ren[:34]:34s} [{rsn}] | KEEP {kmid:>8s} {ken[:28]:28s} (bgm={bid} {sname})")

    # Check if any keeper looks suspicious (not in catalog or negative score)
    bad_keepers = [d for d in decisions if d["kept"]["score"] < 0]
    print(f"Suspicious keepers (score < 0): {len(bad_keepers)}")
    for d in bad_keepers[:10]:
        print("  WARN:", d["bangumi_id"], d["subject_name"], d["kept"])

    if not dups and DATA_REPORT_PATH.exists() and PUB_REPORT_PATH.exists():
        print(f"[OK] 0 duplicate bangumi_id entries across {len(bgm)} cached entries; historical report preserved.", flush=True)
        return

    report = {
        "schema": "anime_bangumi_dedup_v1",
        "shared_groups_audited": len(dups),
        "entries_removed": len(dropped_mids),
        "applied": args.apply,
        "dropped_mal_ids": dropped_mids,
        "decisions": decisions,
    }
    DATA_REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    if args.apply:
        for mid in dropped_mids:
            bgm.pop(mid, None)
        tmp = BGM_CACHE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(bgm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, BGM_CACHE_PATH)
        PUB_REPORT_PATH.write_text(
            json.dumps(
                {
                    "schema": "anime_bangumi_dedup_v1",
                    "shared_groups_audited": len(dups),
                    "entries_removed": len(dropped_mids),
                    "cache_entries_after": len(bgm),
                    "top_examples": [
                        {
                            "bangumi_id": d["bangumi_id"],
                            "subject_name": d["subject_name"],
                            "kept_mal_id": d["kept"]["mal_id"],
                            "kept_en": d["kept"]["en"],
                            "removed": [{"mal_id": r["mal_id"], "en": r["en"], "reason": r["reason"]} for r in d["removed"]],
                        }
                        for d in sorted(decisions, key=lambda x: -max(int(r["members"] or 0) for r in x["removed"]))[:25]
                    ],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"[APPLIED] Removed {len(dropped_mids)} duplicate entries; bangumi_cache now has {len(bgm)} unique bangumi_id entries.", flush=True)


if __name__ == "__main__":
    main()
