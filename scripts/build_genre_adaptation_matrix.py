"""
Genre & Source-Category Adaptation Matrix (`public/data/genre_adaptation_matrix.json`).

Analyzes all deduplicated paired Reading -> Anime adaptations (n ~ 315 unique anime)
grouped by:
  - Anime genre (genres with n >= 8 paired works, 2,000x seeded bootstrap CIs)
  - Source category (manga, light_novel, web_novel, manhwa, manhua)

Strictly observed real data only. Zero synthetic scores.
"""

from __future__ import annotations

import datetime
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "genre_adaptation_matrix.json"


def _boot_ci(vals: List[float], seed: int = 42, n_boot: int = 2000) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return round(vals[0], 4), round(vals[0], 4)
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return round(means[int(0.025 * (n_boot - 1))], 4), round(means[int(0.975 * (n_boot - 1))], 4)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    reading = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))
    catalog = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    cat_map = {str(x.get("mal_id") or x.get("id")): x for x in catalog}

    # Deduplicate by anime_mal_id (prefer higher Reading popularity)
    best: Dict[str, Dict[str, Any]] = {}
    for r in reading:
        ad = r.get("anime_adaptation")
        if not isinstance(ad, dict):
            continue
        mid = str(ad.get("mal_id") or "")
        a = cat_map.get(mid)
        if not a:
            continue
        src = float(r.get("cqi_rank") if r.get("cqi_rank") is not None else (r.get("cqi") or 0.0))
        ani = float(a.get("cqi_rank") if a.get("cqi_rank") is not None else (a.get("cqi") or 0.0))
        if src <= 0 or ani <= 0:
            continue
        cand = {
            "anime_mal_id": mid,
            "reading_category": str(r.get("reading_category") or "unknown"),
            "source_cqi": src,
            "anime_cqi": ani,
            "delta_cqi": ani - src,
            "_pop": int(r.get("popularity") or 0),
        }
        prev = best.get(mid)
        if prev is None or cand["_pop"] > prev["_pop"]:
            best[mid] = cand
    pairs: List[Dict[str, Any]] = list(best.values())
    by_genre: Dict[str, List[Tuple[float, float, float]]] = defaultdict(list)
    by_cat: Dict[str, List[Tuple[float, float, float]]] = defaultdict(list)

    for p in pairs:
        mid = str(p.get("anime_mal_id") or "")
        a = cat_map.get(mid) or {}
        src = float(p.get("source_cqi") or 0.0)
        ani = float(p.get("anime_cqi") or 0.0)
        dlt = float(p.get("delta_cqi") if p.get("delta_cqi") is not None else (ani - src))
        if src <= 0 or ani <= 0:
            continue
        rcat = str(p.get("reading_category") or "unknown")
        by_cat[rcat].append((src, ani, dlt))
        genres = a.get("genres") or []
        if isinstance(genres, str):
            genres = [g.strip() for g in genres.split(",") if g.strip()]
        seen_g = set()
        for g in genres:
            gs = str(g).strip()
            if gs and gs not in seen_g:
                seen_g.add(gs)
                by_genre[gs].append((src, ani, dlt))

    genre_rows = []
    for g, vals in by_genre.items():
        if len(vals) < 8:
            continue
        ds = [v[2] for v in vals]
        srcs = [v[0] for v in vals]
        anis = [v[1] for v in vals]
        ci = _boot_ci(ds, seed=300 + len(g))
        beat_pct = round(100.0 * sum(1 for v in ds if v > 0) / len(ds), 1)
        genre_rows.append({
            "genre": g,
            "n": len(vals),
            "mean_source_cqi": round(sum(srcs) / len(srcs), 3),
            "mean_anime_cqi": round(sum(anis) / len(anis), 3),
            "mean_delta_cqi": round(sum(ds) / len(ds), 4),
            "delta_ci95": list(ci),
            "anime_beats_source_pct": beat_pct,
        })
    genre_rows.sort(key=lambda r: -r["mean_delta_cqi"])

    cat_rows = []
    for c, vals in by_cat.items():
        ds = [v[2] for v in vals]
        srcs = [v[0] for v in vals]
        anis = [v[1] for v in vals]
        ci = _boot_ci(ds, seed=500 + len(c))
        cat_rows.append({
            "reading_category": c,
            "n": len(vals),
            "mean_source_cqi": round(sum(srcs) / len(srcs), 3),
            "mean_anime_cqi": round(sum(anis) / len(anis), 3),
            "mean_delta_cqi": round(sum(ds) / len(ds), 4),
            "delta_ci95": list(ci),
            "anime_beats_source_pct": round(100.0 * sum(1 for v in ds if v > 0) / len(ds), 1),
        })
    cat_rows.sort(key=lambda r: -r["n"])

    all_d = [float(p["delta_cqi"]) for p in pairs if p.get("delta_cqi") is not None]
    payload = {
        "schema": "genre_adaptation_matrix_v1",
        "generated_at": datetime.date.today().isoformat(),
        "bootstrap_iters": 2000,
        "total_unique_pairs": len(pairs),
        "global_mean_delta_cqi": round(sum(all_d) / max(1, len(all_d)), 4),
        "by_genre": genre_rows,
        "by_source_category": cat_rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: pairs={len(pairs)}, genres(n>=8)={len(genre_rows)}, "
        f"top={genre_rows[0]['genre']} ({genre_rows[0]['mean_delta_cqi']:+.4f}), "
        f"bot={genre_rows[-1]['genre']} ({genre_rows[-1]['mean_delta_cqi']:+.4f})"
    )


if __name__ == "__main__":
    main()
