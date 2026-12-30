"""
High-ROI backfill for the 41 adapted Reading↔Anime pairs missing active 5D ABSA
and the 5 manga missing why_loved:
1. Fetches AniList GraphQL MANGA reviews for any target missing both AniList & MAL reviews.
2. Runs polite blind 2M ABSA (Qwen + Gemini) on those newly enriched + previously null-axis
   targets (now backed by merged MAL + AniList reviews via build_reading_absa_cache.py).
Zero synthetic text.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
import build_reading_absa_cache as rabsa  # noqa: E402
from build_absa_llm_cache import _load_dotenv, _load_keys, select_balanced_reviews  # noqa: E402

READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
AL_REV_PATH = BASE_DIR / "data" / "reading_reviews_anilist.json"
MAL_REV_GZ = BASE_DIR / "data" / "reading_mal_reviews.json.gz"
CACHE_PATH = BASE_DIR / "data" / "reading_absa_cache.json"
UA = "AnimeTop/1.44 (+https://github.com/ArtemChik103/animetop)"


def _fetch_anilist_manga_reviews(al_ids: List[str], al_revs: Dict[str, Any]) -> int:
    added = 0
    for rid in al_ids:
        if not rid.isdigit() or al_revs.get(rid):
            continue
        query = (
            "query ($id: Int) { Media(id: $id, type: MANGA) { "
            "reviews(sort: [RATING_DESC], perPage: 10) { "
            "nodes { id score summary body(asHtml: false) rating createdAt user { name } } } } }"
        )
        req = urllib.request.Request(
            "https://graphql.anilist.co",
            data=json.dumps({"query": query, "variables": {"id": int(rid)}}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": UA},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                nodes = (json.loads(r.read().decode("utf-8")).get("data", {}).get("Media") or {}).get("reviews", {}).get("nodes") or []
            cleaned = []
            for n in nodes:
                txt = str(n.get("body") or n.get("summary") or "").strip()
                if len(txt) < 40:
                    continue
                sc = n.get("score")
                cleaned.append({
                    "username": str((n.get("user") or {}).get("name") or "AniList User"),
                    "score": round(float(sc) / 10.0, 2) if sc else None,
                    "helpful_count": int(n.get("rating") or 0),
                    "text": txt[:2000],
                    "source": "anilist",
                })
            if cleaned:
                al_revs[rid] = cleaned
                added += 1
                print(f"  + [al manga rev] {rid}: {len(cleaned)} reviews", flush=True)
        except Exception as exc:
            print(f"  [al warn] {rid}: {exc}", flush=True)
        time.sleep(0.8)
    if added:
        import gzip

        gz_p = str(AL_REV_PATH) + ".gz"
        tmp = gz_p + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as gf:
            json.dump(al_revs, gf, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, gz_p)
    return added


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()

    rcat = json.loads(READING_PATH.read_text(encoding="utf-8"))
    by_id = {str(x["id"]): x for x in rcat}
    al_gz = Path(str(AL_REV_PATH) + ".gz")
    if AL_REV_PATH.exists():
        al_revs = json.loads(AL_REV_PATH.read_text(encoding="utf-8"))
    elif al_gz.exists():
        with gzip.open(al_gz, "rt", encoding="utf-8") as gf:
            al_revs = json.load(gf)
    else:
        al_revs = {}
    mal_revs = json.loads(gzip.open(MAL_REV_GZ, "rt", encoding="utf-8").read()) if MAL_REV_GZ.exists() else {}
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}

    targets_41 = [str(x["id"]) for x in rcat if x.get("anime_adaptation") and x.get("absa_active_models") in (0, None)]
    targets_m5 = [str(x["id"]) for x in rcat if not x.get("why_loved") and x.get("reading_category") == "manga"]
    all_targets = list(dict.fromkeys(targets_41 + targets_m5))
    print(f"Reading gap targets: adapted_no_z={len(targets_41)}, manga_no_why={len(targets_m5)}, unique={len(all_targets)}", flush=True)

    # 1. Fetch missing AniList manga reviews
    no_rev_ids = [rid for rid in all_targets if not al_revs.get(rid) and not mal_revs.get(rid)]
    print(f"Querying AniList GraphQL reviews for {len(no_rev_ids)} zero-review targets...", flush=True)
    added_al = _fetch_anilist_manga_reviews(no_rev_ids, al_revs)

    # 2. Build merged review corpus (preferring richer MAL + AniList set) for targets with reviews
    re_absa_ids = []
    merged_revs: Dict[str, List[Dict[str, Any]]] = {}
    for rid in all_targets:
        a_l = al_revs.get(rid) or []
        m_l = mal_revs.get(rid) or []
        comb = (m_l + a_l[:3]) if len(m_l) >= len(a_l) else (a_l + m_l[:3])
        if comb:
            merged_revs[rid] = comb
            re_absa_ids.append(rid)

    print(f"Added AniList reviews for {added_al} titles; running blind 2M ABSA on {len(re_absa_ids)} titles with prose...", flush=True)
    if not re_absa_ids:
        return

    url, model, q_keys = _load_keys()
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    def _prompt(batch: List[str]) -> str:
        parts = []
        for rid in batch:
            it = by_id[rid]
            revs_txt = "\n---\n".join(select_balanced_reviews(merged_revs[rid], max_chars=520)[:6])[:2100]
            parts.append(f"=== ID: {rid} | Title: {it.get('en')} | Category: {it.get('reading_category')} | Genres: {', '.join(it.get('genres') or [])} ===\n{revs_txt}")
        return "\n\n".join(parts)

    ok_q = ok_g = 0
    q_todo = [rid for rid in re_absa_ids if not any(v is not None for v in ((cache.get(rid) or {}).get("qwen") or {}).values())]
    g_todo = [rid for rid in re_absa_ids if not any(v is not None for v in ((cache.get(rid) or {}).get("gemini") or {}).values())]
    print(f"Pending non-null ABSA: qwen={len(q_todo)}, gemini={len(g_todo)}", flush=True)
    if q_keys and q_todo:
        for i in range(0, len(q_todo), 2):
            batch = q_todo[i : i + 2]
            try:
                res = rabsa._call_openai_batch(url, model, q_keys[(i // 2) % len(q_keys)], _prompt(batch), batch_len=len(batch))
                for rid in batch:
                    if rid in res and isinstance(res[rid], dict):
                        ent = dict(cache.get(rid) or {})
                        asp = rabsa._clean_asp(res[rid].get("aspects"))
                        if any(v is not None for v in asp.values()):
                            ent["qwen"] = asp
                            ent["why_loved"] = str(res[rid].get("why_loved") or ent.get("why_loved") or "").strip()[:220]
                            ent["main_complaint"] = str(res[rid].get("main_complaint") or ent.get("main_complaint") or "").strip()[:220]
                            ent["why_loved_en"] = str(res[rid].get("why_loved_en") or ent.get("why_loved_en") or "").strip()[:220]
                            ent["models"] = sorted(set(ent.get("models") or []) | {"qwen"})
                            cache[rid] = ent
                            ok_q += 1
            except Exception as exc:
                print(f"  [qwen warn] batch {i//2+1}: {exc}", flush=True)
            time.sleep(2.5)
    if gem_key and g_todo:
        for i in range(0, len(g_todo), 8):
            batch = g_todo[i : i + 8]
            try:
                res = rabsa._call_gemini_batch(gem_key, _prompt(batch))
                for rid in batch:
                    if rid in res and isinstance(res[rid], dict):
                        ent = dict(cache.get(rid) or {})
                        asp = rabsa._clean_asp(res[rid].get("aspects"))
                        if any(v is not None for v in asp.values()):
                            ent["gemini"] = asp
                            ent["why_loved"] = str(res[rid].get("why_loved") or ent.get("why_loved") or "").strip()[:220]
                            ent["main_complaint"] = str(res[rid].get("main_complaint") or ent.get("main_complaint") or "").strip()[:220]
                            ent["why_loved_en"] = str(res[rid].get("why_loved_en") or ent.get("why_loved_en") or "").strip()[:220]
                            ent["models"] = sorted(set(ent.get("models") or []) | {"gemini"})
                            cache[rid] = ent
                            ok_g += 1
            except Exception as exc:
                print(f"  [gemini warn] batch {i//8+1}: {exc}", flush=True)
            time.sleep(1.0)

    # Recompute blended aspects for touched entries
    for rid in re_absa_ids:
        ent = cache.get(rid)
        if not isinstance(ent, dict):
            continue
        asp_out = {}
        for ax in rabsa.AXES:
            vals = [float(ent[m][ax]) for m in ("qwen", "gemini") if m in ent and isinstance(ent[m], dict) and ent[m].get(ax) is not None]
            asp_out[ax] = round(sum(vals) / len(vals), 2) if vals else None
        ent["aspects"] = asp_out
        ent["ref_score_omitted"] = True

    tmp = str(CACHE_PATH) + ".tmp"
    Path(tmp).write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, CACHE_PATH)
    print(f"[OK] Reading pairs ABSA recovery: qwen=+{ok_q}, gemini=+{ok_g} (total cached={len(cache)})", flush=True)


if __name__ == "__main__":
    main()
