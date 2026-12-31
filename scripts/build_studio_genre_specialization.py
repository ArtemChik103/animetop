"""
Studio × Genre Specialization Index (Empirical Bayes shrunk uplift vs global genre mean).
Computed strictly over observed Anime catalog titles (3,835 unique works).
Writes public/data/studio_genre_specialization.json.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "studio_genre_specialization.json"

SHRINK_K = 4.0  # EB pseudo-count


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    genre_vals: Dict[str, List[float]] = defaultdict(list)
    studio_genre_vals: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    studio_all: Dict[str, List[float]] = defaultdict(list)
    studio_best_title: Dict[tuple[str, str], Dict[str, Any]] = {}

    for it in cat:
        st = str(it.get("studio") or "").strip()
        if not st or "unknown" in st.lower():
            continue
        cqi = float(it.get("cqi_rank") or it.get("cqi") or 0.0)
        studio_all[st].append(cqi)
        for g in it.get("genres") or []:
            gs = str(g).strip()
            if not gs:
                continue
            genre_vals[gs].append(cqi)
            studio_genre_vals[st][gs].append(cqi)
            key = (st, gs)
            if key not in studio_best_title or cqi > studio_best_title[key]["cqi_rank"]:
                studio_best_title[key] = {"mal_id": it.get("mal_id") or it.get("id"), "en": it.get("en"), "cqi_rank": round(cqi, 3)}

    genre_means = {g: statistics.mean(vs) for g, vs in genre_vals.items() if len(vs) >= 20}
    global_mean = statistics.mean(float(it.get("cqi_rank") or it.get("cqi") or 0.0) for it in cat)

    studios_out: List[Dict[str, Any]] = []
    flat_pairs: List[Dict[str, Any]] = []

    for st, all_vs in studio_all.items():
        if len(all_vs) < 10:
            continue
        st_mean = statistics.mean(all_vs)
        st_uplift_all = st_mean - global_mean
        g_rows: List[Dict[str, Any]] = []
        for g, vs in studio_genre_vals[st].items():
            if len(vs) < 3 or g not in genre_means:
                continue
            raw_vs_genre = statistics.mean(vs) - genre_means[g]
            # Residual specialization beyond the studio's own overall strength
            raw_spec = raw_vs_genre - st_uplift_all
            eb_vs_genre = (len(vs) / (len(vs) + SHRINK_K)) * raw_vs_genre
            eb_spec = (len(vs) / (len(vs) + SHRINK_K)) * raw_spec
            row = {
                "studio": st,
                "genre": g,
                "n": len(vs),
                "mean_cqi": round(statistics.mean(vs), 3),
                "genre_mean_cqi": round(genre_means[g], 3),
                "eb_uplift_vs_genre": round(eb_vs_genre, 3),
                "eb_specialization": round(eb_spec, 3),
                "flagship": studio_best_title[(st, g)],
            }
            g_rows.append(row)
            flat_pairs.append(row)
        if not g_rows:
            continue
        g_rows.sort(key=lambda r: -r["eb_specialization"])
        studios_out.append({
            "studio": st,
            "total_titles": len(all_vs),
            "studio_mean_cqi": round(st_mean, 3),
            "signature_genre": g_rows[0],
            "weakest_genre": g_rows[-1],
            "genres": g_rows[:6],
        })

    studios_out.sort(key=lambda r: (-r["studio_mean_cqi"], -r["total_titles"]))
    flat_pairs.sort(key=lambda r: -r["eb_uplift_vs_genre"])

    # Pick flagship heatmap studios (high title count & recognizable identities)
    top_matrix_studios = [r["studio"] for r in sorted(studios_out, key=lambda x: -x["total_titles"])[:12]]
    top_matrix_genres = ["Action", "Drama", "Comedy", "Sci-Fi", "Fantasy", "Slice of Life", "Mystery", "Romance"]
    matrix_lookup = {(p["studio"], p["genre"]): p for p in flat_pairs}
    heatmap = []
    for st in top_matrix_studios:
        row_cells = {}
        for g in top_matrix_genres:
            ent = matrix_lookup.get((st, g))
            row_cells[g] = {"n": ent["n"], "eb_spec": ent["eb_specialization"], "eb_uplift": ent["eb_uplift_vs_genre"]} if ent else None
        heatmap.append({"studio": st, "cells": row_cells})

    out = {
        "schema": "studio_genre_specialization_v1",
        "shrink_k": SHRINK_K,
        "min_studio_titles": 10,
        "min_pair_titles": 3,
        "studios_count": len(studios_out),
        "pairs_count": len(flat_pairs),
        "global_mean_cqi": round(global_mean, 3),
        "studios": studios_out,
        "top_specialists": flat_pairs[:15],
        "heatmap_genres": top_matrix_genres,
        "heatmap": heatmap,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] Studio x Genre Specialization: studios={len(studios_out)}, pairs={len(flat_pairs)}")
    for s in studios_out[:5]:
        print(f"  {s['studio']:22s} (n={s['total_titles']:3d}, CQI={s['studio_mean_cqi']:.2f}) -> best={s['signature_genre']['genre']} ({s['signature_genre']['eb_specialization']:+.3f}) | weak={s['weakest_genre']['genre']} ({s['weakest_genre']['eb_specialization']:+.3f})")


if __name__ == "__main__":
    main()
