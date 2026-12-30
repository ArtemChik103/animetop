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
                    "rev_adj_raw": it.get("rev_adj_raw"),
                    "rev_shrink_w": it.get("rev_shrink_w"),
                    "mal_reactions": it.get("mal_reactions"),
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
    pc_en_path = os.path.join(base_dir, "data", "pros_cons_en_cache.json")
    pc_en_map: Dict[str, Dict[str, List[str]]] = load_json_fast(pc_en_path) if os.path.exists(pc_en_path) else {}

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
        pc_ent = pc_en_map.get(mid_k) or {}
        if pc_ent.get("pros_en"):
            row["pros_en"] = pc_ent["pros_en"]
        if pc_ent.get("cons_en"):
            row["cons_en"] = pc_ent["cons_en"]
        g = str(row.get("primary_genre") or (row.get("genres") or ["Other"])[0])
        mu_g, sd_g, n_g = genre_stats[g]
        val = float(row["cqi_rank"]) if row.get("cqi_rank") is not None else float(row.get("cqi") or 0.0)
        row["genre_z"] = round(max(-4.0, min(4.0, (val - mu_g) / sd_g)), 3)
        row["genre_total"] = n_g
        poster_ref = str(row.get("poster") or "")
        if poster_ref.startswith("/posters/"):
            p_name = os.path.basename(poster_ref)
            stem_p = os.path.splitext(p_name)[0]
            dst_p = os.path.join(pub_posters_dir, p_name)
            dst_webp = os.path.join(pub_posters_dir, f"{stem_p}.webp")
            src_p = os.path.join(arc_posters_dir, p_name)
            src_jpg = os.path.join(arc_posters_dir, f"{stem_p}.jpg")
            if not os.path.exists(dst_p) and not os.path.exists(dst_webp):
                arc_pick = src_p if os.path.exists(src_p) else (src_jpg if os.path.exists(src_jpg) else "")
                if arc_pick:
                    shutil.copy2(arc_pick, os.path.join(pub_posters_dir, os.path.basename(arc_pick)))
                    restored_posters += 1
    if restored_posters:
        print(f"Restored {restored_posters} posters from data/posters_archive/ -> public/posters/")

    cat_pub_path = os.path.join(base_dir, "public", "data", "catalog_index.json")
    dump_json_fast(cat_pub_path, catalog_index, pretty=False)
    print(f"Global catalog index written: {len(catalog_index)} unique titles -> {cat_pub_path}")

    _tier_short = {"high": "h", "medium": "m", "low": "l"}
    _fmt_short = {"tv_series": "tv", "movie_special": "mv", "ova": "ov", "ona": "on", "special": "sp"}
    _z_short = {"mal": "m", "anilist": "al", "bangumi": "b", "anidb": "a", "filmarks": "f"}
    _pv_short = {"bangumi": "b", "anidb": "a", "filmarks": "f"}

    catalog_lite = []
    catalog_text: Dict[str, Dict[str, Any]] = {}
    for x in catalog_index:
        raw_ps = x.get("preset_scores") or {}
        lite_ps: Dict[str, List[Any]] = {}
        for pk, pv in raw_ps.items():
            if pk == "curator" or not isinstance(pv, dict):
                continue
            cr = pv.get("cqi_rank")
            cqi_v = pv.get("cqi")
            dl = pv.get("delta")
            if cr is None and dl is None:
                continue
            arr: List[Any] = [
                round(float(cr), 3) if cr is not None else None,
                round(float(dl), 3) if dl is not None else None,
            ]
            if cqi_v is not None and (cr is None or abs(float(cqi_v) - float(cr)) > 1e-4):
                arr.append(round(float(cqi_v), 3))
            lite_ps[pk] = arr
        raw_asp = x.get("aspects")
        lite_asp = (
            {k: round(float(v), 1) for k, v in raw_asp.items() if isinstance(v, (int, float))}
            if isinstance(raw_asp, dict)
            else raw_asp
        )
        cult = x.get("cultural") or {}
        clite: Dict[str, Any] = {}
        for ck, sk in (("bangumi", "b"), ("anidb", "a"), ("filmarks", "f")):
            cv = cult.get(ck)
            if cv is not None:
                clite[sk] = cv
        zs_raw = cult.get("z_scores") or {}
        if zs_raw:
            clite["zs"] = {_z_short.get(k, k): round(float(v), 3) for k, v in zs_raw.items() if v is not None}
        tier_v = str(x.get("confidence_tier") or "medium")
        fmt_v = str(x.get("format_type") or "TV")
        genres_list = x.get("genres") or []
        pg_val = x.get("primary_genre") or ""
        ru_val = x.get("ru") or ""
        poster_val = str(x.get("poster") or "")
        default_poster = f"/posters/{x.get('mal_id') or x.get('id')}.webp"
        row_lite: Dict[str, Any] = {
            "id": x.get("id"),
            "mal_id": x.get("mal_id"),
            "global_rank": x.get("global_rank"),
            "en": x.get("en"),
            "year": x.get("year"),
            "studio": x.get("studio") or "",
            "ft": _fmt_short.get(fmt_v, fmt_v),
            "genres": genres_list,
            "country": x.get("country") or "JP",
            "confidence_score": x.get("confidence_score"),
            "ct": _tier_short.get(tier_v, tier_v),
            "cqi": x.get("cqi"),
            "cqi_rank": x.get("cqi_rank"),
            "mal_score": x.get("mal_score"),
            "delta": x.get("delta"),
            "rev_adj": x.get("rev_adj"),
            "genre_z": x.get("genre_z"),
            "aspects": lite_asp,
            "collections": x.get("collections") or [x.get("collection_id")],
            "east_z": cult.get("z_east"),
            "west_z": cult.get("z_west"),
            "cultural_lite": clite,
        }
        if poster_val and poster_val != default_poster:
            row_lite["poster"] = poster_val
        if ru_val and ru_val != x.get("en"):
            row_lite["ru"] = ru_val
        if pg_val and (not genres_list or pg_val != genres_list[0]):
            row_lite["primary_genre"] = pg_val
        if x.get("episodes"):
            row_lite["episodes"] = x.get("episodes")
        if lite_ps:
            row_lite["ps"] = lite_ps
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
            row_lite["tags_top"] = x["tags_top"][:4]
        pv_map = cult.get("platform_votes")
        if pv_map:
            row_lite["pv"] = {_pv_short.get(k, k): int(v) for k, v in pv_map.items() if v}
        if x.get("timeline_trend") is not None:
            row_lite["timeline_trend"] = x["timeline_trend"]
        # Split heavy prose, similar_to hints & multi-year timelines into lazy public/data/catalog_text.json
        text_ent: Dict[str, Any] = {}
        if x.get("why_loved"):
            text_ent["w"] = x["why_loved"]
        if x.get("why_loved_en") and x.get("why_loved_en") != x.get("why_loved"):
            text_ent["we"] = x["why_loved_en"]
        if x.get("similar_to"):
            text_ent["m"] = x["similar_to"][:3]
        rt = x.get("rating_timeline") or []
        if len(rt) >= 2:
            pts = [(int(pt["year"]), round(float(pt["mean"]), 2), int(pt.get("count") or 0)) for pt in rt if isinstance(pt, dict) and pt.get("year") and pt.get("mean") is not None]
            if len(pts) >= 2:
                yrs = [a for a, _, _ in pts]
                if yrs == list(range(yrs[0], yrs[0] + len(yrs))):
                    text_ent["tl"] = [yrs[0], [b for _, b, _ in pts]]
                else:
                    text_ent["tl"] = [[a, b] for a, b, _ in pts]
                text_ent["tl_c"] = [c for _, _, c in pts]
        if text_ent:
            catalog_text[str(x.get("mal_id") or x.get("id"))] = text_ent
        catalog_lite.append(row_lite)
    cat_lite_path = os.path.join(base_dir, "public", "data", "catalog_lite.json")
    dump_json_fast(cat_lite_path, catalog_lite, pretty=False)
    print(f"Lite catalog index written -> {cat_lite_path} ({os.path.getsize(cat_lite_path) / 1024:.1f} KB)")
    cat_text_path = os.path.join(base_dir, "public", "data", "catalog_text.json")
    dump_json_fast(cat_text_path, catalog_text, pretty=False)
    print(f"Lazy catalog text sidecar written -> {cat_text_path} ({os.path.getsize(cat_text_path) / 1024:.1f} KB)")

    search_index = []
    for x in catalog_index:
        sr: Dict[str, Any] = {
            "id": x.get("mal_id") or x.get("id"),
            "en": x.get("en"),
        }
        if x.get("ru") and x.get("ru") != x.get("en"):
            sr["ru"] = x["ru"]
        if x.get("year"):
            sr["y"] = x["year"]
        if x.get("cqi_rank") is not None:
            sr["c"] = round(float(x["cqi_rank"]), 2)
        if x.get("studio") and x.get("studio") != "Unknown":
            sr["s"] = x["studio"]
        if x.get("genres"):
            sr["g"] = x["genres"][:4]
        if x.get("tropes"):
            sr["t"] = x["tropes"][:4]
        if x.get("tags_top"):
            sr["k"] = x["tags_top"][:4]
        if x.get("similar_to"):
            sr["m"] = x["similar_to"][:2]
        search_index.append(sr)
    search_idx_path = os.path.join(base_dir, "public", "data", "search_index.json")
    dump_json_fast(search_idx_path, search_index, pretty=False)
    print(f"Compact search index written -> {search_idx_path} ({os.path.getsize(search_idx_path) / 1024:.1f} KB)")
    return catalog_index
