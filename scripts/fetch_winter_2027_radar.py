"""
Fetch Winter 2027 upcoming anime slate from live AniList GraphQL (read-only, polite single batch)
and cross-reference directors, composers, writers, studios, and prequels against AnimeTop caches
to build a transparent Pre-Season Hype & Staff Track-Record Radar (public/data/winter_2027_radar.json).
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
STAFF_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "winter_2027_radar.json")

GRAPHQL_URL = "https://graphql.anilist.co"
QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    media(season: WINTER, seasonYear: 2027, type: ANIME, sort: POPULARITY_DESC, isAdult: false) {
      id
      idMal
      format
      status
      episodes
      popularity
      meanScore
      genres
      title { romaji english native }
      coverImage { large }
      studios(isMain: true) { nodes { name } }
      staff(sort: RELEVANCE, perPage: 12) {
        edges {
          role
          node { name { full } }
        }
      }
      relations {
        edges {
          relationType
          node { id idMal popularity meanScore title { english romaji } }
        }
      }
    }
  }
}
"""


def _fetch_winter_2027(limit: int = 36) -> List[Dict[str, Any]]:
    payload = json.dumps({"query": QUERY, "variables": {"page": 1, "perPage": limit}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "AnimeTop/1.7 (+https://github.com/ArtemChik103/animetop)",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        body = json.loads(r.read().decode("utf-8"))
    return (((body.get("data") or {}).get("Page") or {}).get("media")) or []


def main() -> None:
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
    staff_cache = json.load(open(STAFF_PATH, encoding="utf-8")) if os.path.exists(STAFF_PATH) else {}

    # Index historical studio and creator averages from verified catalog
    studio_scores: Dict[str, List[float]] = {}
    creator_scores: Dict[str, List[float]] = {}
    by_mal: Dict[str, Dict[str, Any]] = {}
    by_al: Dict[str, Dict[str, Any]] = {}

    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        aid = str(it.get("id") or "")
        sc = float(it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi") or 0.0)
        if mid:
            by_mal[mid] = it
        if aid:
            by_al[aid] = it
        st = str(it.get("studio") or "").strip()
        if st and st != "Unknown" and sc > 0:
            studio_scores.setdefault(st.lower(), []).append(sc)
        sr = staff_cache.get(mid) or staff_cache.get(aid) or {}
        for rk in ("directors", "composers", "writers"):
            for nm in sr.get(rk) or []:
                creator_scores.setdefault(nm.lower(), []).append(sc)

    media_list = _fetch_winter_2027(40)
    rows: List[Dict[str, Any]] = []
    for m in media_list:
        title = (m.get("title") or {}).get("english") or (m.get("title") or {}).get("romaji") or str(m.get("id"))
        studio_nodes = (m.get("studios") or {}).get("nodes") or []
        studio = studio_nodes[0]["name"] if studio_nodes else "Unknown"
        st_hist = studio_scores.get(studio.lower(), [])
        studio_avg = round(sum(st_hist) / len(st_hist), 2) if st_hist else None

        directors: List[str] = []
        composers: List[str] = []
        writers: List[str] = []
        matched_creators: List[Dict[str, Any]] = []
        seen_c: set[str] = set()
        for edge in ((m.get("staff") or {}).get("edges") or []):
            role = str(edge.get("role") or "").lower()
            nm = str(((edge.get("node") or {}).get("name") or {}).get("full") or "").strip()
            if not nm:
                continue
            if "director" in role and "animation" not in role and "art" not in role and "sound" not in role and "photography" not in role:
                if nm not in directors:
                    directors.append(nm)
            elif "music" in role:
                if nm not in composers:
                    composers.append(nm)
            elif "series composition" in role or "script" in role:
                if nm not in writers:
                    writers.append(nm)
            key = nm.lower()
            if key in creator_scores and key not in seen_c:
                seen_c.add(key)
                hist = creator_scores[key]
                matched_creators.append({"name": nm, "avg_cqi": round(sum(hist) / len(hist), 2), "works": len(hist)})

        prequel_match = None
        for edge in ((m.get("relations") or {}).get("edges") or []):
            if edge.get("relationType") in ("PREQUEL", "PARENT"):
                node = edge.get("node") or {}
                hit = by_mal.get(str(node.get("idMal") or "")) or by_al.get(str(node.get("id") or ""))
                if hit:
                    prequel_match = {
                        "mal_id": str(hit.get("mal_id") or hit.get("id")),
                        "en": str(hit.get("en") or ""),
                        "cqi_rank": round(float(hit["cqi_rank"]) if hit.get("cqi_rank") is not None else float(hit.get("cqi") or 0.0), 2),
                    }
                    break

        # Transparent expectation index (strictly a pre-season signal, NOT an Honest CQI rating)
        signals: List[float] = []
        weights: List[float] = []
        if prequel_match and float(str(prequel_match["cqi_rank"])) > 0:
            signals.append(float(str(prequel_match["cqi_rank"])))
            weights.append(0.45)
        if matched_creators:
            top_c = sorted(matched_creators, key=lambda x: (-x["works"], -x["avg_cqi"]))[:3]
            c_avg = sum(x["avg_cqi"] for x in top_c) / len(top_c)
            signals.append(c_avg)
            weights.append(0.35)
        if studio_avg is not None:
            signals.append(studio_avg)
            weights.append(0.20)
        expect_score = round(sum(s * w for s, w in zip(signals, weights, strict=True)) / sum(weights), 2) if weights else None

        risk_tag = "unknown"
        if prequel_match:
            risk_tag = "sequel_safe" if float(str(prequel_match["cqi_rank"])) >= 8.0 else "sequel_watch"
        elif expect_score is not None and expect_score >= 8.1:
            risk_tag = "pedigree_high"
        elif expect_score is not None and expect_score >= 7.6:
            risk_tag = "pedigree_solid"
        elif int(m.get("popularity") or 0) >= 35000:
            risk_tag = "hype_unproven"

        rows.append(
            {
                "anilist_id": m.get("id"),
                "mal_id": m.get("idMal"),
                "en": title,
                "format": m.get("format") or "TV",
                "episodes": m.get("episodes"),
                "popularity": int(m.get("popularity") or 0),
                "genres": (m.get("genres") or [])[:4],
                "studio": studio,
                "studio_avg_cqi": studio_avg,
                "studio_works": len(st_hist),
                "cover_url": ((m.get("coverImage") or {}).get("large") or ""),
                "directors": directors[:2],
                "composers": composers[:2],
                "writers": writers[:2],
                "matched_creators": sorted(matched_creators, key=lambda x: -x["avg_cqi"])[:3],
                "prequel": prequel_match,
                "expectation_index": expect_score,
                "risk_tag": risk_tag,
            }
        )

    rows.sort(key=lambda r: (r["expectation_index"] is not None, r["expectation_index"] or 0.0, r["popularity"]), reverse=True)
    payload = {
        "season": "WINTER 2027",
        "fetched_at": time.strftime("%Y-%m-%d"),
        "source": "AniList GraphQL (popularity top-40) cross-referenced with AnimeTop verified staff/studio/prequel caches",
        "note": "Pre-season expectation index is NOT an Honest CQI score — it summarizes historical pedigree only.",
        "items": rows,
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Saved {OUT_PATH} ({len(rows)} titles, with pedigree={sum(1 for r in rows if r['expectation_index'] is not None)})")


if __name__ == "__main__":
    main()
