"""Global catalog index, lite index, compact search index, and archived poster restoration."""

from __future__ import annotations

import math
import os
import shutil
from typing import Any, Dict, List

from .io_utils import dump_json_fast, load_json_fast


def build_catalog_indices(
    base_dir: str,
    worker_specs: List[tuple[Any, ...]],
    public_coll_dir: str,
) -> List[Dict[str, Any]]:
    catalog_by_id: Dict[str, Dict[str, Any]] = {}
    for ws in worker_specs:
        cid = ws[0]["id"]
        cpath = os.path.join(public_coll_dir, ws[0]["file_name"])
        if not os.path.exists(cpath):
            continue
        for it in load_json_fast(cpath):
            key = str(it.get("mal_id") or it.get("id") or "")
            if not key:
                continue
            existing = catalog_by_id.get(key)
            if existing is None or cid == "all-time":
                catalog_by_id[key] = {
                    "id": it.get("id"),
                    "mal_id": it.get("mal_id") or it.get("id"),
                    "en": it.get("en") or it.get("title"),
                    "ru": it.get("ru") or "",
                    "jp": it.get("jp") or "",
                    "poster": it.get("poster") or "",
                    "studio": it.get("studio") or "Unknown",
                    "genres": it.get("genres") or [],
                    "primary_genre": it.get("primary_genre") or "",
                    "year": it.get("year") or it.get("release_year"),
                    "country": it.get("country") or "JP",
                    "is_donghua": bool(it.get("is_donghua")),
                    "format_type": it.get("format_type") or it.get("category") or "TV",
                    "episodes": it.get("episodes_total") or it.get("episodes") or None,
                    "tropes": it.get("tropes") or [],
                    "tags_top": it.get("tags_top") or [],
                    "rating_timeline": it.get("rating_timeline") or [],
                    "timeline_trend": it.get("timeline_trend"),
                    "members": it.get("members"),
                    "mal_score": it.get("mal_score"),
                    "cqi": it.get("cqi"),
                    "cqi_rank": it.get("cqi_rank"),
                    "delta": it.get("delta"),
                    "ci_95": it.get("ci_95"),
                    "kemeny_rank": it.get("kemeny_rank"),
                    "aspects": it.get("aspects"),
                    "aspect_mentions": it.get("aspect_mentions"),
                    "aspect_confidence": it.get("aspect_confidence"),
                    "aspect_score": it.get("aspect_score"),
                    "absa_source": it.get("absa_source"),
                    "absa_is_llm": bool(it.get("absa_is_llm")),
                    "absa_models": it.get("absa_models") or [],
                    "absa_disagreement": it.get("absa_disagreement"),
                    "cultural": it.get("cultural"),
                    "retention": {"retention_rate": (it.get("retention") or {}).get("retention_rate")},
                    "sequel_info": {
                        "is_sequel": bool((it.get("sequel_info") or {}).get("is_sequel")),
                        "franchise_id": (it.get("sequel_info") or {}).get("franchise_id"),
                        "root_title": (it.get("sequel_info") or {}).get("root_title"),
                        "members_root": (it.get("sequel_info") or {}).get("members_root"),
                        "depth": (it.get("sequel_info") or {}).get("depth", 0),
                        "discount": (it.get("sequel_info") or {}).get("discount", 0.0),
                    },
                    "why_loved": it.get("why_loved") or "",
                    "main_complaint": it.get("main_complaint") or "",
                    "similar_to": it.get("similar_to") or [],
                    "rev_adj": it.get("rev_adj"),
                    "passion_adj": it.get("passion_adj"),
                    "peak_adj": it.get("peak_adj"),
                    "niche_adj": it.get("niche_adj"),
                    "is_hidden_gem": bool(it.get("is_hidden_gem")),
                    "is_mv_or_short": bool(it.get("is_mv_or_short")),
                    "confidence_score": it.get("confidence_score"),
                    "confidence_tier": it.get("confidence_tier") or "medium",
                    "preset_scores": {
                        pk: {"cqi": pv.get("cqi"), "cqi_rank": pv.get("cqi_rank"), "delta": pv.get("delta")}
                        for pk, pv in (it.get("preset_scores") or {}).items()
                        if isinstance(pv, dict)
                    },
                    "collection_id": cid,
                }
            if existing is not None and cid not in existing.get("collections", []):
                existing.setdefault("collections", [existing.get("collection_id")]).append(cid)
            elif key in catalog_by_id:
                catalog_by_id[key].setdefault("collections", [cid])

    en_absa_path = os.path.join(base_dir, "data", "absa_en_cache.json")
    en_absa_map: Dict[str, Dict[str, str]] = load_json_fast(en_absa_path) if os.path.exists(en_absa_path) else {}

    pub_posters_dir = os.path.join(base_dir, "public", "posters")
    arc_posters_dir = os.path.join(base_dir, "data", "posters_archive")
    restored_posters = 0

    catalog_index = sorted(
        catalog_by_id.values(),
        key=lambda x: (x.get("cqi_rank") or x.get("cqi") or 0.0, x.get("mal_score") or 0.0),
        reverse=True,
    )

    by_genre: Dict[str, List[float]] = {}
    for row in catalog_index:
        g = str(row.get("primary_genre") or (row.get("genres") or ["Other"])[0])
        val = float(row["cqi_rank"]) if row.get("cqi_rank") is not None else float(row.get("cqi") or 0.0)
        by_genre.setdefault(g, []).append(val)
    genre_stats: Dict[str, tuple[float, float, int]] = {}
    for g, vals in by_genre.items():
        n_g = len(vals)
        mu_g = sum(vals) / n_g
        sd_g = math.sqrt(sum((v - mu_g) ** 2 for v in vals) / max(1, n_g - 1)) if n_g >= 5 else 0.35
        genre_stats[g] = (mu_g, max(0.15, sd_g), n_g)

    for r_idx, row in enumerate(catalog_index, 1):
        row["global_rank"] = r_idx
        mid_k = str(row.get("mal_id") or row.get("id") or "")
        en_ent = en_absa_map.get(mid_k) or {}
        if en_ent.get("why_loved_en"):
            row["why_loved_en"] = en_ent["why_loved_en"]
        if en_ent.get("main_complaint_en"):
            row["main_complaint_en"] = en_ent["main_complaint_en"]
        g = str(row.get("primary_genre") or (row.get("genres") or ["Other"])[0])
        mu_g, sd_g, n_g = genre_stats[g]
        val = float(row["cqi_rank"]) if row.get("cqi_rank") is not None else float(row.get("cqi") or 0.0)
        row["genre_z"] = round(max(-4.0, min(4.0, (val - mu_g) / sd_g)), 3)
        row["genre_total"] = n_g
        poster_ref = str(row.get("poster") or "")
        if poster_ref.startswith("/posters/"):
            p_name = os.path.basename(poster_ref)
            dst_p = os.path.join(pub_posters_dir, p_name)
            src_p = os.path.join(arc_posters_dir, p_name)
            if not os.path.exists(dst_p) and os.path.exists(src_p):
                shutil.copy2(src_p, dst_p)
                restored_posters += 1
    if restored_posters:
        print(f"Restored {restored_posters} posters from data/posters_archive/ -> public/posters/")

    cat_pub_path = os.path.join(base_dir, "public", "data", "catalog_index.json")
    dump_json_fast(cat_pub_path, catalog_index, pretty=False)
    print(f"Global catalog index written: {len(catalog_index)} unique titles -> {cat_pub_path}")

    catalog_lite = []
    for x in catalog_index:
        row_lite: Dict[str, Any] = {
            "id": x.get("id"),
            "mal_id": x.get("mal_id"),
            "global_rank": x.get("global_rank"),
            "en": x.get("en"),
            "ru": x.get("ru") or "",
            "year": x.get("year"),
            "studio": x.get("studio") or "",
            "format_type": x.get("format_type") or "TV",
            "episodes": x.get("episodes") or None,
            "genres": x.get("genres") or [],
            "primary_genre": x.get("primary_genre") or "",
            "country": x.get("country") or "JP",
            "confidence_score": x.get("confidence_score"),
            "confidence_tier": x.get("confidence_tier") or "medium",
            "cqi": x.get("cqi"),
            "cqi_rank": x.get("cqi_rank"),
            "mal_score": x.get("mal_score"),
            "delta": x.get("delta"),
            "rev_adj": x.get("rev_adj"),
            "poster": x.get("poster") or "",
            "genre_z": x.get("genre_z"),
            "aspects": x.get("aspects"),
            "collections": x.get("collections") or [x.get("collection_id")],
            "preset_scores": x.get("preset_scores") or {},
            "east_z": (x.get("cultural") or {}).get("z_east"),
            "west_z": (x.get("cultural") or {}).get("z_west"),
            "cultural_lite": {
                "b": (x.get("cultural") or {}).get("bangumi"),
                "a": (x.get("cultural") or {}).get("anidb"),
                "f": (x.get("cultural") or {}).get("filmarks"),
                "zs": (x.get("cultural") or {}).get("z_scores") or {},
            },
        }
        # Omit falsy/empty optional keys cleanly (frontend reads `|| ''`, `|| []`, `Boolean(...)`)
        for bk in ("is_donghua", "is_hidden_gem", "is_mv_or_short"):
            if x.get(bk):
                row_lite[bk] = True
        if (x.get("sequel_info") or {}).get("is_sequel"):
            row_lite["is_sequel"] = True
        if x.get("jp") and x.get("jp") != x.get("en"):
            row_lite["jp"] = x["jp"]
        if x.get("tropes"):
            row_lite["tropes"] = x["tropes"]
        if x.get("tags_top"):
            row_lite["tags_top"] = x["tags_top"][:6]
        if x.get("why_loved"):
            row_lite["why_loved"] = x["why_loved"]
        if x.get("why_loved_en"):
            row_lite["why_loved_en"] = x["why_loved_en"]
        if x.get("similar_to"):
            row_lite["similar_to"] = x["similar_to"][:4]
        pv_map = (x.get("cultural") or {}).get("platform_votes")
        if pv_map:
            row_lite["platform_votes"] = pv_map
        if x.get("timeline_trend") is not None:
            row_lite["timeline_trend"] = x["timeline_trend"]
        rt = x.get("rating_timeline") or []
        if len(rt) >= 2:
            pts = [(int(pt["year"]), round(float(pt["mean"]), 2), int(pt.get("count") or 0)) for pt in rt if isinstance(pt, dict) and pt.get("year") and pt.get("mean") is not None]
            if len(pts) >= 2:
                row_lite["tl"] = [[a, b] for a, b, _ in pts]
                row_lite["tl_c"] = [c for _, _, c in pts]
        catalog_lite.append(row_lite)
    cat_lite_path = os.path.join(base_dir, "public", "data", "catalog_lite.json")
    dump_json_fast(cat_lite_path, catalog_lite, pretty=False)
    print(f"Lite catalog index written -> {cat_lite_path} ({os.path.getsize(cat_lite_path) / 1024:.1f} KB)")

    search_index = []
    for x in catalog_index:
        sr: Dict[str, Any] = {
            "id": x.get("id"),
            "mal_id": x.get("mal_id"),
            "en": x.get("en"),
            "ru": x.get("ru") or "",
            "year": x.get("year"),
            "cqi_rank": x.get("cqi_rank"),
        }
        if x.get("studio") and x.get("studio") != "Unknown":
            sr["studio"] = x["studio"]
        if x.get("genres"):
            sr["genres"] = x["genres"][:4]
        if x.get("tropes"):
            sr["tropes"] = x["tropes"][:4]
        if x.get("tags_top"):
            sr["tags_top"] = x["tags_top"][:4]
        if x.get("similar_to"):
            sr["similar_to"] = x["similar_to"][:2]
        search_index.append(sr)
    search_idx_path = os.path.join(base_dir, "public", "data", "search_index.json")
    dump_json_fast(search_idx_path, search_index, pretty=False)
    print(f"Compact search index written -> {search_idx_path} ({os.path.getsize(search_idx_path) / 1024:.1f} KB)")
    return catalog_index
