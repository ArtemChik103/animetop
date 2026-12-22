"""
Exports flat CSV and Parquet tables from public/data/catalog_index.json for
researchers, notebooks, DuckDB, Polars, and pandas workflows.
Writes:
  - public/data/catalog.csv
  - public/data/catalog.parquet
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
OUT_CSV = os.path.join(BASE_DIR, "public", "data", "catalog.csv")
OUT_PARQUET = os.path.join(BASE_DIR, "public", "data", "catalog.parquet")


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return round(float(val), 4)
    except (TypeError, ValueError):
        return None


def _flatten_row(it: Dict[str, Any]) -> Dict[str, Any]:
    cult = it.get("cultural") or {}
    votes = cult.get("platform_votes") or {}
    asp = it.get("aspects") or {}
    ps = it.get("preset_scores") or {}
    seq = it.get("sequel_info") or {}
    ret = it.get("retention") or {}
    ci = it.get("ci_95") or [None, None]
    return {
        "global_rank": int(it.get("global_rank") or 0),
        "mal_id": int(it.get("mal_id") or it.get("id") or 0),
        "anilist_id": int(it.get("id") or 0),
        "title_en": str(it.get("en") or ""),
        "title_ru": str(it.get("ru") or ""),
        "title_jp": str(it.get("jp") or ""),
        "year": int(it["year"]) if str(it.get("year") or "").isdigit() else None,
        "studio": str(it.get("studio") or ""),
        "format_type": str(it.get("format_type") or ""),
        "country": str(it.get("country") or "JP"),
        "is_donghua": bool(it.get("is_donghua")),
        "primary_genre": str(it.get("primary_genre") or ""),
        "genres": "|".join(str(g) for g in (it.get("genres") or [])),
        "tags_top": "|".join(str(t) for t in (it.get("tags_top") or [])[:8]),
        "members": int(it.get("members") or 0),
        "mal_score": _safe_float(it.get("mal_score")),
        "cqi_rank": _safe_float(it.get("cqi_rank")),
        "cqi_point": _safe_float(it.get("cqi")),
        "delta_vs_mal": _safe_float(it.get("delta")),
        "ci_95_low": _safe_float(ci[0] if len(ci) > 0 else None),
        "ci_95_high": _safe_float(ci[1] if len(ci) > 1 else None),
        "genre_z": _safe_float(it.get("genre_z")),
        "kemeny_rank": int(it["kemeny_rank"]) if it.get("kemeny_rank") is not None else None,
        "cqi_curator": _safe_float((ps.get("curator") or {}).get("cqi_rank")),
        "cqi_critics": _safe_float((ps.get("critics") or {}).get("cqi_rank")),
        "cqi_reviews_first": _safe_float((ps.get("reviews_first") or {}).get("cqi_rank")),
        "cqi_hall_of_fame": _safe_float((ps.get("hall_of_fame") or {}).get("cqi_rank")),
        "rev_adj": _safe_float(it.get("rev_adj")),
        "passion_adj": _safe_float(it.get("passion_adj")),
        "peak_adj": _safe_float(it.get("peak_adj")),
        "niche_adj": _safe_float(it.get("niche_adj")),
        "is_hidden_gem": bool(it.get("is_hidden_gem")),
        "is_sequel": bool(seq.get("is_sequel")),
        "franchise_id": str(seq.get("franchise_id") or ""),
        "retention_rate": _safe_float(ret.get("retention_rate")),
        "cri": _safe_float(cult.get("cri")),
        "z_east": _safe_float(cult.get("z_east")),
        "z_west": _safe_float(cult.get("z_west")),
        "votes_bangumi": int(votes.get("bangumi") or 0),
        "votes_anidb": int(votes.get("anidb") or 0),
        "votes_filmarks": int(votes.get("filmarks") or 0),
        "observed_platforms": "|".join(str(p) for p in (cult.get("observed_platforms") or [])),
        "absa_plot": _safe_float(asp.get("plot")),
        "absa_animation": _safe_float(asp.get("animation")),
        "absa_sound": _safe_float(asp.get("sound")),
        "absa_characters": _safe_float(asp.get("characters")),
        "absa_pacing": _safe_float(asp.get("pacing")),
        "absa_source": str(it.get("absa_source") or ""),
        "absa_disagreement": _safe_float(it.get("absa_disagreement")),
        "absa_models": "|".join(str(m) for m in (it.get("absa_models") or [])),
        "timeline_trend": _safe_float(it.get("timeline_trend")),
        "collections": "|".join(str(c) for c in (it.get("collections") or [])),
        "url": f"https://artemchik103.github.io/animetop/anime/{int(it.get('mal_id') or it.get('id') or 0)}/",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    rows = [_flatten_row(it) for it in catalog]
    df = pd.DataFrame(rows)
    tmp_csv = OUT_CSV + ".tmp"
    df.to_csv(tmp_csv, index=False, encoding="utf-8")
    os.replace(tmp_csv, OUT_CSV)

    tmp_pq = OUT_PARQUET + ".tmp"
    df.to_parquet(tmp_pq, index=False, engine="pyarrow", compression="snappy")
    os.replace(tmp_pq, OUT_PARQUET)

    print(
        f"[OK] Exported {len(df)} rows x {len(df.columns)} cols -> "
        f"catalog.csv ({os.path.getsize(OUT_CSV) / 1024:.1f} KB), "
        f"catalog.parquet ({os.path.getsize(OUT_PARQUET) / 1024:.1f} KB)"
    )


if __name__ == "__main__":
    main()
