"""
Build '2026 Year in Review: Hype vs Honest CQI' report from the four 2026 seasonal
collections plus year_2026.json (zero synthetic data).
Writes public/data/retro_2026_report.json.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COL_DIR = os.path.join(BASE_DIR, "public", "data", "collections")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "retro_2026_report.json")


def _cqi_val(x: Dict[str, Any]) -> float:
    return float(x["cqi_rank"] if x.get("cqi_rank") is not None else (x.get("cqi") or 0.0))


def _mal_val(x: Dict[str, Any]) -> float:
    return float(x.get("mal_score") or 0.0)


def _is_season_newcomer(x: Dict[str, Any]) -> bool:
    if (x.get("sequel_info") or {}).get("is_sequel"):
        return False
    fmt = str(x.get("format_type") or "").lower()
    if fmt == "long_running":
        return False
    age = x.get("age_months")
    if age is not None and float(age) > 15:
        return False
    yr = x.get("year")
    if yr is not None and int(yr) < 2025:
        return False
    return True


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    season_specs = [
        ("2026-winter", "Winter 2026", "season_2026_winter.json"),
        ("2026-spring", "Spring 2026", "season_2026_spring.json"),
        ("2026-summer", "Summer 2026", "season_2026_summer.json"),
        ("2026-fall", "Fall 2026", "season_2026_fall.json"),
    ]
    seasons_out: List[Dict[str, Any]] = []
    by_mal_season: Dict[str, str] = {}
    for sid, label, fname in season_specs:
        fpath = os.path.join(COL_DIR, fname)
        if not os.path.exists(fpath):
            continue
        raw = json.load(open(fpath, encoding="utf-8"))
        items = raw.get("items", raw) if isinstance(raw, dict) else raw
        if not items:
            continue
        for it in items:
            mid = str(it.get("mal_id") or it.get("id"))
            if mid not in by_mal_season:
                by_mal_season[mid] = label
        n = len(items)
        avg_cqi = sum(_cqi_val(x) for x in items) / n
        avg_mal = sum(_mal_val(x) for x in items) / n
        high_pct = round(100.0 * sum(1 for x in items if x.get("confidence_tier") == "high") / n, 1)
        top_new = next(
            (x for x in items if _is_season_newcomer(x)),
            next((x for x in items if not (x.get("sequel_info") or {}).get("is_sequel")), items[0]),
        )
        seasons_out.append({
            "id": sid,
            "label": label,
            "count": n,
            "avg_cqi": round(avg_cqi, 3),
            "avg_mal": round(avg_mal, 3),
            "avg_delta": round(avg_cqi - avg_mal, 3),
            "high_conf_pct": high_pct,
            "top_title": _slim_row(items[0], label),
            "top_new_title": _slim_row(top_new, label),
        })

    yr_path = os.path.join(COL_DIR, "year_2026.json")
    yr_raw = json.load(open(yr_path, encoding="utf-8")) if os.path.exists(yr_path) else []
    yr_items = yr_raw.get("items", yr_raw) if isinstance(yr_raw, dict) else yr_raw

    slim_yr = [_slim_row(x, by_mal_season.get(str(x.get("mal_id") or x.get("id")), "2026")) for x in yr_items]
    by_studio: Dict[str, List[float]] = defaultdict(list)
    by_genre: Dict[str, List[float]] = defaultdict(list)
    for x in yr_items:
        st = str(x.get("studio") or "").strip()
        if st and st.lower() not in ("unknown", "none", "n/a"):
            by_studio[st].append(_cqi_val(x))
        for g in x.get("genres") or []:
            by_genre[str(g)].append(_cqi_val(x))

    studios_rows: List[Dict[str, Any]] = [
        {"studio": st, "n": len(vs), "avg_cqi": round(sum(vs) / len(vs), 3)}
        for st, vs in by_studio.items()
        if len(vs) >= 2
    ]
    studios_2026 = sorted(studios_rows, key=lambda r: (-float(r["avg_cqi"]), -int(r["n"])))[:12]
    genres_rows: List[Dict[str, Any]] = [
        {"genre": g, "n": len(vs), "avg_cqi": round(sum(vs) / len(vs), 3)}
        for g, vs in by_genre.items()
        if len(vs) >= 5
    ]
    genres_2026 = sorted(genres_rows, key=lambda r: -float(r["avg_cqi"]))[:10]

    # Separate hype vs sleepers strictly from real observed metrics
    risers = sorted(slim_yr, key=lambda r: -r["delta"])[:8]
    overhyped = sorted(slim_yr, key=lambda r: r["delta"])[:8]
    east_favs = sorted([r for r in slim_yr if r["east_minus_west"] is not None], key=lambda r: -(r["east_minus_west"] or 0))[:6]
    west_favs = sorted([r for r in slim_yr if r["east_minus_west"] is not None], key=lambda r: (r["east_minus_west"] or 0))[:6]
    top_newcomers = [_slim_row(x, by_mal_season.get(str(x.get("mal_id") or x.get("id")), "2026")) for x in yr_items if _is_season_newcomer(x)][:10]

    avg_yr_cqi = round(sum(r["cqi_rank"] for r in slim_yr) / max(1, len(slim_yr)), 3)
    avg_yr_mal = round(sum(r["mal_score"] for r in slim_yr) / max(1, len(slim_yr)), 3)

    payload = {
        "year": 2026,
        "snapshot_date": "2026-12-26",
        "total_year_titles": len(slim_yr),
        "avg_cqi": avg_yr_cqi,
        "avg_mal": avg_yr_mal,
        "avg_delta": round(avg_yr_cqi - avg_yr_mal, 3),
        "seasons": seasons_out,
        "top10_overall": slim_yr[:10],
        "top10_newcomers": top_newcomers,
        "biggest_risers_vs_mal": risers,
        "biggest_overhyped_vs_mal": overhyped,
        "east_favorites": east_favs,
        "west_favorites": west_favs,
        "studios": studios_2026,
        "genres": genres_2026,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)
    print(f"[OK] 2026 Retro report: {len(slim_yr)} titles, avg CQI={avg_yr_cqi} vs MAL={avg_yr_mal}, seasons={len(seasons_out)} -> {OUT_PATH}")


def _slim_row(x: Dict[str, Any], season: str = "") -> Dict[str, Any]:
    cqi = _cqi_val(x)
    mal = _mal_val(x)
    cult = x.get("cultural") or {}
    ze = cult.get("z_east")
    zw = cult.get("z_west")
    return {
        "mal_id": str(x.get("mal_id") or x.get("id")),
        "en": str(x.get("en") or ""),
        "ru": str(x.get("ru") or ""),
        "studio": str(x.get("studio") or "Unknown"),
        "season": season,
        "members": int(x.get("members") or 0),
        "mal_score": round(mal, 2),
        "cqi_rank": round(cqi, 3),
        "delta": round(cqi - mal, 3),
        "east_minus_west": round(float(ze) - float(zw), 3) if ze is not None and zw is not None else None,
        "confidence_tier": str(x.get("confidence_tier") or "low"),
        "is_sequel": bool((x.get("sequel_info") or {}).get("is_sequel")),
    }


if __name__ == "__main__":
    main()
