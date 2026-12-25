"""
Read-only live checkpoint collector for Winter 2027 (starts 2027-01-15).
Loads frozen data/winter_2027_predictions_t0.json and v2_t0 (NEVER modifies them!),
queries AniList GraphQL (Page batch by id_in) and Shikimori (/api/animes?ids=...),
writes data/winter_2027_live_snapshot.json, and prints head-to-head correlation preview.

Use --dry-run to test connectivity and schema without writing snapshot files.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from evaluate_winter_2027_predictions import _kendall_tau, _spearman  # noqa: E402

T0_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json")
V2_T0_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_v2_t0.json")
SNAPSHOT_PATH = os.path.join(BASE_DIR, "data", "winter_2027_live_snapshot.json")
UA = "AnimeTop/1.24 (+https://github.com/ArtemChik103/animetop)"

AL_QUERY = """
query ($ids: [Int]) {
  Page(page: 1, perPage: 50) {
    media(id_in: $ids, type: ANIME) {
      id
      idMal
      status
      averageScore
      meanScore
      popularity
      favourites
      episodes
      nextAiringEpisode { episode }
    }
  }
}
"""


def _fetch_anilist(al_ids: List[int]) -> Dict[int, Dict[str, Any]]:
    if not al_ids:
        return {}
    payload = json.dumps({"query": AL_QUERY, "variables": {"ids": al_ids}}).encode("utf-8")
    req = urllib.request.Request(
        "https://graphql.anilist.co",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        rows = (((json.loads(r.read().decode("utf-8")).get("data") or {}).get("Page") or {}).get("media")) or []
    return {int(m["id"]): m for m in rows if m.get("id")}


def _fetch_shikimori(mal_ids: List[int]) -> Dict[int, Dict[str, Any]]:
    if not mal_ids:
        return {}
    ids_csv = ",".join(str(x) for x in mal_ids[:50])
    req = urllib.request.Request(
        f"https://shikimori.one/api/animes?ids={ids_csv}&limit=50",
        headers={"Accept": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        rows = json.loads(r.read().decode("utf-8"))
    return {int(x["id"]): x for x in rows if isinstance(x, dict) and x.get("id")} if isinstance(rows, list) else {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Query APIs and print preview without writing snapshot")
    ap.add_argument("--out", default=SNAPSHOT_PATH)
    args = ap.parse_args()

    t0 = json.load(open(T0_PATH, encoding="utf-8"))
    v2 = json.load(open(V2_T0_PATH, encoding="utf-8"))
    t0_items: List[Dict[str, Any]] = t0.get("items") or []
    v2_by_al = {int(x["anilist_id"]): x for x in (v2.get("items") or []) if x.get("anilist_id")}

    al_ids = [int(x["anilist_id"]) for x in t0_items if x.get("anilist_id")]
    mal_ids = [int(x["mal_id"]) for x in t0_items if x.get("mal_id")]

    al_map: Dict[int, Dict[str, Any]] = {}
    sh_map: Dict[int, Dict[str, Any]] = {}
    try:
        al_map = _fetch_anilist(al_ids)
    except Exception as exc:
        print(f"[WARN] AniList fetch failed: {exc}", file=sys.stderr)
    try:
        sh_map = _fetch_shikimori(mal_ids)
    except Exception as exc:
        print(f"[WARN] Shikimori fetch failed: {exc}", file=sys.stderr)

    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows: List[Dict[str, Any]] = []
    t0_p: List[float] = []
    v2_p: List[float] = []
    live_y: List[float] = []
    for it in t0_items:
        aid = int(it["anilist_id"])
        mid = int(it["mal_id"]) if it.get("mal_id") else 0
        al_r = al_map.get(aid) or {}
        sh_r = sh_map.get(mid) or {}
        al_sc = round(float(al_r["averageScore"]) / 10.0, 2) if al_r.get("averageScore") else None
        sh_sc = round(float(sh_r["score"]), 2) if sh_r.get("score") and float(sh_r["score"]) > 0 else None
        live_vals = [v for v in (al_sc, sh_sc) if v is not None]
        live_avg = round(sum(live_vals) / len(live_vals), 3) if live_vals else None
        v2_row = v2_by_al.get(aid) or {}
        rows.append({
            "anilist_id": aid,
            "mal_id": mid or None,
            "en": it.get("en"),
            "status": al_r.get("status") or sh_r.get("status") or "UNKNOWN",
            "t0_expectation": it.get("expectation_index"),
            "v2_expectation": v2_row.get("v2_expectation") or v2_row.get("expectation_v2"),
            "anilist_score": al_sc,
            "mal_score_shiki": sh_sc,
            "live_consensus": live_avg,
            "anilist_popularity": al_r.get("popularity"),
            "next_episode": (al_r.get("nextAiringEpisode") or {}).get("episode"),
        })
        if live_avg is not None and it.get("expectation_index") is not None:
            v2_val = v2_row.get("v2_expectation") or v2_row.get("expectation_v2")
            if v2_val is not None:
                t0_p.append(float(it["expectation_index"]))
                v2_p.append(float(v2_val))
                live_y.append(live_avg)

    statuses: Dict[str, int] = {}
    for r in rows:
        st = str(r["status"])
        statuses[st] = statuses.get(st, 0) + 1

    snapshot = {
        "captured_at": now_iso,
        "season": "winter_2027",
        "t0_sha256": t0.get("sha256"),
        "v2_t0_sha256": v2.get("sha256"),
        "tracked_titles": len(rows),
        "rated_titles": len(live_y),
        "statuses": statuses,
        "preview_metrics": (
            {
                "t0_spearman": _spearman(t0_p, live_y),
                "t0_kendall": _kendall_tau(t0_p, live_y),
                "v2_spearman": _spearman(v2_p, live_y),
                "v2_kendall": _kendall_tau(v2_p, live_y),
            }
            if len(live_y) >= 5
            else None
        ),
        "items": rows,
    }
    print(
        f"[OK] Winter 2027 live check ({now_iso}): tracked={len(rows)}, rated={len(live_y)}, "
        f"anilist={len(al_map)}, shiki={len(sh_map)}, statuses={statuses}"
    )
    if snapshot["preview_metrics"]:
        print("  Preview metrics:", snapshot["preview_metrics"])
    if args.dry_run:
        print("  [DRY-RUN] Snapshot not written; frozen t0/v2_t0 untouched.")
        return
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    os.replace(tmp, args.out)
    print(f"  Saved -> {args.out}")


if __name__ == "__main__":
    main()
