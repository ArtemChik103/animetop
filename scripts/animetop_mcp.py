"""
AnimeTop Honest CQI — Local CLI & MCP Server (zero-scraping, offline-first).
Reads public/data/catalog.parquet & public/data/reading.parquet (via pyarrow)
with automatic fallback to JSON caches in public/data/.

Usage:
  CLI mode:
    python scripts/animetop_mcp.py search "Cowboy Bebop"
    python scripts/animetop_mcp.py title 1
    python scripts/animetop_mcp.py top --genre Sci-Fi --limit 10 --no-rev-adj
    python scripts/animetop_mcp.py compare 1 5114
    python scripts/animetop_mcp.py reading "Berserk" --adapted-only
    python scripts/animetop_mcp.py audit my_mal_export.xml
    python scripts/animetop_mcp.py stats

  MCP stdio server mode (requires optional `mcp` package):
    python scripts/animetop_mcp.py --mcp
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
PUB_DATA = ROOT / "public" / "data"
CATALOG_PARQUET = PUB_DATA / "catalog.parquet"
CATALOG_JSON = PUB_DATA / "catalog_index.json"
READING_PARQUET = PUB_DATA / "reading.parquet"
READING_JSON = PUB_DATA / "reading_catalog.json"

_ANIME_CACHE: Optional[List[Dict[str, Any]]] = None
_READING_CACHE: Optional[List[Dict[str, Any]]] = None


def _load_parquet_or_json(pq_path: Path, json_path: Path) -> List[Dict[str, Any]]:
    if pq_path.exists():
        try:
            import pyarrow.parquet as pq  # type: ignore[import-untyped]

            table = pq.read_table(pq_path)
            return list(table.to_pylist())
        except Exception:
            pass
    if json_path.exists():
        data = json.loads(json_path.read_text(encoding="utf-8"))
        return list(data) if isinstance(data, list) else []
    return []


def load_anime_rows() -> List[Dict[str, Any]]:
    global _ANIME_CACHE
    if _ANIME_CACHE is None:
        _ANIME_CACHE = _load_parquet_or_json(CATALOG_PARQUET, CATALOG_JSON)
    return _ANIME_CACHE


def load_reading_rows() -> List[Dict[str, Any]]:
    global _READING_CACHE
    if _READING_CACHE is None:
        _READING_CACHE = _load_parquet_or_json(READING_PARQUET, READING_JSON)
    return _READING_CACHE


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val) if val is not None else default
    except (TypeError, ValueError):
        return default


def _genres_text(row: Dict[str, Any]) -> str:
    g = row.get("genres")
    if isinstance(g, list):
        return " ".join(str(x) for x in g)
    return str(g or "").replace("|", " ")


def _title_en(row: Dict[str, Any]) -> str:
    return str(row.get("en") or row.get("title_en") or "")


def _title_ru(row: Dict[str, Any]) -> str:
    return str(row.get("ru") or row.get("title_ru") or "")


def _title_jp(row: Dict[str, Any]) -> str:
    return str(row.get("jp") or row.get("title_jp") or "")


def _cqi_effective(row: Dict[str, Any], include_rev_adj: bool = True) -> float:
    base = _safe_float(row.get("cqi_rank") if row.get("cqi_rank") is not None else row.get("cqi"))
    if include_rev_adj:
        return base
    return round(base - _safe_float(row.get("rev_adj"), 0.0), 3)


def _compact_anime(row: Dict[str, Any], include_rev_adj: bool = True) -> Dict[str, Any]:
    mal = _safe_float(row.get("mal_score"))
    eff = _cqi_effective(row, include_rev_adj=include_rev_adj)
    return {
        "mal_id": str(row.get("mal_id") or row.get("id") or ""),
        "en": _title_en(row),
        "ru": _title_ru(row),
        "year": row.get("year"),
        "studio": row.get("studio") or "",
        "format": row.get("format_type") or row.get("format") or "",
        "cqi_rank": round(eff, 3),
        "mal_score": round(mal, 2),
        "delta": round(eff - mal, 3),
        "rev_adj": round(_safe_float(row.get("rev_adj"), 0.0), 3),
        "confidence_tier": row.get("confidence_tier") or "",
        "global_rank": row.get("global_rank"),
        "is_hidden_gem": bool(row.get("is_hidden_gem")),
    }


def search_anime(
    query: str,
    genre: str = "",
    studio: str = "",
    year_from: int = 0,
    year_to: int = 9999,
    min_cqi: float = 0.0,
    include_rev_adj: bool = True,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    q = query.strip().lower()
    g_q = genre.strip().lower()
    s_q = studio.strip().lower()
    matches: List[Dict[str, Any]] = []
    for r in load_anime_rows():
        yr = int(r.get("year") or 0)
        if yr and (yr < year_from or yr > year_to):
            continue
        if g_q and g_q not in _genres_text(r).lower() and g_q not in str(r.get("primary_genre") or "").lower():
            continue
        if s_q and s_q not in str(r.get("studio") or "").lower():
            continue
        if _cqi_effective(r, include_rev_adj=include_rev_adj) < min_cqi:
            continue
        if q:
            blob = f"{_title_en(r)} {_title_ru(r)} {_title_jp(r)} {r.get('studio') or ''}".lower()
            if q not in blob:
                continue
        matches.append(r)
    matches.sort(key=lambda x: _cqi_effective(x, include_rev_adj=include_rev_adj), reverse=True)
    return [_compact_anime(x, include_rev_adj=include_rev_adj) for x in matches[: max(1, min(limit, 50))]]


def get_anime(mal_id: str) -> Optional[Dict[str, Any]]:
    target = str(mal_id).strip()
    for r in load_anime_rows():
        if str(r.get("mal_id") or r.get("id") or "") == target:
            out = dict(r)
            out["cqi_rank_no_rev_adj"] = _cqi_effective(r, include_rev_adj=False)
            return out
    return None


def top_anime(
    genre: str = "",
    year_from: int = 0,
    year_to: int = 9999,
    min_conf: str = "",
    include_rev_adj: bool = True,
    limit: int = 15,
) -> List[Dict[str, Any]]:
    mc = min_conf.strip().lower()
    rows = []
    for r in load_anime_rows():
        yr = int(r.get("year") or 0)
        if yr and (yr < year_from or yr > year_to):
            continue
        if genre and genre.lower() not in _genres_text(r).lower() and genre.lower() not in str(r.get("primary_genre") or "").lower():
            continue
        ct = str(r.get("confidence_tier") or "").lower()
        if mc == "high" and ct != "high":
            continue
        if mc == "no_low" and ct == "low":
            continue
        rows.append(r)
    rows.sort(key=lambda x: _cqi_effective(x, include_rev_adj=include_rev_adj), reverse=True)
    return [_compact_anime(x, include_rev_adj=include_rev_adj) for x in rows[: max(1, min(limit, 100))]]


def compare_anime(mal_id_a: str, mal_id_b: str) -> Dict[str, Any]:
    a = get_anime(mal_id_a)
    b = get_anime(mal_id_b)
    if not a or not b:
        return {"error": f"Title not found: a={bool(a)}, b={bool(b)}"}
    ca = _compact_anime(a)
    cb = _compact_anime(b)
    return {
        "a": ca,
        "b": cb,
        "diff_a_minus_b": {
            "cqi_rank": round(ca["cqi_rank"] - cb["cqi_rank"], 3),
            "mal_score": round(ca["mal_score"] - cb["mal_score"], 2),
            "delta": round(ca["delta"] - cb["delta"], 3),
            "rev_adj": round(ca["rev_adj"] - cb["rev_adj"], 3),
        },
        "leader_cqi": ca["mal_id"] if ca["cqi_rank"] >= cb["cqi_rank"] else cb["mal_id"],
        "leader_mal": ca["mal_id"] if ca["mal_score"] >= cb["mal_score"] else cb["mal_id"],
    }


def search_reading(
    query: str = "",
    category: str = "",
    adapted_only: bool = False,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    q = query.strip().lower()
    cat = category.strip().lower()
    rows = []
    for r in load_reading_rows():
        if cat and str(r.get("reading_category") or "").lower() != cat:
            continue
        has_adapt = bool(r.get("anime_adaptation") or r.get("anime_mal_id"))
        if adapted_only and not has_adapt:
            continue
        if q:
            blob = f"{r.get('en') or ''} {r.get('ru') or ''} {r.get('romaji') or ''}".lower()
            if q not in blob:
                continue
        rows.append(r)
    rows.sort(key=lambda x: _safe_float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi")), reverse=True)
    out = []
    for r in rows[: max(1, min(limit, 50))]:
        out.append({
            "id": str(r.get("id") or ""),
            "en": r.get("en") or "",
            "ru": r.get("ru") or "",
            "category": r.get("reading_category") or "",
            "status": r.get("status") or "",
            "year": r.get("year"),
            "cqi_rank": round(_safe_float(r.get("cqi_rank") if r.get("cqi_rank") is not None else r.get("cqi")), 3),
            "ref_score": round(_safe_float(r.get("ref_score")), 2),
            "adaptation_delta": r.get("adaptation_delta"),
            "confidence_tier": r.get("confidence_tier") or "",
        })
    return out


def dataset_stats() -> Dict[str, Any]:
    anime = load_anime_rows()
    reading = load_reading_rows()
    tiers: Dict[str, int] = {}
    for r in anime:
        t = str(r.get("confidence_tier") or "unknown")
        tiers[t] = tiers.get(t, 0) + 1
    cats: Dict[str, int] = {}
    for r in reading:
        c = str(r.get("reading_category") or "unknown")
        cats[c] = cats.get(c, 0) + 1
    return {
        "anime_count": len(anime),
        "anime_confidence_tiers": tiers,
        "anime_source": "parquet" if CATALOG_PARQUET.exists() else "json",
        "reading_count": len(reading),
        "reading_categories": cats,
        "reading_source": "parquet" if READING_PARQUET.exists() else "json",
    }


def audit_mal_xml(xml_path: str, limit: int = 8) -> Dict[str, Any]:
    """Audit a local MyAnimeList XML export offline against Honest CQI, E-W lean, rev_adj, and Reading."""
    import xml.etree.ElementTree as ET

    p = Path(xml_path)
    if not p.exists():
        return {"error": f"XML file not found: {xml_path}"}
    try:
        tree = ET.parse(p)
        xml_root = tree.getroot()
    except ET.ParseError as exc:
        return {"error": f"Invalid MAL XML: {exc}"}

    by_id = {str(r.get("mal_id") or r.get("id") or ""): r for r in load_anime_rows()}
    watched_ids = set()
    matched = []
    genre_counts: Dict[str, int] = {}
    ew_diffs: List[float] = []
    user_vs_cqi: List[float] = []
    rev_impacts: List[Dict[str, Any]] = []

    for node in xml_root.findall("anime"):
        mid = (node.findtext("series_animedb_id") or "").strip()
        if not mid:
            continue
        status = (node.findtext("my_status") or "").strip()
        try:
            u_score = float((node.findtext("my_score") or "0").strip())
        except ValueError:
            u_score = 0.0
        if status and status != "Plan to Watch":
            watched_ids.add(mid)
        row = by_id.get(mid)
        if not row or status == "Plan to Watch":
            continue
        matched.append(row)
        for g in _genres_text(row).split():
            if g:
                genre_counts[g] = genre_counts.get(g, 0) + 1
        ze = row.get("z_east") if row.get("z_east") is not None else (row.get("cultural") or {}).get("z_east")
        zw = row.get("z_west") if row.get("z_west") is not None else (row.get("cultural") or {}).get("z_west")
        if ze is not None and zw is not None:
            ew_diffs.append(float(ze) - float(zw))
        cqi_val = _cqi_effective(row, include_rev_adj=True)
        if u_score > 0:
            user_vs_cqi.append(u_score - cqi_val)
        ra = _safe_float(row.get("rev_adj"), 0.0)
        if abs(ra) >= 0.05:
            rev_impacts.append({
                "mal_id": mid,
                "en": _title_en(row),
                "year": row.get("year"),
                "cqi_rank": round(cqi_val, 3),
                "rev_adj": round(ra, 3),
                "cqi_no_rev_adj": round(cqi_val - ra, 3),
            })

    top_genres = [g for g, _ in sorted(genre_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
    rev_impacts.sort(key=lambda x: abs(x["rev_adj"]), reverse=True)

    # Unwatched niche gems matching user's top genres
    unwatched_gems = [
        r for r in load_anime_rows()
        if str(r.get("mal_id") or r.get("id") or "") not in watched_ids
        and bool(r.get("is_hidden_gem"))
        and (not top_genres or any(g in _genres_text(r) for g in top_genres))
    ]
    unwatched_gems.sort(key=lambda r: _cqi_effective(r), reverse=True)

    # Reading picks for watched titles that have a source adaptation
    reading_picks = []
    for r in load_reading_rows():
        a_mid = str(r.get("anime_mal_id") or "")
        if a_mid and a_mid in watched_ids:
            reading_picks.append({
                "id": str(r.get("id") or ""),
                "en": r.get("en") or "",
                "category": r.get("reading_category") or "",
                "source_cqi": round(_safe_float(r.get("cqi_rank") if r.get("cqi_rank") is not None else r.get("cqi")), 3),
                "adaptation_delta": r.get("adaptation_delta"),
                "anime_mal_id": a_mid,
            })
    reading_picks.sort(key=lambda x: x["source_cqi"], reverse=True)

    avg_ew = round(sum(ew_diffs) / len(ew_diffs), 3) if ew_diffs else None
    lean = "East-leaning" if (avg_ew is not None and avg_ew > 0.1) else "West-leaning" if (avg_ew is not None and avg_ew < -0.1) else "Balanced"
    # Batch v1.x vs v2.0-shadow (half_under_6) comparison across user's watched shelf
    v2_shifts: List[Dict[str, Any]] = []
    for r in matched:
        yr = int(r.get("year") or 0)
        age = max(0, 2027 - yr) if yr > 0 else 10
        ra = _safe_float(r.get("rev_adj"), 0.0)
        if age < 6 and abs(-0.5 * ra) >= 0.01:
            v1_cqi = _cqi_effective(r)
            delta_v2 = round(-0.5 * ra, 4)
            v2_shifts.append({
                "mal_id": str(r.get("mal_id") or r.get("id") or ""),
                "en": _title_en(r),
                "year": yr,
                "cqi_v1": round(v1_cqi, 3),
                "cqi_v2_half_under_6": round(v1_cqi + delta_v2, 3),
                "delta_v2": delta_v2,
            })
    v2_shifts.sort(key=lambda x: abs(x["delta_v2"]), reverse=True)
    return {
        "xml_file": p.name,
        "watched_entries_in_xml": len(watched_ids),
        "matched_in_catalog": len(matched),
        "mean_east_minus_west": avg_ew,
        "taste_lean": lean if avg_ew is not None else "Insufficient E-W overlap",
        "mean_user_minus_cqi": round(sum(user_vs_cqi) / len(user_vs_cqi), 3) if user_vs_cqi else None,
        "top_genres": top_genres,
        "biggest_rev_adj_impacts": rev_impacts[:limit],
        "v2_shadow_biggest_shifts": v2_shifts[:limit],
        "recommended_unwatched_gems": [_compact_anime(x) for x in unwatched_gems[:limit]],
        "reading_source_picks": reading_picks[:limit],
    }


def _run_mcp_server() -> None:
    from mcp.server.fastmcp import FastMCP  # type: ignore[import-untyped]

    mcp = FastMCP("animetop-honest-cqi")

    @mcp.tool()
    def tool_search_anime(
        query: str,
        genre: str = "",
        studio: str = "",
        year_from: int = 0,
        year_to: int = 9999,
        min_cqi: float = 0.0,
        include_rev_adj: bool = True,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Search AnimeTop Honest CQI anime catalog offline."""
        return search_anime(query, genre, studio, year_from, year_to, min_cqi, include_rev_adj, limit)

    @mcp.tool()
    def tool_get_anime(mal_id: str) -> Dict[str, Any]:
        """Get full Honest CQI metrics for a single anime by MyAnimeList ID."""
        res = get_anime(mal_id)
        return res if res is not None else {"error": f"MAL ID {mal_id} not found"}

    @mcp.tool()
    def tool_top_anime(
        genre: str = "",
        year_from: int = 0,
        year_to: int = 9999,
        min_conf: str = "",
        include_rev_adj: bool = True,
        limit: int = 15,
    ) -> List[Dict[str, Any]]:
        """Get top-ranked anime by Honest CQI (toggle rev_adj on/off)."""
        return top_anime(genre, year_from, year_to, min_conf, include_rev_adj, limit)

    @mcp.tool()
    def tool_compare_anime(mal_id_a: str, mal_id_b: str) -> Dict[str, Any]:
        """Compare two anime side-by-side on Honest CQI, MAL, delta, and rev_adj."""
        return compare_anime(mal_id_a, mal_id_b)

    @mcp.tool()
    def tool_search_reading(query: str = "", category: str = "", adapted_only: bool = False, limit: int = 10) -> List[Dict[str, Any]]:
        """Search Reading Edition (manga, light novels, manhwa, manhua, web novels)."""
        return search_reading(query, category, adapted_only, limit)

    @mcp.tool()
    def tool_dataset_stats() -> Dict[str, Any]:
        """Return live dataset row counts, confidence tiers, and Reading categories."""
        return dataset_stats()

    @mcp.tool()
    def tool_audit_mal_xml(xml_path: str, limit: int = 8) -> Dict[str, Any]:
        """Audit a local MyAnimeList XML export offline for E-W lean, rev_adj impacts, gems, and Reading picks."""
        return audit_mal_xml(xml_path, limit=limit)

    @mcp.tool()
    def tool_compare_v1_vs_v2(mal_id: str) -> Dict[str, Any]:
        """Compare frozen v1.x Honest CQI vs v2.0 shadow age-gated variants (half_under_6, ramp_4_7) for one title."""
        return compare_v1_vs_v2(mal_id)

    @mcp.tool()
    def tool_explain_missing_platforms(mal_id: str) -> Dict[str, Any]:
        """Explain observed vs missing platforms (and Bangumi merged/structural status) for one anime."""
        return explain_missing_platforms(mal_id)

    mcp.run(transport="stdio")


def compare_v1_vs_v2(mal_id: str) -> Dict[str, Any]:
    row = next((r for r in load_anime_rows() if str(r.get("mal_id") or r.get("id")) == str(mal_id)), None)
    if row is None:
        return {"error": f"MAL ID {mal_id} not found"}
    yr = int(row.get("year") or 0)
    age = max(0, 2027 - yr) if yr > 0 else 10
    v1 = _safe_float(row.get("cqi_rank") if row.get("cqi_rank") is not None else row.get("cqi"))
    ra = _safe_float(row.get("rev_adj"), 0.0)
    w_half = 1.0 if age >= 6 else 0.5
    w_ramp = max(0.0, min(1.0, (age - 4.0) / 3.0))
    return {
        "mal_id": str(mal_id),
        "en": _title_en(row),
        "year": yr,
        "age": age,
        "rev_adj_v1": round(ra, 4),
        "cqi_v1_frozen": round(v1, 3),
        "cqi_v2_half_under_6": round(v1 + (w_half - 1.0) * ra, 3),
        "delta_half_under_6": round((w_half - 1.0) * ra, 4),
        "cqi_v2_ramp_4_7": round(v1 + (w_ramp - 1.0) * ra, 3),
        "delta_ramp_4_7": round((w_ramp - 1.0) * ra, 4),
    }


def explain_missing_platforms(mal_id: str) -> Dict[str, Any]:
    row = next((r for r in load_anime_rows() if str(r.get("mal_id") or r.get("id")) == str(mal_id)), None)
    if row is None:
        return {"error": f"MAL ID {mal_id} not found"}
    raw_obs = (row.get("cultural") or {}).get("observed_platforms") if isinstance(row.get("cultural"), dict) else row.get("observed_platforms")
    if isinstance(raw_obs, str):
        obs = [x for x in raw_obs.split("|") if x]
    else:
        obs = list(raw_obs or [])
    all_plats = ["mal", "anilist", "bangumi", "filmarks", "anidb"]
    missing = [p for p in all_plats if p not in obs]
    combo = "+".join(tag for k, tag in (("bangumi", "BGM"), ("filmarks", "FM"), ("anidb", "ADB")) if k in obs) or "WEST_ONLY"
    merged_ids = {"11741", "10863", "37095", "50360"}
    return {
        "mal_id": str(mal_id),
        "en": _title_en(row),
        "observed_platforms": obs,
        "missing_platforms": missing,
        "eastern_combo": combo,
        "bangumi_verified_merged": str(mal_id) in merged_ids,
        "note": (
            "Verified parent-merged Bangumi subject (never duplicated)."
            if str(mal_id) in merged_ids
            else ("No active Eastern platforms observed (WEST_ONLY)." if combo == "WEST_ONLY" else "Active Eastern consensus observed.")
        ),
    }


def main(argv: Optional[List[str]] = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="AnimeTop Honest CQI CLI & MCP server")
    ap.add_argument("--mcp", action="store_true", help="Run as stdio MCP server")
    sub = ap.add_subparsers(dest="cmd")

    p_s = sub.add_parser("search", help="Search anime titles")
    p_s.add_argument("query")
    p_s.add_argument("--genre", default="")
    p_s.add_argument("--studio", default="")
    p_s.add_argument("--year-from", type=int, default=0)
    p_s.add_argument("--year-to", type=int, default=9999)
    p_s.add_argument("--min-cqi", type=float, default=0.0)
    p_s.add_argument("--no-rev-adj", action="store_true")
    p_s.add_argument("--limit", type=int, default=10)

    p_t = sub.add_parser("title", help="Inspect one anime by MAL ID")
    p_t.add_argument("mal_id")

    p_top = sub.add_parser("top", help="Top anime leaderboard")
    p_top.add_argument("--genre", default="")
    p_top.add_argument("--year-from", type=int, default=0)
    p_top.add_argument("--year-to", type=int, default=9999)
    p_top.add_argument("--min-conf", default="")
    p_top.add_argument("--no-rev-adj", action="store_true")
    p_top.add_argument("--limit", type=int, default=15)

    p_cmp = sub.add_parser("compare", help="Compare two anime by MAL ID")
    p_cmp.add_argument("mal_id_a")
    p_cmp.add_argument("mal_id_b")

    p_rd = sub.add_parser("reading", help="Search Reading Edition")
    p_rd.add_argument("query", nargs="?", default="")
    p_rd.add_argument("--category", default="")
    p_rd.add_argument("--adapted-only", action="store_true")
    p_rd.add_argument("--limit", type=int, default=10)

    p_au = sub.add_parser("audit", help="Audit a local MyAnimeList XML export offline")
    p_au.add_argument("xml_path")
    p_au.add_argument("--limit", type=int, default=8)

    p_sh = sub.add_parser("shadow-diff", help="Compare frozen v1.x vs v2.0 shadow age gates")
    p_sh.add_argument("mal_id")

    p_pl = sub.add_parser("platforms", help="Explain observed vs missing platforms for one anime")
    p_pl.add_argument("mal_id")

    sub.add_parser("stats", help="Show dataset summary stats")

    args = ap.parse_args(argv)
    if args.mcp:
        _run_mcp_server()
        return

    res: Any
    if args.cmd == "search":
        res = search_anime(
            args.query, args.genre, args.studio, args.year_from, args.year_to, args.min_cqi, not args.no_rev_adj, args.limit
        )
    elif args.cmd == "title":
        res = get_anime(args.mal_id) or {"error": f"MAL ID {args.mal_id} not found"}
    elif args.cmd == "top":
        res = top_anime(args.genre, args.year_from, args.year_to, args.min_conf, not args.no_rev_adj, args.limit)
    elif args.cmd == "compare":
        res = compare_anime(args.mal_id_a, args.mal_id_b)
    elif args.cmd == "reading":
        res = search_reading(args.query, args.category, args.adapted_only, args.limit)
    elif args.cmd == "audit":
        res = audit_mal_xml(args.xml_path, limit=args.limit)
    elif args.cmd == "shadow-diff":
        res = compare_v1_vs_v2(args.mal_id)
    elif args.cmd == "platforms":
        res = explain_missing_platforms(args.mal_id)
    else:
        res = dataset_stats()
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
