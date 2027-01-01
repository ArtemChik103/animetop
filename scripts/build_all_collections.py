"""
Master Build Script for AnimeTop All-Time Top-500, Multi-Season, Annual (2010-2026),
Classic Era, and Themed Collections through the Honest CQI statistical pipeline.
Modularized under scripts/collections_builder/.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import os
import sys
import time
from typing import Any, Dict, List, Optional

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir = os.path.join(base_dir, "src")
scripts_dir = os.path.dirname(os.path.abspath(__file__))
for p in (src_dir, base_dir, scripts_dir):
    if p not in sys.path:
        sys.path.insert(0, p)

from animetop.core.classification import is_mv_or_promo_short
from animetop.core.edt import apply_cohort_edt_quantiles
from animetop.core.enricher import enrich_dataset, strip_heavy_frontend_fields
from animetop.data_catalog.raw_historical_catalog import (
    get_fall_2026_ongoing_raw,
    get_spring_2026_raw,
    get_summer_2026_candidates,
    get_winter_2026_raw,
    get_year_top_raw,
)
from animetop.generator.xml_exporter import generate_mal_xml
from collections_builder.index_builder import build_catalog_indices
from collections_builder.io_utils import (
    dump_json_fast,
    ensure_dirs,
    load_eastern_votes,
    load_json_fast,
    norm_title_key,
)
from collections_builder.specs import (
    CANDIDATE_FILE_MAP,
    EN_MANIFEST_MAP,
    build_main_collection_specs,
    build_themed_specs,
)

# Back-compat aliases for scripts/tests importing private helpers
_dump_json_fast = dump_json_fast
_load_json_fast = load_json_fast
_norm_title_key = norm_title_key


def deduplicate_and_validate_candidates(
    raw_items: List[Dict[str, Any]],
    season: Optional[str],
    target_year: Optional[int],
    collection_id: str,
) -> List[Dict[str, Any]]:
    """Enforce zero duplicates and accurate season/year membership without dropping 2-cour carryovers."""
    seen_ids: set[Any] = set()
    seen_mal: set[Any] = set()
    seen_al: set[Any] = set()
    seen_titles: set[str] = set()
    seen_dd_poster_md5: set[str] = set()
    cleaned: List[Dict[str, Any]] = []

    for it in raw_items:
        eid = it.get("id")
        if not eid:
            continue
        mal_id = it.get("mal_id")
        al_id = it.get("anilist_id")
        title = str(it.get("en") or it.get("title") or "").strip()
        tkey = norm_title_key(title)

        if eid in seen_ids or (mal_id and mal_id in seen_mal) or (al_id and al_id in seen_al) or (tkey and tkey in seen_titles):
            continue
        if is_mv_or_promo_short(it):
            continue

        if title.lower().startswith("douluo dalu:"):
            p_file = ""
            for cand_p in (
                os.path.join(base_dir, "public", "posters", f"{eid}.webp"),
                os.path.join(base_dir, "public", "posters", f"{eid}.jpg"),
                os.path.join(base_dir, "data", "posters_archive", f"{eid}.jpg"),
            ):
                if os.path.exists(cand_p):
                    p_file = cand_p
                    break
            if p_file:
                with open(p_file, "rb") as pf:
                    p_md5 = hashlib.md5(pf.read()).hexdigest()
                if p_md5 in seen_dd_poster_md5:
                    continue
                seen_dd_poster_md5.add(p_md5)

        rel_year = it.get("release_year") or it.get("year")
        if collection_id.endswith("-year") and target_year and rel_year and int(rel_year) != int(target_year):
            continue

        airing_2026 = it.get("airing_seasons_2026")
        if season and isinstance(airing_2026, list) and airing_2026 and season not in airing_2026:
            continue

        seen_ids.add(eid)
        if mal_id:
            seen_mal.add(mal_id)
        if al_id:
            seen_al.add(al_id)
        if tkey:
            seen_titles.add(tkey)
        cleaned.append(it)

    return cleaned


def build_collection(
    collection_id: str,
    raw_items: List[Dict[str, Any]],
    max_items: int = 50,
    posters_cache: Optional[Dict[str, str]] = None,
    season: Optional[str] = None,
    year: Any = None,
    max_workers: int = 1,
    executor: Optional[concurrent.futures.ProcessPoolExecutor] = None,
) -> List[Dict[str, Any]]:
    print(f"Building collection '{collection_id}' ({len(raw_items)} candidates, target {max_items})...")
    target_year = year if isinstance(year, int) else None
    sanitized = deduplicate_and_validate_candidates(raw_items, season, target_year, collection_id)
    enriched = enrich_dataset(sanitized, max_workers=max_workers, executor=executor)
    enriched.sort(key=lambda x: (x.get("cqi_rank", x.get("cqi", 0)), x.get("cqi", 0), x.get("mal_score", 0)), reverse=True)
    selected = enriched[:max_items]
    apply_cohort_edt_quantiles(selected, top_fraction=0.12)

    for idx, it in enumerate(selected, 1):
        it["rank"] = idx
        it["quality_rank"] = idx
        it["is_curated_top20"] = bool(idx <= 20)
        it["collection_id"] = collection_id
        if not it.get("ru"):
            it["ru"] = it.get("en") or it.get("title") or ""

        if season:
            if not it.get("release_season"):
                it["release_season"] = season
            if not it.get("release_year"):
                it["release_year"] = target_year or 2026
            it["season"] = season
            it["year"] = target_year or 2026
        elif target_year:
            it["year"] = target_year
            if not it.get("release_year"):
                it["release_year"] = target_year
            if not it.get("season"):
                it["season"] = it.get("release_season") or "annual"
            if not it.get("release_season"):
                it["release_season"] = "annual"
        else:
            ry = it.get("release_year") or it.get("year")
            if ry and ry != "All-Time":
                it["year"] = ry
                it["release_year"] = ry

        title = it.get("en", "")
        eid = it.get("id")
        resolved_local_rel = ""
        for ext in ("webp", "jpg"):
            local_abs = os.path.join(base_dir, "public", "posters", f"{eid}.{ext}")
            if os.path.exists(local_abs) and os.path.getsize(local_abs) > 500:
                resolved_local_rel = f"/posters/{eid}.{ext}"
                break
        if resolved_local_rel:
            it["poster"] = resolved_local_rel
            it["image"] = resolved_local_rel
        elif it.get("poster") and str(it.get("poster")).startswith("/posters/"):
            existing_local = os.path.join(base_dir, "public", str(it.get("poster")).lstrip("/"))
            if os.path.exists(existing_local) and os.path.getsize(existing_local) > 500:
                it["image"] = it["poster"]
        elif posters_cache and title in posters_cache and posters_cache[title]:
            it["poster"] = posters_cache[title]
            it["image"] = posters_cache[title]
        elif it.get("poster") and ("anilistcdn" in str(it.get("poster")) or "cdn.myanimelist.net" in str(it.get("poster"))):
            it["image"] = it["poster"]

    return selected


def _load_unified_candidate_pool(cand_dir: str) -> List[Dict[str, Any]]:
    """
    Merge all canonical candidate JSON files listed in CANDIDATE_FILE_MAP (prioritizing
    candidates_all_time.json so canonical scores/IDs win) while skipping legacy stub files
    (candidates_year_*.json) and synthetic 20200000..20299999 pseudo-IDs.
    """
    pool: List[Dict[str, Any]] = []
    seen_mal: set[str] = set()
    seen_al: set[str] = set()
    seen_t: set[str] = set()
    canonical_set = set(CANDIDATE_FILE_MAP.values())
    all_files = sorted(
        f
        for f in os.listdir(cand_dir)
        if f in canonical_set
    )
    if "candidates_all_time.json" in all_files:
        all_files.remove("candidates_all_time.json")
        all_files.insert(0, "candidates_all_time.json")
    for fn in all_files:
        fp = os.path.join(cand_dir, fn)
        try:
            rows = load_json_fast(fp)
        except Exception:
            continue
        if not isinstance(rows, list):
            continue
        for it in rows:
            if not isinstance(it, dict):
                continue
            raw_id = it.get("id")
            if it.get("mal_id") is None and str(raw_id or "").isdigit():
                iv = int(raw_id)
                if 20200000 <= iv <= 20299999:
                    continue
            mid = str(it.get("mal_id") or "")
            aid = str(it.get("anilist_id") or "")
            tk = norm_title_key(str(it.get("en") or it.get("title") or ""))
            if (mid and mid in seen_mal) or (aid and aid in seen_al) or (tk and tk in seen_t):
                continue
            if mid:
                seen_mal.add(mid)
            if aid:
                seen_al.add(aid)
            if tk:
                seen_t.add(tk)
            pool.append(it)
    return pool


def _load_raw_candidates_for_spec(spec: Dict[str, Any], cand_dir: str) -> List[Dict[str, Any]]:
    cid = spec["id"]
    if cid == "all-time":
        if os.environ.get("ANIMETOP_LEGACY_ALLTIME") == "1":
            return load_json_fast(os.path.join(cand_dir, "candidates_all_time.json"))
        unified = _load_unified_candidate_pool(cand_dir)
        if len(unified) >= 600:
            print(f"Loaded {len(unified)} unified candidates across all pools for all-time")
            return unified
        return load_json_fast(os.path.join(cand_dir, "candidates_all_time.json"))
    cand_name = CANDIDATE_FILE_MAP.get(cid)
    cand_path = os.path.join(cand_dir, cand_name) if cand_name else None
    if cand_path and os.path.exists(cand_path):
        raw = load_json_fast(cand_path)
        print(f"Loaded {len(raw)} candidates from {cand_name}")
        return raw
    if cid == "2026-winter":
        return get_winter_2026_raw()
    if cid == "2026-spring":
        return get_spring_2026_raw()
    if cid == "2026-summer":
        return get_summer_2026_candidates()
    if cid == "2026-fall":
        return get_fall_2026_ongoing_raw()
    if cid in ("era-2010s", "era-2000s", "era-classic"):
        al_cache = load_json_fast(os.path.join(base_dir, "data", "anilist_metadata_cache.json"))
        all_time_raw = _load_raw_candidates_for_spec({"id": "all-time"}, cand_dir)
        y_min, y_max = (2010, 2019) if cid == "era-2010s" else ((2000, 2009) if cid == "era-2000s" else (1960, 1999))
        filtered = []
        for it in all_time_raw:
            ae = al_cache.get(str(it.get("anilist_id") or it.get("id"))) or {}
            y = (ae.get("startDate") or {}).get("year") or it.get("release_year") or it.get("year")
            if y and str(y).isdigit() and y_min <= int(y) <= y_max:
                filtered.append(it)
        print(f"Loaded {len(filtered)} era candidates ({y_min}-{y_max}) for {cid}")
        return filtered
    return get_year_top_raw(int(spec["year"]))


def _process_single_collection_worker(
    args: tuple[Any, ...],
    executor: Optional[concurrent.futures.ProcessPoolExecutor] = None,
) -> Dict[str, Any]:
    spec, posters_cache, cand_dir, data_coll_dir, public_coll_dir, item_workers = args
    cid = spec["id"]
    fname = spec["file_name"]
    raw = _load_raw_candidates_for_spec(spec, cand_dir)
    enriched = build_collection(
        cid,
        raw,
        max_items=spec["target_count"],
        posters_cache=posters_cache,
        season=spec.get("season"),
        year=spec.get("year"),
        max_workers=item_workers,
        executor=executor,
    )

    dump_json_fast(os.path.join(data_coll_dir, fname), enriched, pretty=True)
    lean_enriched = strip_heavy_frontend_fields(enriched)
    dump_json_fast(os.path.join(public_coll_dir, fname), lean_enriched, pretty=False)

    if cid == "2026-summer":
        dump_json_fast(os.path.join(base_dir, "data", "anime_top50_enriched.json"), enriched, pretty=False)
        dump_json_fast(os.path.join(base_dir, "public", "animetop_export.json"), lean_enriched, pretty=False)
        xml_content = generate_mal_xml(enriched, collection_label=spec["label"])
        with open(os.path.join(base_dir, "public", "animetop_export.xml"), "w", encoding="utf-8") as xf:
            xf.write(xml_content)

    avg_cqi = round(sum(x.get("cqi", 0) for x in enriched) / len(enriched), 3) if enriched else 0.0
    top_title = enriched[0].get("en", "Unknown") if enriched else ""
    print(f"[OK] Saved {len(enriched)} items for {cid} -> {fname} (Top 1: {top_title}, Avg CQI: {avg_cqi})")

    return {
        "id": cid,
        "file_name": fname,
        "url": f"/data/collections/{fname}",
        "label": spec["label"],
        "group": spec["group"],
        "type": spec["type"],
        "icon": spec["icon"],
        "year": spec["year"],
        "season": spec["season"],
        "status": spec["status"],
        "status_badge": spec["status_badge"],
        "description": spec["description"],
        "items_count": len(enriched),
        "avg_cqi": avg_cqi,
        "top_title": top_title,
    }


def _propagate_eastern_votes(
    worker_specs: List[tuple[Any, ...]],
    data_coll_dir: str,
    public_coll_dir: str,
) -> Dict[str, Dict[str, Any]]:
    enriched_pool_by_id: Dict[str, Dict[str, Any]] = {}
    for ws in worker_specs:
        cpath = os.path.join(data_coll_dir, ws[0]["file_name"])
        if not os.path.exists(cpath):
            continue
        for it in load_json_fast(cpath):
            key = str(it.get("mal_id") or it.get("id") or "")
            if key and (key not in enriched_pool_by_id or ws[0]["id"] == "all-time"):
                enriched_pool_by_id[key] = it

    bgm_votes, adb_votes, fm_votes = load_eastern_votes(base_dir)
    for key, it in enriched_pool_by_id.items():
        cult = it.get("cultural")
        if isinstance(cult, dict):
            votes_obj = {
                k: m[key]
                for k, m in (("bangumi", bgm_votes), ("anidb", adb_votes), ("filmarks", fm_votes))
                if key in m
            }
            if votes_obj:
                cult["platform_votes"] = votes_obj

    for ws in worker_specs:
        pub_fp = os.path.join(public_coll_dir, ws[0]["file_name"])
        if not os.path.exists(pub_fp):
            continue
        rows_pub = load_json_fast(pub_fp)
        changed = False
        for it in rows_pub:
            key = str(it.get("mal_id") or it.get("id") or "")
            cult = it.get("cultural")
            if isinstance(cult, dict):
                votes_obj = {
                    k: m[key]
                    for k, m in (("bangumi", bgm_votes), ("anidb", adb_votes), ("filmarks", fm_votes))
                    if key in m
                }
                if votes_obj and cult.get("platform_votes") != votes_obj:
                    cult["platform_votes"] = votes_obj
                    changed = True
        if changed:
            dump_json_fast(pub_fp, rows_pub, pretty=False)

    return enriched_pool_by_id


def _summary_from_existing(spec: Dict[str, Any], data_coll_dir: str) -> Optional[Dict[str, Any]]:
    cid = spec["id"]
    fname = spec["file_name"]
    cpath = os.path.join(data_coll_dir, fname)
    if not os.path.exists(cpath):
        return None
    enriched = load_json_fast(cpath)
    if not isinstance(enriched, list):
        return None
    avg_cqi = round(sum(x.get("cqi", 0) for x in enriched) / len(enriched), 3) if enriched else 0.0
    top_title = enriched[0].get("en", "Unknown") if enriched else ""
    return {
        "id": cid,
        "file_name": fname,
        "url": f"/data/collections/{fname}",
        "label": spec["label"],
        "group": spec["group"],
        "type": spec["type"],
        "icon": spec["icon"],
        "year": spec["year"],
        "season": spec["season"],
        "status": spec["status"],
        "status_badge": spec["status_badge"],
        "description": spec["description"],
        "items_count": len(enriched),
        "avg_cqi": avg_cqi,
        "top_title": top_title,
    }


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Build AnimeTop collections through the Honest CQI pipeline.")
    parser.add_argument(
        "--ids",
        default="",
        help="Optional comma-separated collection IDs for incremental rebuild (reuses untouched collection JSONs).",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Automatically skip collections whose candidate file, core code, and upstream caches match the last build hash.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=max(1, min(6, (os.cpu_count() or 2) - 1)),
        help="Worker processes for parallel collection enrichment (default: min(6, cpu_count-1)).",
    )
    args = parser.parse_args(argv)
    target_ids = {s.strip() for s in args.ids.split(",") if s.strip()} if args.ids else set()

    data_coll_dir = os.path.join(base_dir, "data", "collections")
    public_coll_dir = os.path.join(base_dir, "public", "data", "collections")
    ensure_dirs([data_coll_dir, public_coll_dir])

    collections_specs = build_main_collection_specs()
    posters_cache_path = os.path.join(base_dir, "data", "posters_cache.json")
    posters_cache = load_json_fast(posters_cache_path) if os.path.exists(posters_cache_path) else {}
    if posters_cache:
        print(f"Loaded {len(posters_cache)} verified posters from cache.")

    cand_dir = os.path.join(base_dir, "data", "candidates")
    t_start = time.perf_counter()
    worker_specs = [
        (spec, posters_cache, cand_dir, data_coll_dir, public_coll_dir, 1)
        for spec in collections_specs
    ]

    results_by_id: Dict[str, Dict[str, Any]] = {}
    reused_count = 0
    active_specs: List[tuple[Any, ...]] = []
    cache_manifest_path = os.path.join(base_dir, ".astro", "collections_build_cache.json")
    prev_hashes: Dict[str, str] = load_json_fast(cache_manifest_path) if (args.incremental and os.path.exists(cache_manifest_path)) else {}
    global_sig = ""
    if args.incremental:
        h_g = hashlib.sha256()
        core_dir = os.path.join(src_dir, "animetop", "core")
        for root_d in (core_dir,):
            if os.path.isdir(root_d):
                for fn in sorted(os.listdir(root_d)):
                    if fn.endswith(".py"):
                        st = os.stat(os.path.join(root_d, fn))
                        h_g.update(f"{fn}:{st.st_size}:{int(st.st_mtime)}".encode())
        for cache_name in (
            "bangumi_cache.json", "filmarks_cache.json", "anidb_cache.json",
            "absa_ensemble_cache.json", "absa_llm_cache.json", "anilist_metadata_cache.json",
            "anilist_tags_cache.json", "mal_statistics_cache.json", "ru_titles_cache.json",
        ):
            cp = os.path.join(base_dir, "data", cache_name)
            if os.path.exists(cp):
                st = os.stat(cp)
                h_g.update(f"{cache_name}:{st.st_size}:{int(st.st_mtime)}".encode())
        global_sig = h_g.hexdigest()
    new_hashes: Dict[str, str] = {}

    for ws in worker_specs:
        cid = ws[0]["id"]
        spec_sig = ""
        if args.incremental:
            hs = hashlib.sha256(global_sig.encode())
            hs.update(repr(ws[0]).encode("utf-8", errors="ignore"))
            cfile = CANDIDATE_FILE_MAP.get(cid)
            if cfile:
                cfp = os.path.join(cand_dir, cfile)
                if os.path.exists(cfp):
                    st = os.stat(cfp)
                    hs.update(f"{cfile}:{st.st_size}:{int(st.st_mtime)}".encode())
            spec_sig = hs.hexdigest()
            new_hashes[cid] = spec_sig

        skip_by_ids = bool(target_ids and cid not in target_ids)
        skip_by_hash = bool(args.incremental and not target_ids and prev_hashes.get(cid) == spec_sig)
        if skip_by_ids or skip_by_hash:
            existing_sum = _summary_from_existing(ws[0], data_coll_dir)
            pub_ok = os.path.exists(os.path.join(public_coll_dir, ws[0]["file_name"]))
            if existing_sum is not None and pub_ok:
                results_by_id[cid] = existing_sum
                reused_count += 1
                continue
        active_specs.append(ws)

    if target_ids or args.incremental:
        unknown = sorted(target_ids - {ws[0]["id"] for ws in worker_specs})
        if unknown:
            print(f"[WARN] Unknown --ids ignored: {', '.join(unknown)}")
        print(f"Incremental rebuild: {len(active_specs)} collection(s) to build, {reused_count} reused.")

    # Split heavy giant pools (all-time, era-*) to run in main process with item-level ProcessPoolExecutor,
    # avoiding nested daemonic pools while saturating all cores on the 10k-candidate all-time straggler.
    heavy_ids = {"all-time", "era-2010s", "era-2000s", "era-classic"}
    small_specs = [ws for ws in active_specs if ws[0]["id"] not in heavy_ids]
    heavy_specs = [
        (ws[0], ws[1], ws[2], ws[3], ws[4], max(1, int(args.workers)))
        for ws in active_specs
        if ws[0]["id"] in heavy_ids
    ]

    max_workers = max(1, min(int(args.workers), len(small_specs) if small_specs else 1))
    if max_workers > 1 and len(small_specs) > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as pool:
            for res in pool.map(_process_single_collection_worker, small_specs):
                results_by_id[res["id"]] = res
    else:
        for ws in small_specs:
            res = _process_single_collection_worker(ws)
            results_by_id[res["id"]] = res

    if heavy_specs:
        heavy_workers = max(1, int(args.workers))
        if heavy_workers > 1:
            # Reuse ONE persistent ProcessPoolExecutor across all 4 giant collections so
            # worker processes load the 200+ MB review/metadata caches only once via @lru_cache.
            with concurrent.futures.ProcessPoolExecutor(max_workers=heavy_workers) as shared_pool:
                for ws in heavy_specs:
                    res = _process_single_collection_worker(ws, executor=shared_pool)
                    results_by_id[res["id"]] = res
        else:
            for ws in heavy_specs:
                res = _process_single_collection_worker(ws)
                results_by_id[res["id"]] = res
    max_workers = max(1, int(args.workers))
    manifest = [results_by_id[ws[0]["id"]] for ws in worker_specs]

    enriched_pool_by_id = _propagate_eastern_votes(worker_specs, data_coll_dir, public_coll_dir)

    for ts in build_themed_specs():
        seen_t_titles: set[str] = set()
        seen_t_al: set[Any] = set()
        candidates: List[Dict[str, Any]] = []
        for it in sorted(
            enriched_pool_by_id.values(),
            key=lambda x: (x.get("cqi_rank", x.get("cqi", 0)), x.get("cqi", 0), x.get("mal_score", 0)),
            reverse=True,
        ):
            if not ts["pred"](it):
                continue
            tk = norm_title_key(str(it.get("en") or it.get("title") or ""))
            alid = it.get("anilist_id")
            if (tk and tk in seen_t_titles) or (alid and alid in seen_t_al):
                continue
            seen_t_titles.add(tk)
            if alid:
                seen_t_al.add(alid)
            candidates.append(dict(it))
            if len(candidates) >= ts["target_count"]:
                break
        for idx, it in enumerate(candidates, 1):
            it["rank"] = idx
            it["quality_rank"] = idx
            it["is_curated_top20"] = bool(idx <= 20)
            it["collection_id"] = ts["id"]
        dump_json_fast(os.path.join(data_coll_dir, ts["file_name"]), candidates, pretty=True)
        dump_json_fast(os.path.join(public_coll_dir, ts["file_name"]), strip_heavy_frontend_fields(candidates), pretty=False)
        avg_cqi_t = round(sum(x.get("cqi", 0) for x in candidates) / max(1, len(candidates)), 3)
        top_t = candidates[0].get("en", "") if candidates else ""
        manifest.append({
            "id": ts["id"],
            "file_name": ts["file_name"],
            "url": f"/data/collections/{ts['file_name']}",
            "label": ts["label"],
            "group": ts["group"],
            "type": ts["type"],
            "icon": ts["icon"],
            "year": ts["year"],
            "season": ts["season"],
            "status": ts["status"],
            "status_badge": ts["status_badge"],
            "description": ts["description"],
            "items_count": len(candidates),
            "avg_cqi": avg_cqi_t,
            "top_title": top_t,
        })
        print(f"[OK] Saved {len(candidates)} themed items for {ts['id']} -> {ts['file_name']} (Top 1: {top_t}, Avg CQI: {avg_cqi_t})")

    for m in manifest:
        en_t = EN_MANIFEST_MAP.get(m["id"])
        if en_t:
            m["label_en"], m["status_badge_en"], m["description_en"] = en_t

    manifest_data_path = os.path.join(base_dir, "data", "collections_manifest.json")
    manifest_pub_path = os.path.join(base_dir, "public", "data", "collections_manifest.json")
    dump_json_fast(manifest_data_path, manifest, pretty=False)
    dump_json_fast(manifest_pub_path, manifest, pretty=False)

    build_catalog_indices(base_dir, worker_specs, public_coll_dir)

    if args.incremental and new_hashes:
        os.makedirs(os.path.dirname(cache_manifest_path), exist_ok=True)
        dump_json_fast(cache_manifest_path, new_hashes, pretty=False)

    total_built = sum(item["items_count"] for item in manifest)
    elapsed_s = time.perf_counter() - t_start
    print("\n==========================================")
    print(f"All {len(manifest)} collections successfully built in {elapsed_s:.2f}s (workers={max_workers})!")
    print(f"Total anime titles processed: {total_built}")
    print(f"Manifest written to {manifest_pub_path}")
    print("==========================================")


if __name__ == "__main__":
    main()
