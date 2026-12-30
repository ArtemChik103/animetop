"""
Generates compact, self-contained embeddable SVG badges (`public/badge/<mal_id>.svg`)
for every anime in `public/data/catalog_index.json`, plus Reading Edition badges
(`public/badge/reading-<id>.svg`) for `public/data/reading_catalog.json`.

Usage in GitHub READMEs / Shikimori / forums:
  ![Honest CQI](https://artemchik103.github.io/animetop/badge/820.svg)
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_DIR = os.path.join(BASE_DIR, "public", "badge")


def _score_color(score: float) -> str:
    if score >= 8.8:
        return "#10b981"  # emerald
    if score >= 8.3:
        return "#06b6d4"  # cyan
    if score >= 7.8:
        return "#6366f1"  # indigo
    if score >= 7.2:
        return "#f59e0b"  # amber
    return "#64748b"  # slate


def _render_badge(label: str, value: str, color: str) -> str:
    lw = max(72, int(len(label) * 6.8 + 16))
    vw = max(48, int(len(value) * 7.2 + 16))
    tw = lw + vw
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="20" role="img" aria-label="{label}: {value}">'
        f'<linearGradient id="s" x2="0" y2="100%"><stop offset="0" stop-color="#fff" stop-opacity=".12"/>'
        f'<stop offset="1" stop-opacity=".12"/></linearGradient>'
        f'<clipPath id="r"><rect width="{tw}" height="20" rx="4" fill="#fff"/></clipPath>'
        f'<g clip-path="url(#r)">'
        f'<rect width="{lw}" height="20" fill="#1e293b"/>'
        f'<rect x="{lw}" width="{vw}" height="20" fill="{color}"/>'
        f'<rect width="{tw}" height="20" fill="url(#s)"/>'
        f'</g>'
        f'<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" font-weight="700">'
        f'<text x="{lw / 2:.1f}" y="14">{label}</text>'
        f'<text x="{lw + vw / 2:.1f}" y="14">{value}</text>'
        f'</g></svg>'
    )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-svgs", action="store_true", help="Also emit SVG files to public/badge/ (astro.config.mjs emits dist/badge/ at build time)")
    args = ap.parse_args()
    anime_count = 0
    reading_count = 0
    if args.write_svgs:
        os.makedirs(OUT_DIR, exist_ok=True)
        if os.path.exists(CATALOG_PATH):
            items: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
            for it in items:
                mid = str(it.get("mal_id") or it.get("id") or "")
                if not mid.isdigit():
                    continue
                raw_sc = it.get("cqi_rank")
                sc = float(raw_sc) if raw_sc is not None else float(it.get("cqi") or 0.0)
                if sc <= 0:
                    continue
                conf = str(it.get("confidence_tier") or "low")
                svg = _render_badge("Honest CQI", f"{sc:.2f} {conf[0].upper()}", _score_color(sc))
                with open(os.path.join(OUT_DIR, f"{mid}.svg"), "w", encoding="utf-8") as f:
                    f.write(svg)
                anime_count += 1
        if os.path.exists(READING_PATH):
            r_items_s: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
            for it in r_items_s:
                rid = str(it.get("id") or "")
                if not rid:
                    continue
                raw_sc = it.get("cqi_rank")
                sc = float(raw_sc) if raw_sc is not None else float(it.get("cqi") or 0.0)
                if sc <= 0:
                    continue
                svg = _render_badge("Reading CQI", f"{sc:.2f}", _score_color(sc))
                with open(os.path.join(OUT_DIR, f"reading-{rid}.svg"), "w", encoding="utf-8") as f:
                    f.write(svg)
                reading_count += 1

    # Also build compact lookup + search JSONs for browser extension v2.1.0 & Ctrl+K palette
    lookup_out = os.path.join(BASE_DIR, "public", "data", "reading_lookup.json")
    search_out = os.path.join(BASE_DIR, "public", "data", "reading_search.json")
    raw_cache_path = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
    mdex_cache: Dict[str, Any] = {}
    if os.path.exists(raw_cache_path):
        try:
            mdex_cache = (json.load(open(raw_cache_path, encoding="utf-8")).get("mangadex")) or {}
        except Exception:
            mdex_cache = {}
    if os.path.exists(READING_PATH):
        r_items = json.load(open(READING_PATH, encoding="utf-8"))
        lookup_items: List[Dict[str, Any]] = []
        by_mal: Dict[str, Any] = {}
        by_al: Dict[str, Any] = {}
        by_mdex: Dict[str, Any] = {}
        by_slug: Dict[str, Any] = {}
        by_anime: Dict[str, Any] = {}
        r_search: List[Dict[str, Any]] = []
        import re as _re_slug
        def _mk_slug(s: str) -> str:
            return _re_slug.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")
        for it in r_items:
            asp_raw = it.get("aspects")
            asp_slim = (
                {k: round(float(v), 1) for k, v in asp_raw.items() if v is not None}
                if isinstance(asp_raw, dict)
                else None
            )
            adapt = it.get("anime_adaptation") if isinstance(it.get("anime_adaptation"), dict) else None
            row: Dict[str, Any] = {
                "id": it["id"],
                "cqi": round(float(it.get("cqi_rank") or it.get("cqi") or 0), 2),
                "cat": it.get("reading_category"),
                "conf": it.get("confidence_tier"),
                "ref": it.get("ref_score"),
                "drop": it.get("drop_rate"),
                "anime": adapt.get("cqi_rank") if adapt else None,
            }
            if asp_slim:
                row["asp"] = asp_slim
            if it.get("why_loved"):
                row["why"] = str(it["why_loved"])[:140]
            if it.get("why_loved_en"):
                row["why_en"] = str(it["why_loved_en"])[:140]
            if it.get("main_complaint_en"):
                row["mc_en"] = str(it["main_complaint_en"])[:140]
            if it.get("absa_active_models") is not None:
                row["am"] = int(it["absa_active_models"])
            if it.get("absa_disagreement") is not None:
                row["mae"] = round(float(it["absa_disagreement"]), 2)
            if it.get("absa_review_source") == "bangumi_comments":
                row["ars"] = "bgm"
            mr = it.get("mal_reactions")
            if isinstance(mr, dict) and int(mr.get("overall") or 0) > 0:
                bks = mr.get("buckets") or {}
                top_b = max(bks.items(), key=lambda kv: int(kv[1] or 0))[0] if bks else ""
                row["rx"] = {
                    "o": int(mr["overall"]),
                    "n": int(mr.get("reviews_with_rx") or 0),
                    "m": int(mr.get("meme_filtered") or 0),
                    "t": top_b,
                }
            idx_pos = len(lookup_items)
            lookup_items.append(row)
            if it.get("mal_id"):
                by_mal[str(it["mal_id"])] = idx_pos
            for tk in (it.get("en"), it.get("romaji")):
                sl = _mk_slug(str(tk or ""))
                if len(sl) >= 4 and sl not in by_slug:
                    by_slug[sl] = idx_pos
            if it.get("anilist_id"):
                aid_s = str(it["anilist_id"])
                by_al[aid_s] = idx_pos
                md_ent = mdex_cache.get(aid_s)
                if isinstance(md_ent, dict) and md_ent.get("mangadex_id"):
                    by_mdex[str(md_ent["mangadex_id"]).lower()] = idx_pos
            if adapt and adapt.get("mal_id"):
                amid = str(adapt["mal_id"])
                r_cqi = float(it.get("cqi_rank") or it.get("cqi") or 0)
                if amid not in by_anime or r_cqi > float(by_anime[amid]["cqi"]):
                    by_anime[amid] = {
                        "id": it["id"],
                        "en": str(it.get("en") or "")[:60],
                        "cat": it.get("reading_category"),
                        "cqi": round(r_cqi, 2),
                        "d": round(float(it.get("adaptation_delta") or 0.0), 2),
                        "ch": it.get("chapters"),
                        "vol": it.get("volumes"),
                        "st": it.get("status") or "",
                    }
            sr: Dict[str, Any] = {
                "id": it["id"],
                "en": it.get("en"),
                "cat": it.get("reading_category"),
                "c": round(float(it.get("cqi_rank") or it.get("cqi") or 0), 2),
            }
            if it.get("ru") and it.get("ru") != it.get("en"):
                sr["ru"] = it["ru"]
            if it.get("genres"):
                sr["g"] = it["genres"][:3]
            r_search.append(sr)
        anime_map_out = os.path.join(BASE_DIR, "public", "data", "anime_to_reading.json")
        lite_out = os.path.join(BASE_DIR, "public", "data", "reading_lite.json")
        text_out = os.path.join(BASE_DIR, "public", "data", "reading_text.json")
        r_lite: List[Dict[str, Any]] = []
        r_text: Dict[str, Dict[str, str]] = {}
        for it in r_items:
            adapt = it.get("anime_adaptation") if isinstance(it.get("anime_adaptation"), dict) else None
            lite_row: Dict[str, Any] = {
                "id": it["id"],
                "mal_id": it.get("mal_id"),
                "anilist_id": it.get("anilist_id"),
                "en": it.get("en"),
                "romaji": it.get("romaji"),
                "ru": it.get("ru") or "",
                "reading_category": it.get("reading_category"),
                "status": it.get("status"),
                "confidence_tier": it.get("confidence_tier"),
                "cqi_rank": it.get("cqi_rank"),
                "cqi": it.get("cqi"),
                "ref_score": it.get("ref_score"),
                "east_z": it.get("east_z"),
                "west_z": it.get("west_z"),
                "year": it.get("year"),
                "chapters": it.get("chapters"),
                "volumes": it.get("volumes"),
                "popularity": it.get("popularity"),
                "poster": it.get("poster"),
                "genres": (it.get("genres") or [])[:4],
                "tags_top": (it.get("tags_top") or [])[:4],
                "platform_scores": {
                    str(pk): round(float(pv["score"]), 2)
                    for pk, pv in (it.get("platforms") or {}).items()
                    if isinstance(pv, dict) and pv.get("score") is not None
                },
                "drop_rate": it.get("drop_rate"),
                "adaptation_delta": it.get("adaptation_delta"),
            }
            if adapt:
                lite_row["anime_adaptation"] = {
                    "mal_id": adapt.get("mal_id"),
                    "en": adapt.get("en"),
                    "cqi_rank": adapt.get("cqi_rank"),
                    "studio": adapt.get("studio"),
                }
            if it.get("aspects"):
                lite_row["aspects"] = it["aspects"]
            if it.get("absa_review_source") == "bangumi_comments":
                lite_row["ars"] = "bgm"
            if it.get("why_loved") or it.get("why_loved_en"):
                tx: Dict[str, str] = {}
                if it.get("why_loved"):
                    tx["w"] = str(it["why_loved"])
                if it.get("why_loved_en"):
                    tx["we"] = str(it["why_loved_en"])
                r_text[str(it["id"])] = tx
            if it.get("absa_models"):
                lite_row["absa_models"] = it["absa_models"]
            r_lite.append(lite_row)
        with open(lookup_out, "w", encoding="utf-8") as lf:
            json.dump({"v": 2, "items": lookup_items, "mal": by_mal, "anilist": by_al, "mangadex": by_mdex, "by_slug": by_slug, "by_anime": by_anime}, lf, ensure_ascii=False, separators=(",", ":"))
        with open(anime_map_out, "w", encoding="utf-8") as af:
            json.dump(by_anime, af, ensure_ascii=False, separators=(",", ":"))
        with open(search_out, "w", encoding="utf-8") as sf:
            json.dump(r_search, sf, ensure_ascii=False, separators=(",", ":"))
        with open(lite_out, "w", encoding="utf-8") as rlf:
            json.dump(r_lite, rlf, ensure_ascii=False, separators=(",", ":"))
        with open(text_out, "w", encoding="utf-8") as rtf:
            json.dump(r_text, rtf, ensure_ascii=False, separators=(",", ":"))

    print(f"[OK] Generated {anime_count} anime + {reading_count} reading SVG badges in public/badge/ + reading_lookup.json + anime_to_reading.json + reading_lite.json + reading_text.json")


if __name__ == "__main__":
    main()
