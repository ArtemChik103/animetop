"""
Build Studio & Director Adaptation Index (`public/data/studio_adaptation_index.json`).

Compares every linked Reading Edition source work (manga, light novel, manhwa, manhua,
web novel) against its anime adaptation in `public/data/catalog_index.json`:
  - Overall Honest CQI shift: `delta_cqi = anime.cqi_rank - reading.cqi_rank`
  - Within-corpus Z-score shift per shared axis (plot, characters, pacing, art_vs_animation)
    to remove the known Reading-vs-Anime review scale offset.
  - Studio-level and director-level aggregates (min_n >= 2 pairs, bootstrap 95% CI,
    plus Empirical Bayes shrinkage toward global mean with k=3.0).

Strictly observed real data only. Zero synthetic scores.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import random
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
STAFF_PATH = BASE_DIR / "data" / "anilist_staff_cache.json"
CROSS_CAL_PATH = BASE_DIR / "public" / "data" / "reading_absa_cross_corpus_calibration.json"
OUT_PATH = BASE_DIR / "public" / "data" / "studio_adaptation_index.json"

SHARED_AXES: List[Tuple[str, str, str]] = [
    ("plot", "plot", "plot"),
    ("characters", "characters", "characters"),
    ("pacing", "pacing", "pacing"),
    ("visuals", "art", "animation"),
]


def _mean(vals: List[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def _std(vals: List[float]) -> float:
    if len(vals) < 2:
        return 1.0
    m = _mean(vals)
    var = sum((x - m) ** 2 for x in vals) / (len(vals) - 1)
    return max(1e-6, math.sqrt(var))


def _bootstrap_ci(vals: List[float], seed: int = 42, n_boot: int = 1000) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return round(vals[0], 3), round(vals[0], 3)
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(_mean([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    return round(means[int(0.025 * (n_boot - 1))], 3), round(means[int(0.975 * (n_boot - 1))], 3)


def _director_for(anime: Dict[str, Any], staff_cache: Dict[str, Any]) -> str:
    aid = str(anime.get("id") or "")
    mid = str(anime.get("mal_id") or "")
    ent = staff_cache.get(aid) or staff_cache.get(mid) or {}
    if not isinstance(ent, dict):
        return ""
    dirs = ent.get("directors") or ent.get("director") or []
    if isinstance(dirs, str):
        return dirs.strip()
    if isinstance(dirs, list) and dirs:
        first = dirs[0]
        if isinstance(first, dict):
            return str(first.get("name") or "").strip()
        return str(first).strip()
    return ""


def _build_corpus_axis_stats(rows: List[Dict[str, Any]], key_name: str) -> Tuple[float, float]:
    vals: List[float] = []
    for r in rows:
        asp = r.get("aspects") or {}
        v = asp.get(key_name)
        if v is not None:
            try:
                fv = float(v)
                if 1.0 <= fv <= 10.0:
                    vals.append(fv)
            except (TypeError, ValueError):
                pass
    return _mean(vals), _std(vals)


def main() -> None:
    reading: List[Dict[str, Any]] = json.loads(READING_PATH.read_text(encoding="utf-8"))
    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    staff_cache: Dict[str, Any] = json.loads(STAFF_PATH.read_text(encoding="utf-8")) if STAFF_PATH.exists() else {}
    cross_cal: Dict[str, Any] = json.loads(CROSS_CAL_PATH.read_text(encoding="utf-8")) if CROSS_CAL_PATH.exists() else {}

    anime_by_mal: Dict[str, Dict[str, Any]] = {}
    for a in catalog:
        for k in (a.get("mal_id"), a.get("id")):
            if k is not None:
                anime_by_mal[str(k)] = a

    # Compute within-corpus axis mean/sd for Z-aligned comparison
    r_axis_stats = {label: _build_corpus_axis_stats(reading, rk) for label, rk, _ in SHARED_AXES}
    a_axis_stats = {label: _build_corpus_axis_stats(catalog, ak) for label, _, ak in SHARED_AXES}

    # Global source->anime CQI offset (deduplicated by anime_mal_id so one anime never counts 3x)
    best_pair_by_anime: Dict[str, Dict[str, Any]] = {}
    for r in reading:
        ad = r.get("anime_adaptation")
        if not isinstance(ad, dict):
            continue
        mid = str(ad.get("mal_id") or "")
        a = anime_by_mal.get(mid)
        if not a:
            continue
        r_cqi = float(r.get("cqi_rank") if r.get("cqi_rank") is not None else (r.get("cqi") or 0.0))
        a_cqi = float(a.get("cqi_rank") if a.get("cqi_rank") is not None else (a.get("cqi") or 0.0))
        if r_cqi <= 0 or a_cqi <= 0:
            continue
        studio = str(a.get("studio") or "").strip()
        if studio.lower() in ("unknown", "unknown studio", ""):
            studio = ""
        # Normalize known casing duplicates (e.g. "bones" -> "Bones")
        if studio.lower() == "bones":
            studio = "Bones"
        director = _director_for(a, staff_cache)

        axis_dz: Dict[str, float] = {}
        r_asp = r.get("aspects") or {}
        a_asp = a.get("aspects") or {}
        for label, rk, ak in SHARED_AXES:
            rv, av = r_asp.get(rk), a_asp.get(ak)
            if rv is not None and av is not None:
                rm, rs = r_axis_stats[label]
                am, asd = a_axis_stats[label]
                axis_dz[label] = round(((float(av) - am) / asd) - ((float(rv) - rm) / rs), 3)

        a_models = a.get("absa_models")
        a_dual = (len(a_models) == 2) if isinstance(a_models, list) else (a_models == 2)
        seq = a.get("sequel_info") or {}
        fid = str((seq.get("franchise_id") if isinstance(seq, dict) else "") or (seq.get("root_title") if isinstance(seq, dict) else "") or a.get("mal_id") or a.get("id"))
        cand_pair = {
            "reading_id": str(r.get("id")),
            "reading_en": str(r.get("en") or ""),
            "reading_ru": str(r.get("ru") or ""),
            "reading_category": str(r.get("reading_category") or ""),
            "anime_mal_id": str(a.get("mal_id") or a.get("id")),
            "franchise_id": fid.strip().lower(),
            "anime_en": str(a.get("en") or ""),
            "anime_ru": str(a.get("ru") or ""),
            "anime_year": a.get("year"),
            "studio": studio,
            "director": director,
            "source_cqi": round(r_cqi, 3),
            "anime_cqi": round(a_cqi, 3),
            "delta_cqi": round(a_cqi - r_cqi, 3),
            "axis_dz": axis_dz,
            "dual_absa": bool(r.get("absa_active_models") == 2 and a_dual),
            "_pop": int(r.get("popularity") or 0),
        }
        prev = best_pair_by_anime.get(cand_pair["anime_mal_id"])
        # Prefer dual-ABSA, then more observed Reading popularity
        if prev is None or (cand_pair["dual_absa"], cand_pair["_pop"]) > (prev["dual_absa"], prev["_pop"]):
            best_pair_by_anime[cand_pair["anime_mal_id"]] = cand_pair

    pairs: List[Dict[str, Any]] = []
    for p in best_pair_by_anime.values():
        p.pop("_pop", None)
        pairs.append(p)

    global_deltas = [p["delta_cqi"] for p in pairs]
    global_mean_delta = _mean(global_deltas)
    global_med_delta = sorted(global_deltas)[len(global_deltas) // 2] if global_deltas else 0.0
    for p in pairs:
        p["relative_uplift"] = round(p["delta_cqi"] - global_mean_delta, 3)

    # Global residual by category
    by_cat_raw: Dict[str, List[float]] = defaultdict(list)
    for p in pairs:
        by_cat_raw[p["reading_category"]].append(p["delta_cqi"])
    category_summary = [
        {
            "category": cat,
            "n": len(vals),
            "mean_delta_cqi": round(_mean(vals), 3),
            "ci95": list(_bootstrap_ci(vals, seed=101 + idx)),
        }
        for idx, (cat, vals) in enumerate(sorted(by_cat_raw.items(), key=lambda kv: -len(kv[1])))
    ]

    def _aggregate(
        key_fn: str,
        min_n: int = 3,
        shrink_k: float = 3.0,
        source_pairs: List[Dict[str, Any]] | None = None,
    ) -> List[Dict[str, Any]]:
        buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for p in (source_pairs if source_pairs is not None else pairs):
            name = str(p.get(key_fn) or "").strip()
            if name:
                buckets[name].append(p)
        rows: List[Dict[str, Any]] = []
        for idx, (name, grp) in enumerate(sorted(buckets.items())):
            if len(grp) < min_n:
                continue
            ds = [g["delta_cqi"] for g in grp]
            raw_mean = _mean(ds)
            eb_delta = (len(ds) * raw_mean + shrink_k * global_mean_delta) / (len(ds) + shrink_k)
            eb_uplift = eb_delta - global_mean_delta
            ci_lo, ci_hi = _bootstrap_ci(ds, seed=42 + idx)
            win_rate = sum(1 for g in grp if g["delta_cqi"] > global_mean_delta) / len(grp)
            axis_means: Dict[str, float] = {}
            for label, _, _ in SHARED_AXES:
                avals = [g["axis_dz"][label] for g in grp if label in g["axis_dz"]]
                if len(avals) >= 2:
                    axis_means[label] = round(_mean(avals), 3)
            rows.append({
                "name": name,
                "n": len(grp),
                "mean_source_cqi": round(_mean([g["source_cqi"] for g in grp]), 3),
                "mean_anime_cqi": round(_mean([g["anime_cqi"] for g in grp]), 3),
                "mean_delta_cqi": round(raw_mean, 3),
                "eb_delta_cqi": round(eb_delta, 3),
                "eb_uplift_vs_avg": round(eb_uplift, 3),
                "ci95": [ci_lo, ci_hi],
                "above_avg_rate": round(win_rate, 3),
                "axis_dz": axis_means,
                "best_example": max(grp, key=lambda g: g["delta_cqi"])["anime_en"],
                "worst_example": min(grp, key=lambda g: g["delta_cqi"])["anime_en"],
                "examples": [
                    {
                        "anime_mal_id": g["anime_mal_id"],
                        "anime_en": g["anime_en"],
                        "reading_id": g["reading_id"],
                        "delta_cqi": g["delta_cqi"],
                        "source_cqi": g["source_cqi"],
                        "anime_cqi": g["anime_cqi"],
                    }
                    for g in sorted(grp, key=lambda x: -x["delta_cqi"])[:4]
                ],
            })
        rows.sort(key=lambda r: (-r["eb_uplift_vs_avg"], -r["n"]))
        return rows

    studios = _aggregate("studio", min_n=3, shrink_k=3.0)
    directors = _aggregate("director", min_n=2, shrink_k=3.0)

    # Franchise-deduplicated sensitivity: 1 representative pair per (studio, franchise_id)
    dedup_sf: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for p in pairs:
        st_k = str(p.get("studio") or "").strip()
        fr_k = str(p.get("franchise_id") or p["anime_mal_id"]).strip().lower()
        if not st_k:
            continue
        prev_sf = dedup_sf.get((st_k, fr_k))
        if prev_sf is None or (p["dual_absa"], p["anime_cqi"]) > (prev_sf["dual_absa"], prev_sf["anime_cqi"]):
            dedup_sf[(st_k, fr_k)] = p
    studios_dedup = _aggregate("studio", min_n=2, shrink_k=3.0, source_pairs=list(dedup_sf.values()))

    top_elevated = sorted(pairs, key=lambda p: -p["delta_cqi"])[:12]
    top_dropped = sorted(pairs, key=lambda p: p["delta_cqi"])[:12]

    out = {
        "generated_at": datetime.date.today().isoformat(),
        "total_paired_works": len(pairs),
        "franchise_dedup_pairs": len(dedup_sf),
        "global_mean_delta_cqi": round(global_mean_delta, 3),
        "global_median_delta_cqi": round(global_med_delta, 3),
        "global_delta_ci95": list(_bootstrap_ci(global_deltas, seed=7)),
        "cross_corpus_shift_note": (
            "Anime CQI averages slightly lower than Reading CQI across paired works; "
            "eb_uplift_vs_avg centers each studio/director relative to the global adaptation baseline "
            "with Empirical Bayes shrinkage (k=3.0)."
        ),
        "cross_corpus_absa_ref": {
            "paired_n": cross_cal.get("paired_titles") or cross_cal.get("n_paired"),
            "rho_z": cross_cal.get("rho_z_composite") or cross_cal.get("spearman_z"),
        },
        "category_summary": category_summary,
        "studios": studios,
        "studios_franchise_dedup": studios_dedup,
        "directors": directors,
        "top_elevated_adaptations": top_elevated,
        "top_dropped_adaptations": top_dropped,
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    print(
        f"[OK] Studio Adaptation Index: pairs={len(pairs)}, global_mean_delta={global_mean_delta:+.3f}, "
        f"studios(n>=3)={len(studios)}, directors(n>=2)={len(directors)} -> {OUT_PATH.relative_to(BASE_DIR)}"
    )
    if studios:
        print("  Top 5 studios (EB uplift vs avg):", [(s["name"], s["n"], s["eb_uplift_vs_avg"]) for s in studios[:5]])
        print("  Bottom 5 studios:", [(s["name"], s["n"], s["eb_uplift_vs_avg"]) for s in studios[-5:]])


if __name__ == "__main__":
    main()
