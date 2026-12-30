"""
Cross-Era Score Inflation: Reading Edition (1980s-2020s) vs Anime (1960s-2020s).
Strictly observed ratings only — zero synthetic values.
Writes public/data/reading_vs_anime_inflation_report.json.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "reading_vs_anime_inflation_report.json"


def _decade_label(yr: Any) -> str | None:
    if yr is None:
        return None
    try:
        y = int(yr)
    except (TypeError, ValueError):
        return None
    if y < 1960 or y > 2026:
        return None
    if y < 1990:
        return "1980s_and_earlier"
    return f"{(y // 10) * 10}s"


def _mean_or_none(vals: List[float]) -> float | None:
    return round(statistics.mean(vals), 3) if vals else None


def _slope_per_decade(points: List[tuple[float, float]]) -> float | None:
    if len(points) < 2:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    xm = statistics.mean(xs)
    ym = statistics.mean(ys)
    num = sum((x - xm) * (y - ym) for x, y in zip(xs, ys, strict=True))
    den = sum((x - xm) ** 2 for x in xs)
    if den <= 1e-9:
        return None
    return round(10.0 * (num / den), 3)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    anime_dec = json.loads((PUB / "decade_inflation_report.json").read_text(encoding="utf-8"))
    rc = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))

    by_dec: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_cat_pts: Dict[str, List[tuple[float, float]]] = defaultdict(list)
    plat_pts: Dict[str, List[tuple[float, float]]] = defaultdict(list)

    for r in rc:
        yr = r.get("year")
        dl = _decade_label(yr)
        if not dl:
            continue
        by_dec[dl].append(r)
        yf = float(yr)
        plats = r.get("platforms") or {}
        for pk in ("anilist", "shikimori", "bangumi", "mangadex"):
            sc = float(((plats.get(pk) or {}).get("score")) or 0)
            if sc > 0:
                plat_pts[pk].append((yf, sc))
        plat_pts["cqi_rank"].append((yf, float(r.get("cqi_rank") or r.get("cqi") or 0)))
        cat = str(r.get("reading_category") or "")
        if cat and plats.get("anilist"):
            by_cat_pts[cat].append((yf, float(plats["anilist"]["score"])))

    order = ["1980s_and_earlier", "1990s", "2000s", "2010s", "2020s"]
    reading_rows: List[Dict[str, Any]] = []
    for dk in order:
        grp = by_dec.get(dk) or []
        if not grp:
            continue
        def _vals(pk: str, rows: List[Dict[str, Any]] = grp) -> List[float]:
            return [
                float(((x.get("platforms") or {}).get(pk) or {}).get("score"))
                for x in rows
                if float(((x.get("platforms") or {}).get(pk) or {}).get("score") or 0) > 0
            ]
        al = _vals("anilist")
        sh = _vals("shikimori")
        bg = _vals("bangumi")
        md = _vals("mangadex")
        cq = [float(x.get("cqi_rank") or x.get("cqi") or 0) for x in grp]
        reading_rows.append({
            "decade": dk,
            "n": len(grp),
            "anilist_mean": _mean_or_none(al),
            "shikimori_mean": _mean_or_none(sh),
            "bangumi_mean": _mean_or_none(bg),
            "mangadex_mean": _mean_or_none(md),
            "cqi_rank_mean": _mean_or_none(cq),
            "delta_cqi_minus_al": round(statistics.mean(cq) - statistics.mean(al), 3) if al and cq else None,
        })

    # Compute slopes per decade & Spearman vs year on Reading
    reading_trends: Dict[str, Any] = {}
    for pk, pts in plat_pts.items():
        if len(pts) < 20:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        rho, pval = spearmanr(xs, ys)
        reading_trends[pk] = {
            "n": len(pts),
            "slope_per_decade": _slope_per_decade(pts),
            "spearman_year_vs_score": round(float(rho), 4),
            "p_value": round(float(pval), 6),
        }

    # Reading by-category slope (AniList score vs year)
    cat_trends: Dict[str, Any] = {}
    for cat, pts in sorted(by_cat_pts.items()):
        if len(pts) < 20:
            continue
        rho, _ = spearmanr([p[0] for p in pts], [p[1] for p in pts])
        cat_trends[cat] = {
            "n": len(pts),
            "slope_per_decade": _slope_per_decade(pts),
            "spearman_year_vs_al": round(float(rho), 4),
        }

    # Comparable Anime summary (1980s->2020s)
    a_rows = {r["decade"]: r for r in (anime_dec.get("rows") or [])}
    comparable_deltas: Dict[str, Any] = {}
    for key_lbl, a_key, r_key in (
        ("anilist", "anilist_mean", "anilist_mean"),
        ("bangumi", "bangumi_mean", "bangumi_mean"),
        ("cqi", "cqi_mean", "cqi_rank_mean"),
    ):
        a90 = (a_rows.get("1990s") or {}).get(a_key)
        a20 = (a_rows.get("2020s") or {}).get(a_key)
        r90 = next((x[r_key] for x in reading_rows if x["decade"] == "1990s"), None)
        r20 = next((x[r_key] for x in reading_rows if x["decade"] == "2020s"), None)
        comparable_deltas[key_lbl] = {
            "anime_1990s_to_2020s": round(float(a20) - float(a90), 3) if a90 is not None and a20 is not None else None,
            "reading_1990s_to_2020s": round(float(r20) - float(r90), 3) if r90 is not None and r20 is not None else None,
        }

    out = {
        "schema": "reading_vs_anime_inflation_v1",
        "reading_total_dated": sum(r["n"] for r in reading_rows),
        "anime_total": int(anime_dec.get("total_titles") or 0),
        "reading_rows": reading_rows,
        "anime_rows": anime_dec.get("rows") or [],
        "reading_trends": reading_trends,
        "reading_category_trends_anilist": cat_trends,
        "comparable_1990s_to_2020s": comparable_deltas,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Reading vs Anime Inflation: dated={out['reading_total_dated']}, comparable_1990s_2020s={comparable_deltas}")
    for pk, st in reading_trends.items():
        print(f"  Reading {pk:10s}: n={st['n']:4d} slope/dec={st['slope_per_decade']:+.3f} ρ={st['spearman_year_vs_score']:+.4f}")


if __name__ == "__main__":
    main()
