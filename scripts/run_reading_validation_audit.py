"""
Statistical Validation Audit for Honest CQI — Reading Edition.
Computes strictly empirical diagnostics on public/data/reading_catalog.json:
  - Per-category coverage & confidence breakdown
  - Pairwise Spearman correlations across observed platforms (AniList, Shikimori, Bangumi, MangaDex)
  - East (Bangumi) vs West (AniList/Shikimori/MangaDex) divergence
  - Retention (drop_rate) & serialization status adjustment distributions
  - Cross-media Source vs Anime adaptation gap regression (n=136+ linked pairs)
Writes data/reading_validation_report.json and public/data/reading_validation_report.json.
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Dict, List, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_DATA = os.path.join(BASE_DIR, "data", "reading_validation_report.json")
OUT_PUB = os.path.join(BASE_DIR, "public", "data", "reading_validation_report.json")


def _ranks(vals: List[float]) -> List[float]:
    n = len(vals)
    idx = sorted(range(n), key=lambda i: vals[i])
    out = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-12:
            j += 1
        mr = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            out[idx[k]] = mr
        i = j + 1
    return out


def _spearman(x: List[float], y: List[float]) -> Tuple[float, int]:
    n = len(x)
    if n < 5:
        return 0.0, n
    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return (round(num / den, 4) if den > 1e-12 else 0.0), n


def _mean(vals: List[float]) -> float:
    return round(sum(vals) / len(vals), 4) if vals else 0.0


def _median(vals: List[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    n = len(s)
    return round(s[n // 2] if n % 2 == 1 else 0.5 * (s[n // 2 - 1] + s[n // 2]), 4)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    items: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))

    # 1. Category summary
    cats: Dict[str, Dict[str, Any]] = {}
    for cid in ("manga", "light_novel", "manhwa", "manhua", "web_novel"):
        sub = [x for x in items if x.get("reading_category") == cid]
        cqis = [float(x.get("cqi_rank") or 0) for x in sub if x.get("cqi_rank")]
        cats[cid] = {
            "count": len(sub),
            "high": sum(1 for x in sub if x.get("confidence_tier") == "high"),
            "medium": sum(1 for x in sub if x.get("confidence_tier") == "medium"),
            "low": sum(1 for x in sub if x.get("confidence_tier") == "low"),
            "multi_platform": sum(1 for x in sub if len(x.get("observed_platforms") or []) >= 2),
            "with_ru": sum(1 for x in sub if x.get("ru")),
            "with_anime": sum(1 for x in sub if x.get("anime_adaptation")),
            "mean_cqi_rank": _mean(cqis),
            "median_cqi_rank": _median(cqis),
        }

    # 2. Pairwise platform correlations
    plats = ("anilist", "shikimori", "mangadex", "bangumi")
    pair_corr: List[Dict[str, Any]] = []
    for i, p1 in enumerate(plats):
        for p2 in plats[i + 1 :]:
            xs: List[float] = []
            ys: List[float] = []
            for it in items:
                pm = it.get("platforms") or {}
                s1 = float((pm.get(p1) or {}).get("score") or 0)
                s2 = float((pm.get(p2) or {}).get("score") or 0)
                if s1 > 0 and s2 > 0:
                    xs.append(s1)
                    ys.append(s2)
            rho, n = _spearman(xs, ys)
            if n >= 5:
                pair_corr.append({"pair": f"{p1} vs {p2}", "n": n, "spearman_rho": rho})

    # 3. East vs West divergence (titles with both Bangumi and at least one West platform)
    ew_gaps: List[float] = []
    ew_extremes: List[Dict[str, Any]] = []
    for it in items:
        ez, wz = it.get("east_z"), it.get("west_z")
        if ez is not None and wz is not None:
            gap = round(float(ez) - float(wz), 3)
            ew_gaps.append(gap)
            ew_extremes.append({"id": it["id"], "en": it["en"], "cat": it["reading_category"], "east_minus_west_z": gap})
    ew_extremes.sort(key=lambda r: -abs(r["east_minus_west_z"]))

    # 4. Drop-rate vs raw AniList/Shikimori score & retention effect
    dr_vals: List[float] = []
    dr_scores: List[float] = []
    for it in items:
        if it.get("drop_rate") is not None and it.get("ref_score"):
            dr_vals.append(float(it["drop_rate"]))
            dr_scores.append(float(it["ref_score"]))
    dr_rho, dr_n = _spearman(dr_vals, dr_scores)

    # 5. Cross-media Source vs Anime adaptation gap (anime_cqi_rank - source_cqi_rank)
    linked: List[Dict[str, Any]] = []
    src_sc: List[float] = []
    ani_sc: List[float] = []
    for it in items:
        an = it.get("anime_adaptation")
        if isinstance(an, dict) and an.get("cqi_rank") is not None and it.get("cqi_rank") is not None:
            delta = round(float(an["cqi_rank"]) - float(it["cqi_rank"]), 3)
            src_sc.append(float(it["cqi_rank"]))
            ani_sc.append(float(an["cqi_rank"]))
            linked.append({
                "id": it["id"],
                "en": it["en"],
                "ru": it.get("ru") or "",
                "cat": it["reading_category"],
                "anime_mal_id": str(an.get("mal_id")),
                "anime_en": str(an.get("en") or ""),
                "source_cqi": round(float(it["cqi_rank"]), 3),
                "anime_cqi": round(float(an["cqi_rank"]), 3),
                "anime_minus_source": delta,
                "status": it.get("status"),
                "confidence": it.get("confidence_tier"),
            })
    adapt_rho, adapt_n = _spearman(src_sc, ani_sc)
    deltas = [x["anime_minus_source"] for x in linked]

    by_cat_gap: Dict[str, Dict[str, Any]] = {}
    for cid in ("manga", "light_novel", "manhwa", "manhua", "web_novel"):
        sub_deltas: List[float] = [float(x["anime_minus_source"]) for x in linked if x["cat"] == cid]
        if sub_deltas:
            by_cat_gap[cid] = {
                "n": len(sub_deltas),
                "mean_anime_minus_source": _mean(sub_deltas),
                "median_anime_minus_source": _median(sub_deltas),
                "anime_better_pct": round(100.0 * sum(1 for d in sub_deltas if d > 0) / len(sub_deltas), 1),
            }

    report: Dict[str, Any] = {
        "total_titles": len(items),
        "categories": cats,
        "platform_correlations": pair_corr,
        "east_vs_west": {
            "n_paired": len(ew_gaps),
            "mean_east_minus_west_z": _mean(ew_gaps),
            "median_east_minus_west_z": _median(ew_gaps),
            "largest_divergences": ew_extremes[:10],
        },
        "retention_audit": {
            "n_with_drop_rate": dr_n,
            "mean_drop_rate": _mean(dr_vals),
            "median_drop_rate": _median(dr_vals),
            "spearman_drop_vs_score": dr_rho,
        },
        "adaptation_gap": {
            "n_linked": adapt_n,
            "spearman_source_vs_anime": adapt_rho,
            "mean_anime_minus_source": _mean(deltas),
            "median_anime_minus_source": _median(deltas),
            "anime_better_count": sum(1 for d in deltas if d > 0),
            "source_better_count": sum(1 for d in deltas if d <= 0),
            "by_category": by_cat_gap,
            "top_anime_upgrades": sorted(linked, key=lambda x: -x["anime_minus_source"])[:8],
            "top_read_the_source": sorted(linked, key=lambda x: x["anime_minus_source"])[:8],
        },
    }
    for out_p in (OUT_DATA, OUT_PUB):
        tmp = out_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        os.replace(tmp, out_p)

    print(
        f"[OK] Reading Validation Audit: n={len(items)}, pairs={len(pair_corr)}, "
        f"drop_rho={dr_rho} (n={dr_n}), adapt_rho={adapt_rho} (n={adapt_n}, mean Δ={_mean(deltas):+.3f})"
    )


if __name__ == "__main__":
    main()
