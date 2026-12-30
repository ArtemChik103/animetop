"""
Fetch Fall 2027 upcoming anime slate from live AniList GraphQL (read-only, single polite batch)
and cross-reference studios, directors, composers, writers, and prequels against AnimeTop caches.
Writes public/data/fall_2027_radar.json.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
STAFF_PATH = os.path.join(BASE_DIR, "data", "anilist_staff_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "fall_2027_radar.json")

GRAPHQL_URL = "https://graphql.anilist.co"
QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    media(season: FALL, seasonYear: 2027, type: ANIME, sort: POPULARITY_DESC, isAdult: false) {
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


def _fetch_fall_2027(limit: int = 50, pages: int = 2) -> List[Dict[str, Any]]:
    import time
    out: List[Dict[str, Any]] = []
    seen: set[int] = set()
    for pg in range(1, pages + 1):
        payload = json.dumps({"query": QUERY, "variables": {"page": pg, "perPage": limit}}).encode("utf-8")
        req = urllib.request.Request(
            GRAPHQL_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AnimeTop/1.61 (+https://github.com/ArtemChik103/animetop)",
            },
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            body = json.loads(r.read().decode("utf-8"))
        rows = (((body.get("data") or {}).get("Page") or {}).get("media")) or []
        if not rows:
            break
        for m in rows:
            mid = m.get("id")
            if isinstance(mid, int) and mid not in seen:
                seen.add(mid)
                out.append(m)
        if len(rows) < limit:
            break
        time.sleep(0.8)
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
    staff_cache = json.load(open(STAFF_PATH, encoding="utf-8")) if os.path.exists(STAFF_PATH) else {}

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

    media_list = _fetch_fall_2027(40)
    rows: List[Dict[str, Any]] = []
    for m in media_list:
        title = (m.get("title") or {}).get("english") or (m.get("title") or {}).get("romaji") or str(m.get("id"))
        st_nodes = (m.get("studios") or {}).get("nodes") or []
        studio = str(st_nodes[0]["name"]).strip() if st_nodes and st_nodes[0].get("name") else "Unknown"
        st_hist = studio_scores.get(studio.lower()) or []
        st_avg = round(sum(st_hist) / len(st_hist), 2) if st_hist else None

        staff_hits: List[Dict[str, Any]] = []
        seen_names: set[str] = set()
        for ed in ((m.get("staff") or {}).get("edges")) or []:
            nm = ((ed.get("node") or {}).get("name") or {}).get("full") or ""
            role = str(ed.get("role") or "")
            if not nm or nm.lower() in seen_names:
                continue
            if not any(k in role.lower() for k in ("director", "music", "composer", "series composition", "original creator", "script")):
                continue
            seen_names.add(nm.lower())
            ch = creator_scores.get(nm.lower()) or []
            if ch:
                staff_hits.append({"name": nm, "role": role, "works": len(ch), "avg_cqi": round(sum(ch) / len(ch), 2)})

        prequel = None
        for ed in ((m.get("relations") or {}).get("edges")) or []:
            if ed.get("relationType") not in ("PREQUEL", "PARENT"):
                continue
            nd = ed.get("node") or {}
            p_it = by_mal.get(str(nd.get("idMal") or "")) or by_al.get(str(nd.get("id") or ""))
            if p_it:
                prequel = {
                    "en": p_it.get("en"),
                    "mal_id": p_it.get("mal_id") or p_it.get("id"),
                    "cqi_rank": p_it.get("cqi_rank") or p_it.get("cqi"),
                    "mal_score": p_it.get("mal_score"),
                }
                break

        signals: List[tuple[float, float]] = []
        if st_avg is not None:
            signals.append((st_avg, min(2.0, len(st_hist) / 5.0)))
        if staff_hits:
            s_mean = sum(h["avg_cqi"] for h in staff_hits) / len(staff_hits)
            signals.append((s_mean, min(2.0, len(staff_hits) * 0.8)))
        if prequel and prequel.get("cqi_rank"):
            signals.append((float(prequel["cqi_rank"]) - 0.12, 1.8))
        prior = 7.45
        w_sum = sum(w for _, w in signals)
        exp = round((sum(v * w for v, w in signals) + 2.5 * prior) / (w_sum + 2.5), 2)

        rows.append({
            "anilist_id": m.get("id"),
            "mal_id": m.get("idMal"),
            "en": title,
            "jp": (m.get("title") or {}).get("native") or "",
            "format": m.get("format") or "TV",
            "episodes": m.get("episodes"),
            "popularity": int(m.get("popularity") or 0),
            "genres": list(m.get("genres") or [])[:4],
            "studio": studio,
            "studio_works": len(st_hist),
            "studio_avg_cqi": st_avg,
            "staff_hits": sorted(staff_hits, key=lambda x: -x["avg_cqi"])[:3],
            "prequel": prequel,
            "eb_expectation": exp,
            "cover": (m.get("coverImage") or {}).get("large") or "",
        })

    rows.sort(key=lambda r: (-r["eb_expectation"], -r["popularity"]))
    payload = {
        "season": "FALL",
        "year": 2027,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "AniList GraphQL (read-only)",
        "count": len(rows),
        "items": rows,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Fall 2027 Radar: {len(rows)} titles -> {OUT_PATH} (Top 1: {rows[0]['en'] if rows else 'none'})")


if __name__ == "__main__":
    main()
