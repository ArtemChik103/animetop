"""
Build 'Adaptation Paradox' studio AND director cross-media report from Reading Edition
linked anime adaptations joined with catalog_index.json and anilist_staff_cache.json
(zero synthetic data). Writes public/data/adaptation_paradox_report.json.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
ANIME_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
STAFF_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "adaptation_paradox_report.json")


def _build_group_stats(
    groups: Dict[str, List[Dict[str, Any]]],
    key_name: str,
    global_mean: float,
    prior_k: float = 3.0,
    min_n: int = 2,
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for name, rows in groups.items():
        if len(rows) < min_n:
            continue
        n = len(rows)
        mean_d = sum(r["delta"] for r in rows) / n
        eb_d = (n * mean_d + prior_k * global_mean) / (n + prior_k)
        wins = sum(1 for r in rows if r["delta"] > 0)
        out.append({
            key_name: name,
            "n": n,
            "mean_delta": round(mean_d, 3),
            "eb_delta": round(eb_d, 3),
            "anime_wins": wins,
            "source_wins": n - wins,
            "examples": sorted(rows, key=lambda x: -x["delta"])[:3],
        })
    return sorted(out, key=lambda s: -s["eb_delta"])


def _spearman_simple(xs: List[float], ys: List[float]) -> float | None:
    if len(xs) < 5:
        return None

    def _ranks(vals: List[float]) -> List[float]:
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        ranks = [0.0] * len(vals)
        i = 0
        while i < len(vals):
            j = i
            while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg_r = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[order[k]] = avg_r
            i = j + 1
        return ranks

    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return round(num / den, 4) if den > 0 else None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    anime: List[Dict[str, Any]] = json.load(open(ANIME_PATH, encoding="utf-8"))
    staff_cache: Dict[str, Any] = json.load(open(STAFF_PATH, encoding="utf-8")) if os.path.exists(STAFF_PATH) else {}
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime}

    by_studio: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_director: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_cat: Dict[str, List[float]] = defaultdict(list)
    all_pairs: List[Dict[str, Any]] = []
    for it in reading:
        ad = it.get("anime_adaptation")
        if not isinstance(ad, dict) or ad.get("cqi_rank") is None or it.get("cqi_rank") is None:
            continue
        mid = str(ad.get("mal_id") or "")
        an = anime_by_mal.get(mid)
        delta = round(float(ad["cqi_rank"]) - float(it["cqi_rank"]), 3)
        by_cat[str(it.get("reading_category") or "other")].append(delta)
        row_obj = {
            "reading_id": it["id"],
            "mal_id": mid,
            "en": it.get("en"),
            "ru": it.get("ru") or "",
            "cat": it.get("reading_category"),
            "src_cqi": round(float(it["cqi_rank"]), 3),
            "anime_cqi": round(float(ad["cqi_rank"]), 3),
            "delta": delta,
        }
        all_pairs.append(row_obj)
        studio = str((an or {}).get("studio") or ad.get("studio") or "").strip()
        if studio and studio.lower() not in ("unknown", "none", "n/a"):
            by_studio[studio].append(row_obj)
        st_ent = staff_cache.get(mid) or {}
        if isinstance(st_ent, dict):
            seen_d: set[str] = set()
            for d_name in st_ent.get("directors") or []:
                dn = str(d_name or "").strip()
                if dn and dn not in seen_d:
                    seen_d.add(dn)
                    by_director[dn].append(row_obj)

    global_mean = (sum(r["delta"] for r in all_pairs) / len(all_pairs)) if all_pairs else -0.24
    prior_k = 3.0
    studios_sorted = _build_group_stats(by_studio, "studio", global_mean=global_mean, prior_k=prior_k, min_n=2)
    directors_sorted = _build_group_stats(by_director, "director", global_mean=global_mean, prior_k=prior_k, min_n=2)

    # Regression-to-the-mean stratification by source CQI tier
    rtm_bins = [
        ("elite_8_5plus", "Source ≥ 8.50", [r for r in all_pairs if r["src_cqi"] >= 8.5]),
        ("strong_8_0_8_5", "Source 8.00–8.49", [r for r in all_pairs if 8.0 <= r["src_cqi"] < 8.5]),
        ("mid_under_8_0", "Source < 8.00", [r for r in all_pairs if r["src_cqi"] < 8.0]),
    ]
    rtm_tiers = [
        {
            "id": bid,
            "label": lbl,
            "n": len(rows),
            "mean_src_cqi": round(sum(r["src_cqi"] for r in rows) / len(rows), 3) if rows else None,
            "mean_anime_cqi": round(sum(r["anime_cqi"] for r in rows) / len(rows), 3) if rows else None,
            "mean_delta": round(sum(r["delta"] for r in rows) / len(rows), 3) if rows else None,
            "anime_win_pct": round(100.0 * sum(1 for r in rows if r["delta"] > 0) / len(rows), 1) if rows else 0.0,
        }
        for bid, lbl, rows in rtm_bins
        if rows
    ]
    rtm_rho = _spearman_simple([r["src_cqi"] for r in all_pairs], [r["delta"] for r in all_pairs])

    cat_summary = [
        {
            "category": k,
            "n": len(vs),
            "mean_delta": round(sum(vs) / len(vs), 3),
            "anime_win_pct": round(100.0 * sum(1 for v in vs if v > 0) / len(vs), 1),
        }
        for k, vs in sorted(by_cat.items(), key=lambda kv: -len(kv[1]))
    ]
    payload = {
        "total_pairs": len(all_pairs),
        "global_mean_delta": round(global_mean, 3),
        "eb_prior_k": prior_k,
        "studios_with_2plus_pairs": len(studios_sorted),
        "best_adapters": studios_sorted[:10],
        "source_stronger_studios": sorted(studios_sorted, key=lambda s: s["eb_delta"])[:10],
        "directors_with_2plus_pairs": len(directors_sorted),
        "best_directors": directors_sorted[:10],
        "source_stronger_directors": sorted(directors_sorted, key=lambda s: s["eb_delta"])[:10],
        "regression_to_mean": {
            "spearman_src_vs_delta": rtm_rho,
            "tiers": rtm_tiers,
        },
        "by_category": cat_summary,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] Adaptation paradox report: {payload['total_pairs']} pairs, "
        f"{len(studios_sorted)} studios, {len(directors_sorted)} directors (>=2 pairs) -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
