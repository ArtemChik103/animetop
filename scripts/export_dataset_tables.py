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
        "confidence_score": int(it["confidence_score"]) if it.get("confidence_score") is not None else None,
        "confidence_tier": str(it.get("confidence_tier") or ""),
        "is_mv_or_short": bool(it.get("is_mv_or_short")),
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

    # Emit compact franchises_index.json for slim /franchises/ & /en/franchises/ SSR pages
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for it in catalog:
        seq = it.get("sequel_info") or {}
        key = str(seq.get("franchise_id") or seq.get("root_title") or "").strip()
        if not key:
            continue
        groups.setdefault(key, []).append(it)
    franchises_out = []
    for key, arr in groups.items():
        if len(arr) < 2:
            continue
        srt = sorted(
            arr,
            key=lambda x: (int(x.get("year") or 9999), int((x.get("sequel_info") or {}).get("depth") or 0)),
        )
        root_it = next((x for x in srt if not (x.get("sequel_info") or {}).get("is_sequel")), srt[0])
        vals = [float(x["cqi_rank"]) if x.get("cqi_rank") is not None else float(x.get("cqi") or 0.0) for x in srt]
        franchises_out.append({
            "key": key,
            "title": str((root_it.get("sequel_info") or {}).get("root_title") or root_it.get("en") or key),
            "poster": str(root_it.get("poster") or ""),
            "avgCqi": round(sum(vals) / max(1, len(vals)), 3),
            "maxCqi": round(max(vals), 3),
            "minCqi": round(min(vals), 3),
            "entries": [
                {
                    "id": str(e.get("mal_id") or e.get("id")),
                    "en": str(e.get("en") or ""),
                    "year": e.get("year") or None,
                    "mal": round(float(e.get("mal_score") or 0.0), 2),
                    "cqi_rank": round(float(e["cqi_rank"]) if e.get("cqi_rank") is not None else float(e.get("cqi") or 0.0), 2),
                    "is_sequel": bool((e.get("sequel_info") or {}).get("is_sequel")),
                    "discount": round(float((e.get("sequel_info") or {}).get("discount") or 0.0), 2),
                }
                for e in srt
            ],
        })
    franchises_out.sort(key=lambda f: (-len(f["entries"]) if isinstance(f["entries"], list) else 0, -float(str(f["avgCqi"]))))
    fr_path = os.path.join(BASE_DIR, "public", "data", "franchises_index.json")
    with open(fr_path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(franchises_out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(fr_path + ".tmp", fr_path)

    # Emit liveFormulaStats.js so FormulaModal never carries stale hardcoded numbers
    def _rj(rel: str) -> Dict[str, Any]:
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            return json.load(open(fp, encoding="utf-8"))
        gz = fp + ".gz"
        if os.path.exists(gz):
            import gzip

            with gzip.open(gz, "rt", encoding="utf-8") as gf:
                return json.load(gf)
        return {}

    oot = _rj("data/oot_ablation_report.json")
    absa_r = _rj("data/absa_calibration_report.json")
    im_r = _rj("data/absa_inter_model_report.json")
    al_sup = _rj("data/anilist_reviews_supplement.json")
    full_all = (oot.get("full_catalog_holdout_benchmark") or {}).get("all_titles") or {}
    full_niche = (oot.get("full_catalog_holdout_benchmark") or {}).get("niche_under_400k") or {}
    surv = oot.get("five_year_survival_validation") or {}
    oot_prior = oot.get("production_prior_oot") or {}
    sweep = (oot.get("pareto_sensitivity") or {}).get("review_weight_sweep") or []
    peak_pt: Dict[str, Any] = next((r for r in sweep if r.get("rev_multiplier") == 1.0), {})
    wb = (full_niche.get("bootstrap_2000") or {}).get("west_plus_rev_vs_west_avg") or {}
    mb = (full_niche.get("bootstrap_2000") or {}).get("mal_plus_rev_vs_mal") or {}
    ed = (full_all.get("bootstrap_2000") or {}).get("west_plus_editorial_vs_mal") or {}
    pkg_ver = "1.16"
    pkg_path = os.path.join(BASE_DIR, "package.json")
    if os.path.exists(pkg_path):
        try:
            raw_v = str(json.load(open(pkg_path, encoding="utf-8")).get("version") or "1.16.0")
            parts = raw_v.split(".")
            pkg_ver = ".".join(parts[:2]) if len(parts) >= 2 else raw_v
        except Exception:
            pass
    live_stats = {
        "version": pkg_ver,
        "catalogCount": len(catalog),
        "collectionsCount": len(json.load(open(os.path.join(BASE_DIR, "public", "data", "collections_manifest.json"), encoding="utf-8"))),
        "allFivePlatforms": sum(1 for x in catalog if len((x.get("cultural") or {}).get("observed_platforms") or []) >= 5),
        "whyLovedCount": sum(1 for x in catalog if x.get("why_loved")),
        "whyLovedEnCount": sum(1 for x in catalog if x.get("why_loved_en")),
        "dualModelCount": sum(1 for x in catalog if len(x.get("absa_models") or []) >= 2),
        "anilistAuthorsCount": len(al_sup.get("user_means") or {}),
        "absaAuditN": absa_r.get("v2_matched_in_catalog") or 0,
        "absaRhoRev": (absa_r.get("correlations") or {}).get("spearman_absa_vs_rev_adj"),
        "absaRhoMal": (absa_r.get("correlations") or {}).get("spearman_absa_vs_mal"),
        "interModelN": im_r.get("sample_matched") or 0,
        "interModelRho": (im_r.get("composite") or {}).get("spearman_rho"),
        "interModelIcc": (im_r.get("composite") or {}).get("icc_2_1"),
        "holdoutAllN": full_all.get("sample_size") or 0,
        "holdoutNicheN": full_niche.get("sample_size") or 0,
        "nicheWestRevDelta": wb.get("delta_rho"),
        "nicheWestRevCiLow": wb.get("ci95_low"),
        "nicheWestRevCiHigh": wb.get("ci95_high"),
        "nicheWestRevP": wb.get("p_greater_than_zero"),
        "nicheMalRevDelta": mb.get("delta_rho"),
        "nicheMalRevCiLow": mb.get("ci95_low"),
        "nicheMalRevCiHigh": mb.get("ci95_high"),
        "nicheMalRevP": mb.get("p_greater_than_zero"),
        "editorialDelta": ed.get("delta_rho"),
        "editorialCiLow": ed.get("ci95_low"),
        "editorialCiHigh": ed.get("ci95_high"),
        "editorialP": ed.get("p_greater_than_zero"),
        "ootPriorN": oot_prior.get("sample_size") or 0,
        "ootConstRmse": oot_prior.get("constant_mean_rmse"),
        "ootLooRmse": oot_prior.get("loo_prior_only_rmse"),
        "ootBlendRmse": oot_prior.get("curator_rev_blend_rmse"),
        "ootBlendRho": oot_prior.get("curator_rev_blend_spearman"),
        "ootRawRmse": oot_prior.get("raw_early_reviews_rmse"),
        "ootRawRho": oot_prior.get("raw_early_reviews_spearman"),
        "fiveYearN": surv.get("sample_size") or 0,
        "fiveYearRevRho": (surv.get("spearman_vs_late_mean") or {}).get("rev_adj"),
        "fiveYearPassionRho": (surv.get("spearman_vs_late_mean") or {}).get("passion_adj"),
        "fiveYearMalRho": (surv.get("spearman_vs_late_mean") or {}).get("mal_score"),
        "paretoPeakRho": peak_pt.get("holdout_spearman_west_plus_rev"),
    }
    ls_path = os.path.join(BASE_DIR, "src", "data", "liveFormulaStats.js")
    with open(ls_path + ".tmp", "w", encoding="utf-8") as f:
        f.write("// Auto-generated by scripts/export_dataset_tables.py — do not edit manually.\n")
        f.write(f"export const LIVE_STATS = {json.dumps(live_stats, ensure_ascii=False, indent=2)};\n")
    os.replace(ls_path + ".tmp", ls_path)

    print(
        f"[OK] Exported {len(df)} rows x {len(df.columns)} cols -> "
        f"catalog.csv ({os.path.getsize(OUT_CSV) / 1024:.1f} KB), "
        f"catalog.parquet ({os.path.getsize(OUT_PARQUET) / 1024:.1f} KB), "
        f"franchises_index.json ({len(franchises_out)} series, {os.path.getsize(fr_path) / 1024:.1f} KB), "
        f"liveFormulaStats.js"
    )


if __name__ == "__main__":
    main()
