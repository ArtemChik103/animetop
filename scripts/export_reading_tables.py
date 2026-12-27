"""
Exports flat researcher-friendly tables for Reading Edition (`1,019` rows):
  - public/data/reading.csv
  - public/data/reading.parquet
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_CSV = os.path.join(BASE_DIR, "public", "data", "reading.csv")
OUT_PARQUET = os.path.join(BASE_DIR, "public", "data", "reading.parquet")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    items: List[Dict[str, Any]] = json.load(open(IN_PATH, encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for it in items:
        plats = it.get("platforms") or {}
        asp = it.get("aspects") or {}
        rx = it.get("mal_reactions") or {}
        an = it.get("anime_adaptation") or {}
        obs = it.get("observed_platforms") or []
        rows.append({
            "global_rank": it.get("global_rank"),
            "id": str(it.get("id") or ""),
            "mal_id": str(it.get("mal_id")) if it.get("mal_id") is not None and str(it.get("mal_id")) != "" else None,
            "reading_category": it.get("reading_category"),
            "en": it.get("en"),
            "romaji": it.get("romaji"),
            "ru": it.get("ru"),
            "country": it.get("country"),
            "status": it.get("status"),
            "year": it.get("year"),
            "chapters": it.get("chapters"),
            "volumes": it.get("volumes"),
            "popularity": it.get("popularity"),
            "favourites": it.get("favourites"),
            "cqi": it.get("cqi"),
            "cqi_rank": it.get("cqi_rank"),
            "ref_score": it.get("ref_score"),
            "delta_vs_ref": it.get("delta_vs_ref"),
            "east_z": it.get("east_z"),
            "west_z": it.get("west_z"),
            "drop_rate": it.get("drop_rate"),
            "ret_adj": it.get("ret_adj"),
            "status_adj": it.get("status_adj"),
            "len_adj": it.get("len_adj"),
            "confidence_score": it.get("confidence_score"),
            "confidence_tier": it.get("confidence_tier"),
            "obs_platforms_count": len(obs),
            "obs_platforms": "|".join(str(p) for p in obs),
            "score_anilist": (plats.get("anilist") or {}).get("score"),
            "score_shikimori": (plats.get("shikimori") or {}).get("score"),
            "score_bangumi": (plats.get("bangumi") or {}).get("score"),
            "score_mangadex": (plats.get("mangadex") or {}).get("score"),
            "votes_bangumi": (plats.get("bangumi") or {}).get("votes"),
            "votes_mangadex": (plats.get("mangadex") or {}).get("votes"),
            "anime_mal_id": str(an.get("mal_id")) if isinstance(an, dict) and an.get("mal_id") is not None else None,
            "adaptation_delta": it.get("adaptation_delta"),
            "absa_active_models": it.get("absa_active_models"),
            "absa_disagreement": it.get("absa_disagreement"),
            "absa_plot": (asp.get("plot") or {}).get("score") if isinstance(asp.get("plot"), dict) else asp.get("plot"),
            "absa_art": (asp.get("art") or {}).get("score") if isinstance(asp.get("art"), dict) else asp.get("art"),
            "absa_worldbuilding": (asp.get("worldbuilding") or {}).get("score") if isinstance(asp.get("worldbuilding"), dict) else asp.get("worldbuilding"),
            "absa_characters": (asp.get("characters") or {}).get("score") if isinstance(asp.get("characters"), dict) else asp.get("characters"),
            "absa_pacing": (asp.get("pacing") or {}).get("score") if isinstance(asp.get("pacing"), dict) else asp.get("pacing"),
            "mal_rx_overall": rx.get("overall"),
            "mal_rx_substantive": rx.get("substantive"),
            "mal_rx_meme_filtered": rx.get("meme_filtered"),
            "genres": "|".join(str(g) for g in (it.get("genres") or [])),
        })

    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV + ".tmp", index=False, encoding="utf-8")
    os.replace(OUT_CSV + ".tmp", OUT_CSV)
    df.to_parquet(OUT_PARQUET + ".tmp", index=False)
    os.replace(OUT_PARQUET + ".tmp", OUT_PARQUET)
    print(
        f"[OK] Exported Reading tables: {df.shape[0]} rows x {df.shape[1]} cols -> "
        f"reading.csv ({os.path.getsize(OUT_CSV)/1024:.1f} KB), "
        f"reading.parquet ({os.path.getsize(OUT_PARQUET)/1024:.1f} KB)",
        flush=True,
    )


if __name__ == "__main__":
    main()
