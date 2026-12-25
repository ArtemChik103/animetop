"""
Aspect-level Source vs Anime gap audit (Item 4):
Compares blind 2-model ABSA profiles of Reading Edition sources (manga/LN/manhwa/manhua/WN)
against their linked anime adaptations in catalog_index.json across shared axes
(plot, characters, pacing, plus art vs animation).

Also attaches available why_loved / why_loved_en / main_complaint / aspects into
public/data/reading_catalog.json and writes public/data/reading_absa_gap_report.json.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIME_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
READING_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
READING_ABSA_PATH = os.path.join(BASE_DIR, "data", "reading_absa_cache.json")
OUT_REPORT = os.path.join(BASE_DIR, "public", "data", "reading_absa_gap_report.json")


def _get_score(asp: Dict[str, Any], key: str) -> float | None:
    v = (asp or {}).get(key)
    if isinstance(v, dict):
        v = v.get("score")
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.exists(READING_ABSA_PATH):
        print(f"Missing {READING_ABSA_PATH}; run build_reading_absa_cache.py first.")
        return
    r_absa = json.load(open(READING_ABSA_PATH, encoding="utf-8"))
    reading = json.load(open(READING_PATH, encoding="utf-8"))
    anime = json.load(open(ANIME_PATH, encoding="utf-8"))
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime}

    attached = 0
    for it in reading:
        ent = r_absa.get(str(it["id"]))
        if isinstance(ent, dict) and ent.get("aspects"):
            it["aspects"] = ent["aspects"]
            it["absa_models"] = ent.get("models") or []
            if ent.get("why_loved"):
                it["why_loved"] = ent["why_loved"]
            if ent.get("why_loved_en"):
                it["why_loved_en"] = ent["why_loved_en"]
            if ent.get("main_complaint"):
                it["main_complaint"] = ent["main_complaint"]
            attached += 1

    for path in (READING_PATH, READING_DATA_PATH):
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(reading, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)

    axis_pairs = [("plot", "plot"), ("characters", "characters"), ("pacing", "pacing"), ("art", "animation")]
    axis_stats: List[Dict[str, Any]] = []
    worst_losses: List[Dict[str, Any]] = []
    biggest_upgrades: List[Dict[str, Any]] = []
    paired_rows = []

    # Compute within-corpus z-scored scores across the entire reading & anime pools to isolate true adaptation loss
    import math as _math
    corpus_stats: Dict[str, Dict[str, tuple[float, float]]] = {"src": {}, "an": {}}
    for rk, ak in axis_pairs:
        sv = [v for it in reading if (v := _get_score(it.get("aspects") or {}, rk)) is not None]
        av = [v for an in anime if (v := _get_score(an.get("aspects") or {}, ak)) is not None]
        if len(sv) >= 5:
            sm = sum(sv) / len(sv)
            ss = _math.sqrt(sum((x - sm) ** 2 for x in sv) / len(sv)) or 1.0
            corpus_stats["src"][rk] = (sm, ss)
        if len(av) >= 5:
            am = sum(av) / len(av)
            as_ = _math.sqrt(sum((x - am) ** 2 for x in av) / len(av)) or 1.0
            corpus_stats["an"][ak] = (am, as_)

    for it in reading:
        adapt = it.get("anime_adaptation")
        if not isinstance(adapt, dict) or not it.get("aspects"):
            continue
        an = anime_by_mal.get(str(adapt.get("mal_id") or ""))
        if not an or not an.get("aspects"):
            continue
        deltas: Dict[str, float] = {}
        z_deltas: Dict[str, float] = {}
        for rk, ak in axis_pairs:
            rv_s = _get_score(it["aspects"], rk)
            av_s = _get_score(an["aspects"], ak)
            if rv_s is not None and av_s is not None:
                k = f"{ak}_vs_{rk}"
                deltas[k] = round(av_s - rv_s, 3)
                if rk in corpus_stats["src"] and ak in corpus_stats["an"]:
                    sm, ss = corpus_stats["src"][rk]
                    am, as_ = corpus_stats["an"][ak]
                    z_deltas[k] = round(((av_s - am) / as_) - ((rv_s - sm) / ss), 3)
        if deltas:
            paired_rows.append({"id": it["id"], "en": it["en"], "cat": it["reading_category"], "anime_mal_id": an["mal_id"], "deltas": deltas, "z_deltas": z_deltas})

    # Compute relative (mean-centered across all axes) delta to separate cross-corpus positivity shift from axis-level adaptation differences
    all_raw_deltas = [v for r in paired_rows for v in r["deltas"].values()]
    global_shift = sum(all_raw_deltas) / len(all_raw_deltas) if all_raw_deltas else 0.0
    for rk, ak in axis_pairs:
        k = f"{ak}_vs_{rk}"
        vals = [r["deltas"][k] for r in paired_rows if k in r["deltas"]]
        z_vals = [r["z_deltas"][k] for r in paired_rows if k in (r.get("z_deltas") or {})]
        if not vals:
            continue
        mean_raw = sum(vals) / len(vals)
        mean_z = (sum(z_vals) / len(z_vals)) if z_vals else None
        anime_wins = sum(1 for v in vals if v > 0.05)
        source_wins = sum(1 for v in vals if v < -0.05)
        z_anime_wins = sum(1 for v in z_vals if v > 0.1)
        z_source_wins = sum(1 for v in z_vals if v < -0.1)
        axis_stats.append({
            "pair": k,
            "source_axis": rk,
            "anime_axis": ak,
            "n_pairs": len(vals),
            "mean_anime_minus_source": round(mean_raw, 3),
            "relative_vs_corpus_shift": round(mean_raw - global_shift, 3),
            "mean_z_anime_minus_source": round(mean_z, 3) if mean_z is not None else None,
            "z_anime_wins": z_anime_wins,
            "z_source_wins": z_source_wins,
            "anime_wins": anime_wins,
            "source_wins": source_wins,
        })

    # Rank overall mean axis delta
    scored_rows = [
        {**r, "mean_delta": round(sum(r["deltas"].values()) / len(r["deltas"]), 3), "mean_z_delta": round(sum(r["z_deltas"].values()) / len(r["z_deltas"]), 3) if r.get("z_deltas") else None}
        for r in paired_rows
    ]
    worst_losses = sorted(scored_rows, key=lambda x: x["mean_delta"])[:6]
    biggest_upgrades = sorted(scored_rows, key=lambda x: -x["mean_delta"])[:6]

    report = {
        "reading_titles_with_absa": attached,
        "paired_source_vs_anime_absa": len(paired_rows),
        "global_cross_corpus_shift": round(global_shift, 3),
        "scale_note": "AniList manga/LN reviews and the Reading ABSA prompt carry a positive offset vs anime reviews (raw mean anime−source vs CQI Δ = −0.301). Use relative_vs_corpus_shift or mean_z_anime_minus_source (within-corpus z-scored) to isolate true axis-level adaptation differences.",
        "axis_comparison": axis_stats,
        "biggest_source_wins": worst_losses,
        "biggest_anime_upgrades": biggest_upgrades,
    }
    with open(OUT_REPORT + ".tmp", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(OUT_REPORT + ".tmp", OUT_REPORT)
    print(f"[OK] Attached Reading ABSA to {attached} titles; paired={len(paired_rows)} -> {OUT_REPORT}", flush=True)
    for st in axis_stats:
        print(f"  {st['pair']:20s}: n={st['n_pairs']:3d} mean(anime-src)={st['mean_anime_minus_source']:+.3f} (src wins={st['source_wins']}, anime wins={st['anime_wins']})", flush=True)


if __name__ == "__main__":
    main()
