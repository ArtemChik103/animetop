"""
Generates a per-collection Data Health & Coverage Matrix across all collections.
Writes data/data_health_matrix.json and public/data/data_health_matrix.json.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from collections_builder.specs import CANDIDATE_FILE_MAP  # noqa: E402

MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "collections_manifest.json")
COLL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
CAND_DIR = os.path.join(BASE_DIR, "data", "candidates")
OUT_DATA = os.path.join(BASE_DIR, "data", "data_health_matrix.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "data_health_matrix.json")


def _has_cyrillic(s: str) -> bool:
    return any("\u0400" <= ch <= "\u04ff" for ch in (s or ""))


def _load_candidate_counts() -> Dict[str, int]:
    counts: Dict[str, int] = {}
    unique_mal: set[str] = set()
    by_year: Dict[int, int] = {}
    if not os.path.isdir(CAND_DIR):
        return counts
    canonical_set = set(CANDIDATE_FILE_MAP.values())
    for fn in os.listdir(CAND_DIR):
        if fn not in canonical_set:
            continue
        try:
            arr = json.load(open(os.path.join(CAND_DIR, fn), encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(arr, list):
            continue
        for x in arr:
            if isinstance(x, dict):
                raw_id = x.get("id")
                if x.get("mal_id") is None and str(raw_id or "").isdigit() and 20200000 <= int(raw_id) <= 20299999:
                    continue
                mid = str(x.get("mal_id") or x.get("id") or "")
                if mid and mid not in unique_mal:
                    unique_mal.add(mid)
                    yr = x.get("release_year") or x.get("year")
                    if str(yr or "").isdigit():
                        yi = int(yr)
                        by_year[yi] = by_year.get(yi, 0) + 1
    for cid, fname in CANDIDATE_FILE_MAP.items():
        fp = os.path.join(CAND_DIR, fname)
        if os.path.exists(fp):
            try:
                counts[cid] = len(json.load(open(fp, encoding="utf-8")))
            except Exception:
                pass
    counts["all-time"] = len(unique_mal)
    counts["era-2010s"] = sum(v for y, v in by_year.items() if 2010 <= y <= 2019)
    counts["era-2000s"] = sum(v for y, v in by_year.items() if 2000 <= y <= 2009)
    counts["era-classic"] = sum(v for y, v in by_year.items() if 1960 <= y <= 1999)
    return counts


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    manifest: List[Dict[str, Any]] = json.load(open(MANIFEST_PATH, encoding="utf-8"))
    cand_counts = _load_candidate_counts()
    rows: List[Dict[str, Any]] = []
    under_3x: List[Dict[str, Any]] = []
    for m in manifest:
        fp = os.path.join(COLL_DIR, m["file_name"])
        if not os.path.exists(fp):
            continue
        items: List[Dict[str, Any]] = json.load(open(fp, encoding="utf-8"))
        n = max(1, len(items))
        cid = m["id"]
        c_cnt = cand_counts.get(cid)
        c_ratio = round(c_cnt / n, 2) if (c_cnt is not None and n > 0) else None
        is_sparse_pre80 = cid.endswith("-year") and cid[:4].isdigit() and int(cid[:4]) < 1980
        # Pre-2006 annual pools are empirically capped on AniList at pop >= 500 (2001-2005 return 178-237 scored titles via 10+10 startDate pages).
        universe_capped = cid.endswith("-year") and cid[:4].isdigit() and int(cid[:4]) <= 2005
        low_cand_warn = bool(c_ratio is not None and c_ratio < 3.0 and not is_sparse_pre80)
        if low_cand_warn:
            under_3x.append({"id": cid, "n": len(items), "cands": c_cnt, "ratio": c_ratio, "universe_capped": universe_capped})
        obs5 = sum(1 for x in items if len(((x.get("cultural") or {}).get("observed_platforms")) or []) >= 5)
        bgm = sum(1 for x in items if int(((x.get("cultural") or {}).get("platform_votes") or {}).get("bangumi") or 0) > 0)
        adb = sum(1 for x in items if int(((x.get("cultural") or {}).get("platform_votes") or {}).get("anidb") or 0) > 0)
        fm = sum(1 for x in items if int(((x.get("cultural") or {}).get("platform_votes") or {}).get("filmarks") or 0) > 0)
        absa_2m = sum(1 for x in items if len(x.get("absa_models") or []) >= 2)
        why = sum(1 for x in items if str(x.get("why_loved") or "").strip())
        ru = sum(1 for x in items if _has_cyrillic(str(x.get("ru") or "")))
        tags = sum(1 for x in items if len(x.get("tags_top") or []) > 0)
        hi = sum(1 for x in items if str(x.get("confidence_tier") or "") == "high")
        lo = sum(1 for x in items if str(x.get("confidence_tier") or "") == "low")
        # Boundary Truncation Check (annual collections): detects if Top-100 pulls heavily from the pool edge.
        max_pop_rank_in_top: int | None = None
        tail_headroom: int | None = None
        boundary_truncated = False
        edge_item_type: str | None = None
        edge_title: str | None = None
        cand_fname = CANDIDATE_FILE_MAP.get(cid)
        if cand_fname and cid.endswith("-year") and c_cnt and c_cnt > len(items):
            cand_fp = os.path.join(CAND_DIR, cand_fname)
            try:
                cand_arr = json.load(open(cand_fp, encoding="utf-8"))
                c_sorted = sorted(
                    [c for c in cand_arr if isinstance(c, dict)],
                    key=lambda c: -int(c.get("popularity") or c.get("members") or 0),
                )
                pop_idx = {str(c.get("mal_id") or c.get("id")): i + 1 for i, c in enumerate(c_sorted)}
                matched_pairs = [
                    (pop_idx[str(x.get("mal_id") or x.get("id"))], x)
                    for x in items
                    if str(x.get("mal_id") or x.get("id")) in pop_idx
                ]
                if matched_pairs:
                    max_pop_rank_in_top, edge_item = max(matched_pairs, key=lambda pair: pair[0])
                    tail_headroom = int(c_cnt) - max_pop_rank_in_top
                    boundary_truncated = bool(tail_headroom < 20 and not universe_capped)
                    edge_item_type = str(edge_item.get("format_type") or edge_item.get("format") or "Unknown")
                    edge_title = str(edge_item.get("en") or "")
            except Exception:
                pass
        rows.append({
            "id": cid,
            "label": m.get("label") or cid,
            "label_en": m.get("label_en") or m.get("label") or cid,
            "group": m.get("group") or "",
            "n": len(items),
            "cands": c_cnt,
            "cand_ratio": c_ratio,
            "universe_capped": universe_capped,
            "low_cand_warn": low_cand_warn,
            "max_pop_rank_in_top": max_pop_rank_in_top,
            "tail_headroom": tail_headroom,
            "boundary_truncated": boundary_truncated,
            "edge_item_type": edge_item_type,
            "edge_title": edge_title,
            "avg_cqi": round(float(m.get("avg_cqi") or 0.0), 3),
            "obs5_pct": round(100.0 * obs5 / n, 1),
            "bgm_pct": round(100.0 * bgm / n, 1),
            "adb_pct": round(100.0 * adb / n, 1),
            "fm_pct": round(100.0 * fm / n, 1),
            "absa_2m_pct": round(100.0 * absa_2m / n, 1),
            "why_loved_pct": round(100.0 * why / n, 1),
            "ru_pct": round(100.0 * ru / n, 1),
            "tags_pct": round(100.0 * tags / n, 1),
            "high_pct": round(100.0 * hi / n, 1),
            "low_count": lo,
        })

    reading_rows: List[Dict[str, Any]] = []
    reading_path = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
    if os.path.exists(reading_path):
        r_items: List[Dict[str, Any]] = json.load(open(reading_path, encoding="utf-8"))
        for cat_id, lbl_ru, lbl_en in (
            ("manga", "Манга (JP)", "Manga (JP)"),
            ("light_novel", "Ранобэ (JP)", "Light Novels (JP)"),
            ("manhwa", "Манхва (KR)", "Manhwa (KR)"),
            ("manhua", "Маньхуа (CN)", "Manhua (CN)"),
            ("web_novel", "Web Novel", "Web Novels"),
        ):
            sub = [x for x in r_items if x.get("reading_category") == cat_id]
            if not sub:
                continue
            rn = len(sub)
            reading_rows.append({
                "id": cat_id,
                "label": lbl_ru,
                "label_en": lbl_en,
                "n": rn,
                "multi_pct": round(100.0 * sum(1 for x in sub if len(x.get("observed_platforms") or []) >= 2) / rn, 1),
                "bgm_pct": round(100.0 * sum(1 for x in sub if "bangumi" in (x.get("observed_platforms") or [])) / rn, 1),
                "mdex_pct": round(100.0 * sum(1 for x in sub if "mangadex" in (x.get("observed_platforms") or [])) / rn, 1),
                "shiki_pct": round(100.0 * sum(1 for x in sub if "shikimori" in (x.get("observed_platforms") or [])) / rn, 1),
                "absa_any_pct": round(100.0 * sum(1 for x in sub if x.get("aspects")) / rn, 1),
                "absa_2m_pct": round(100.0 * sum(1 for x in sub if len(x.get("absa_models") or []) >= 2) / rn, 1),
                "rx_pct": round(100.0 * sum(1 for x in sub if x.get("mal_reactions")) / rn, 1),
                "ru_pct": round(100.0 * sum(1 for x in sub if _has_cyrillic(str(x.get("ru") or ""))) / rn, 1),
                "low_count": sum(1 for x in sub if str(x.get("confidence_tier") or "") == "low"),
            })

    # Top-50 highest-impact obs=2 / low-confidence titles so weekly refreshes aim at visible gaps first
    top_priority_gaps: List[Dict[str, Any]] = []
    cat_path = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
    if os.path.exists(cat_path):
        cat_items: List[Dict[str, Any]] = json.load(open(cat_path, encoding="utf-8"))
        gap_cands = []
        for x in cat_items:
            cult = x.get("cultural") or {}
            obs = cult.get("observed_platforms") or []
            conf = str(x.get("confidence_tier") or "")
            if len(obs) <= 2 or conf == "low":
                missing = [p for p in ("bangumi", "filmarks", "anidb") if p not in obs]
                gap_cands.append({
                    "mal_id": str(x.get("mal_id") or x.get("id") or ""),
                    "en": x.get("en") or "",
                    "year": x.get("year"),
                    "obs_count": len(obs),
                    "conf": conf,
                    "members": int(x.get("members") or x.get("mal_members") or x.get("popularity") or 0),
                    "missing_east": missing,
                    "missing_tags": not bool(x.get("tags_top")),
                    "missing_rx": not bool(x.get("mal_reactions")),
                })
        gap_cands.sort(key=lambda r: (r["obs_count"], 0 if r["conf"] == "low" else 1, -r["members"]))
        top_priority_gaps = gap_cands[:50]

    modern_under_3x = [u for u in under_3x if not u.get("universe_capped")]
    bt_rows = [
        {
            "id": r["id"],
            "cands": r["cands"],
            "max_pop_rank_in_top": r["max_pop_rank_in_top"],
            "tail_headroom": r["tail_headroom"],
            "edge_item_type": r["edge_item_type"],
            "edge_title": r["edge_title"],
        }
        for r in rows
        if r.get("boundary_truncated")
    ]
    payload = {
        "collections_count": len(rows),
        "under_3x_count": len(under_3x),
        "modern_under_3x_count": len(modern_under_3x),
        "universe_capped_count": len(under_3x) - len(modern_under_3x),
        "under_3x_collections": under_3x,
        "boundary_truncated_count": len(bt_rows),
        "boundary_truncated_collections": bt_rows,
        "top_priority_gaps": top_priority_gaps,
        "rows": rows,
        "reading_rows": reading_rows,
    }
    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            if out_p == OUT_DATA:
                json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
            else:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(f"[OK] Data health matrix written for {len(rows)} collections -> {OUT_PUB}")


if __name__ == "__main__":
    main()
