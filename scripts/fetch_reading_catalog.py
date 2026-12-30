"""
Polite multi-platform fetcher & builder for Honest CQI — Reading Edition:
  - Manga (JP)
  - Light Novels (JP)
  - Manhwa (KR)
  - Manhua (CN)
  - Web Novels (JP / KR / CN web-novel origins)

Sources (strictly real observed ratings, zero synthetic values):
  1. AniList GraphQL (type: MANGA) — scores, popularity, status, statusDistribution,
     chapters/volumes, tags, relations (links straight to anime adaptations in catalog_index.json!), covers.
  2. Shikimori Manga API (batched ?ids=...) — real MAL/Shikimori scores, Russian titles.
  3. MangaDex API — real community Bayesian rating & follows (best-effort, polite rate limit).
  4. Bangumi API (type=1 books/manga/novels) — real Eastern scores & votes (best-effort, polite).

Writes:
  - data/reading_catalog.json
  - public/data/reading_catalog.json
  - public/data/reading_manifest.json
  - public/posters_reading/<anilist_id>.jpg
"""

from __future__ import annotations

import argparse
import difflib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.reading_cqi import READING_CATEGORIES, score_reading_catalog  # noqa: E402

ANIME_CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
POSTERS_DIR = os.path.join(BASE_DIR, "public", "posters_reading")
OUT_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
OUT_PUB_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
OUT_MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "reading_manifest.json")
RAW_CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")

UA = "AnimeTop/1.17 (+https://github.com/ArtemChik103/animetop)"
_CYR_RE = re.compile(r"[а-яА-ЯёЁ]")

AL_QUERY = """
query($page: Int, $perPage: Int, $country: CountryCode, $format: MediaFormat, $formatIn: [MediaFormat], $source: MediaSource, $startBefore: FuzzyDateInt) {
  Page(page: $page, perPage: $perPage) {
    media(type: MANGA, countryOfOrigin: $country, format: $format, format_in: $formatIn, source: $source, startDate_lesser: $startBefore, sort: SCORE_DESC, popularity_greater: 1500) {
      id
      idMal
      title { english romaji native }
      format
      countryOfOrigin
      source
      status
      chapters
      volumes
      averageScore
      meanScore
      popularity
      favourites
      startDate { year }
      genres
      tags { name rank isMediaSpoiler }
      coverImage { large extraLarge }
      stats {
        statusDistribution { status amount }
      }
      relations {
        edges {
          relationType
          node { id idMal type title { english romaji } }
        }
      }
    }
  }
}
"""


def _http_json(url: str, data: Optional[bytes] = None, headers: Optional[Dict[str, str]] = None, timeout: int = 22) -> Any:
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_anilist_slice(label: str, variables: Dict[str, Any], target: int) -> List[Dict[str, Any]]:
    collected: List[Dict[str, Any]] = []
    page = 1
    while len(collected) < target and page <= 4:
        vars_p = dict(variables, page=page, perPage=50)
        payload = json.dumps({"query": AL_QUERY, "variables": vars_p}).encode("utf-8")
        res = None
        for attempt in range(4):
            try:
                res = _http_json("https://graphql.anilist.co", data=payload, headers={"Content-Type": "application/json"}, timeout=25)
                break
            except Exception as exc:
                if attempt >= 3:
                    print(f"  [WARN] AniList {label} p{page} failed: {exc}")
                else:
                    time.sleep(2.5 * (attempt + 1))
        if not isinstance(res, dict):
            break
        media = (((res.get("data") or {}).get("Page")) or {}).get("media") or []
        if not media:
            break
        collected.extend(media)
        print(f"  AniList {label} p{page}: +{len(media)} (total {len(collected)})", flush=True)
        if len(media) < 50:
            break
        page += 1
        time.sleep(0.9)
    return collected[:target]


def _fetch_shikimori_batch(mal_ids: List[str], endpoint: str = "mangas") -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    unique_ids = sorted({m for m in mal_ids if m.isdigit()})
    batch_size = 45
    for i in range(0, len(unique_ids), batch_size):
        chunk = unique_ids[i : i + batch_size]
        url = f"https://shikimori.one/api/{endpoint}?ids={','.join(chunk)}&limit=50"
        for attempt in range(2):
            try:
                rows = _http_json(url, timeout=22)
                if isinstance(rows, list):
                    for r in rows:
                        mid = str(r.get("id") or "")
                        if mid.isdigit():
                            out[mid] = {
                                "score": float(r.get("score") or 0),
                                "russian": str(r.get("russian") or "").strip(),
                                "japanese": str((r.get("japanese") or [""])[0] if isinstance(r.get("japanese"), list) else "").strip(),
                                "kind": str(r.get("kind") or ""),
                                "status": str(r.get("status") or ""),
                                "volumes": int(r.get("volumes") or 0),
                                "chapters": int(r.get("chapters") or 0),
                            }
                break
            except urllib.error.HTTPError as he:
                if he.code in (403, 429):
                    print(f"  [WARN] Shikimori /{endpoint} HTTP {he.code} — stopping politely.")
                    return out
                if attempt == 1:
                    print(f"  [WARN] Shikimori /{endpoint} batch {i} HTTP {he.code}")
            except Exception as exc:
                if attempt == 1:
                    print(f"  [WARN] Shikimori /{endpoint} batch {i}: {exc}")
                time.sleep(1.2)
        if i + batch_size < len(unique_ids):
            time.sleep(0.8)
    print(f"  Shikimori /{endpoint} enriched: {len(out)}/{len(unique_ids)} MAL IDs")
    return out


def _fetch_mangadex_one(item: Dict[str, Any]) -> tuple[str, Optional[Dict[str, Any]]]:
    aid = str(item["id"])
    title = str(item.get("en") or item.get("romaji") or "").strip()
    if not title:
        return aid, None
    lang_map = {"JP": "ja", "KR": "ko", "CN": "zh", "TW": "zh-hk"}
    orig_lang = lang_map.get(str(item.get("country") or "JP").upper(), "")
    q = urllib.parse.urlencode({"title": title, "limit": 5})
    if orig_lang:
        q += f"&originalLanguage[]={urllib.parse.quote(orig_lang)}"
    try:
        res = _http_json(f"https://api.mangadex.org/manga?{q}", timeout=18)
        data = res.get("data") or []
        if not data:
            return aid, None
        norm_t = re.sub(r"[^a-z0-9]", "", title.lower())
        chosen = None
        for cand in data:
            attrs = cand.get("attributes") or {}
            titles = list((attrs.get("title") or {}).values())
            for alt in attrs.get("altTitles") or []:
                if isinstance(alt, dict):
                    titles.extend(alt.values())
            if any(re.sub(r"[^a-z0-9]", "", str(tv).lower()) == norm_t for tv in titles):
                chosen = cand["id"]
                break
        if not chosen:
            return aid, None
        st = _http_json(f"https://api.mangadex.org/statistics/manga/{chosen}", timeout=18)
        stat = ((st.get("statistics") or {}).get(chosen)) or {}
        rt = stat.get("rating") or {}
        bay = float(rt.get("bayesian") or rt.get("average") or 0)
        follows = int(stat.get("follows") or 0)
        if bay > 0:
            return aid, {"score": round(bay, 2), "votes": follows, "mangadex_id": chosen}
    except Exception:
        return aid, None
    return aid, None


def _fetch_bangumi_one(item: Dict[str, Any]) -> tuple[str, Optional[Dict[str, Any]]]:
    aid = str(item["id"])
    kw = str(item.get("native") or item.get("en") or item.get("romaji") or "").strip()
    if not kw:
        return aid, None
    payload = json.dumps({"keyword": kw, "filter": {"type": [1]}}).encode("utf-8")
    try:
        res = _http_json("https://api.bgm.tv/v0/search/subjects", data=payload, headers={"Content-Type": "application/json"}, timeout=20)
        rows = res.get("data") or []
        if not rows:
            return aid, None

        def _nk(s: str) -> str:
            return re.sub(r"[\s:：・\-—–_!！?？~～()（）\[\]「」『』.,]+", "", str(s or "").lower())

        norm_kw = _nk(kw)
        if len(norm_kw) < 2:
            return aid, None
        best = None
        for r in rows[:5]:
            nm_n = _nk(str(r.get("name") or ""))
            ncn_n = _nk(str(r.get("name_cn") or ""))
            if norm_kw == nm_n or (ncn_n and norm_kw == ncn_n):
                best = r
                break
        if not best:
            # Strict similarity guard: prevent sequel/spin-off collisions from weak char-set overlap
            best_score = 0.0
            for r in rows[:5]:
                nm_n = _nk(str(r.get("name") or ""))
                ncn_n = _nk(str(r.get("name_cn") or ""))
                ratio = max(
                    difflib.SequenceMatcher(None, norm_kw, nm_n).ratio() if nm_n else 0.0,
                    difflib.SequenceMatcher(None, norm_kw, ncn_n).ratio() if ncn_n else 0.0,
                )
                if ratio > best_score:
                    best_score = ratio
                    best = r
            if best_score < 0.90:
                return aid, None
        rating = best.get("rating") or {}
        sc = float(rating.get("score") or 0)
        votes = int(rating.get("total") or 0)
        if sc > 0 and votes >= 20:
            return aid, {"score": round(sc, 2), "votes": votes, "bgm_id": best.get("id")}
    except Exception:
        return aid, None
    return aid, None


def _dl_cover(aid: str, url: str) -> bool:
    if not url:
        return False
    out = os.path.join(POSTERS_DIR, f"{aid}.jpg")
    if os.path.exists(out) and os.path.getsize(out) > 1500:
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=20).read()
        Image.open(io.BytesIO(raw)).convert("RGB").save(out, "JPEG", quality=88, optimize=True)
        return os.path.exists(out) and os.path.getsize(out) > 1500
    except Exception:
        return False


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mangadex-limit", type=int, default=120)
    parser.add_argument("--bangumi-limit", type=int, default=100)
    parser.add_argument("--retry-bangumi-misses", action="store_true")
    parser.add_argument("--skip-anilist", action="store_true", help="Reuse cached AniList records, still refresh Shikimori/MangaDex/Bangumi")
    parser.add_argument("--only-slice", default="", help="Fetch only a single AniList slice (e.g. classic_1990s_manga) and merge into cache")
    parser.add_argument("--skip-external", action="store_true", help="Reuse cached raw data and only re-score")
    args = parser.parse_args()

    os.makedirs(POSTERS_DIR, exist_ok=True)
    anime_cat = json.load(open(ANIME_CATALOG_PATH, encoding="utf-8")) if os.path.exists(ANIME_CATALOG_PATH) else []
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime_cat}

    raw_cache: Dict[str, Any] = {}
    if os.path.exists(RAW_CACHE_PATH):
        try:
            raw_cache = json.load(open(RAW_CACHE_PATH, encoding="utf-8"))
        except Exception:
            raw_cache = {}

    if not args.skip_external and not args.skip_anilist or not raw_cache.get("anilist"):
        slices: List[tuple[str, Dict[str, Any], int]] = [
            ("manga_jp", {"country": "JP", "formatIn": ["MANGA", "ONE_SHOT"]}, 220),
            ("classic_manga_jp", {"country": "JP", "formatIn": ["MANGA", "ONE_SHOT"], "startBefore": 20060101}, 200),
            ("classic_1990s_manga", {"country": "JP", "formatIn": ["MANGA", "ONE_SHOT"], "startBefore": 20000101}, 120),
            ("light_novel_jp", {"country": "JP", "format": "NOVEL"}, 200),
            ("manhwa_kr", {"country": "KR"}, 200),
            ("manhua_cn", {"country": "CN"}, 200),
            ("web_novel", {"format": "NOVEL", "source": "WEB_NOVEL"}, 200),
        ]
        only_sl = str(args.only_slice or "").strip()
        if only_sl:
            slices = [s for s in slices if s[0] == only_sl]
            if not slices:
                print(f"[WARN] Unknown --only-slice={only_sl}")
        by_id: Dict[str, Dict[str, Any]] = dict(raw_cache.get("anilist") or {})
        for label, vars_d, tgt in slices:
            for m in _fetch_anilist_slice(label, vars_d, tgt):
                mid_al = str(m.get("id") or "")
                if mid_al and mid_al not in by_id:
                    by_id[mid_al] = m
            # Persist incrementally after each slice so a transient SSL timeout never discards work
            raw_cache["anilist"] = by_id
            with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
                json.dump(raw_cache, f, ensure_ascii=False)
            os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    if not args.skip_external:
        by_id_cur = raw_cache.get("anilist") or {}
        shiki = dict(raw_cache.get("shikimori") or {})
        manga_mal_ids = [str(m["idMal"]) for m in by_id_cur.values() if m.get("idMal") and str(m.get("format") or "").upper() != "NOVEL" and str(m["idMal"]) not in shiki]
        ranobe_mal_ids = [str(m["idMal"]) for m in by_id_cur.values() if m.get("idMal") and str(m.get("format") or "").upper() == "NOVEL" and str(m["idMal"]) not in shiki]
        if manga_mal_ids:
            shiki.update(_fetch_shikimori_batch(manga_mal_ids, endpoint="mangas"))
        if ranobe_mal_ids:
            # Light novels live under /api/ranobe on Shikimori, NOT /api/mangas!
            shiki.update(_fetch_shikimori_batch(ranobe_mal_ids, endpoint="ranobe"))
        raw_cache["shikimori"] = shiki

        with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
            json.dump(raw_cache, f, ensure_ascii=False)
        os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    by_id = raw_cache.get("anilist") or {}
    shiki_map = raw_cache.get("shikimori") or {}
    md_cache = dict(raw_cache.get("mangadex") or {})
    bgm_cache = dict(raw_cache.get("bangumi") or {})

    # Normalize records
    normalized: List[Dict[str, Any]] = []
    for aid, m in by_id.items():
        avg_sc = float(m.get("averageScore") or m.get("meanScore") or 0) / 10.0
        if avg_sc <= 0:
            continue
        t_obj = m.get("title") or {}
        en = str(t_obj.get("english") or t_obj.get("romaji") or t_obj.get("native") or "").strip()
        romaji = str(t_obj.get("romaji") or en).strip()
        native = str(t_obj.get("native") or "").strip()
        mal_id = str(m.get("idMal")) if m.get("idMal") else None
        sh = shiki_map.get(mal_id) if mal_id else None
        ru = sh["russian"] if (sh and _CYR_RE.search(sh.get("russian") or "")) else ""

        tags_top = [
            str(t["name"])
            for t in sorted((m.get("tags") or []), key=lambda x: -int(x.get("rank") or 0))
            if t.get("name") and not t.get("isMediaSpoiler") and int(t.get("rank") or 0) >= 55
        ][:8]
        sd_map: Dict[str, int] = {}
        for row in ((m.get("stats") or {}).get("statusDistribution") or []):
            if row.get("status") and row.get("amount") is not None:
                sd_map[str(row["status"])] = int(row["amount"])

        # Cross-media link to existing anime adaptation in catalog_index.json
        anime_adapt = None
        for edge in ((m.get("relations") or {}).get("edges") or []):
            if str(edge.get("relationType") or "") not in ("ADAPTATION",):
                continue
            node = edge.get("node") or {}
            if str(node.get("type") or "") != "ANIME":
                continue
            a_mal = str(node.get("idMal") or "")
            if a_mal and a_mal in anime_by_mal:
                hit = anime_by_mal[a_mal]
                raw_cqi = hit.get("cqi_rank")
                anime_adapt = {
                    "mal_id": a_mal,
                    "en": str(hit.get("en") or ""),
                    "ru": str(hit.get("ru") or ""),
                    "cqi_rank": round(float(raw_cqi) if raw_cqi is not None else float(hit.get("cqi") or 0.0), 3),
                    "year": hit.get("year"),
                }
                break

        plats: Dict[str, Dict[str, Any]] = {
            "anilist": {"score": round(avg_sc, 2), "votes": int(m.get("popularity") or 0)},
        }
        if sh and float(sh.get("score") or 0) > 0:
            plats["shikimori"] = {"score": round(float(sh["score"]), 2), "votes": int(m.get("popularity") or 0)}
        if aid in md_cache and isinstance(md_cache[aid], dict) and md_cache[aid].get("score"):
            plats["mangadex"] = {"score": float(md_cache[aid]["score"]), "votes": int(md_cache[aid].get("votes") or 0)}
        if aid in bgm_cache and isinstance(bgm_cache[aid], dict) and bgm_cache[aid].get("score"):
            plats["bangumi"] = {"score": float(bgm_cache[aid]["score"]), "votes": int(bgm_cache[aid].get("votes") or 0)}

        normalized.append({
            "id": int(aid),
            "anilist_id": int(aid),
            "mal_id": mal_id,
            "en": en,
            "romaji": romaji,
            "ru": ru,
            "native": native,
            "country": str(m.get("countryOfOrigin") or "JP").upper(),
            "format": str(m.get("format") or "MANGA").upper(),
            "source": str(m.get("source") or "").upper(),
            "is_web_novel": str(m.get("source") or "").upper() == "WEB_NOVEL" or any("web novel" in t.lower() for t in tags_top),
            "status": str(m.get("status") or "").upper(),
            "chapters": m.get("chapters") or (sh.get("chapters") if sh and sh.get("chapters") else None),
            "volumes": m.get("volumes") or (sh.get("volumes") if sh and sh.get("volumes") else None),
            "year": (m.get("startDate") or {}).get("year"),
            "popularity": int(m.get("popularity") or 0),
            "favourites": int(m.get("favourites") or 0),
            "genres": list(m.get("genres") or []),
            "tags_top": tags_top,
            "status_dist": sd_map,
            "platforms": plats,
            "cover_url": str(((m.get("coverImage") or {}).get("large")) or ((m.get("coverImage") or {}).get("extraLarge")) or ""),
            "poster": f"/posters_reading/{aid}.jpg",
            "anime_adaptation": anime_adapt,
        })

    # Polite MangaDex enrichment (for non-novel formats first, highest popularity)
    if not args.skip_external and args.mangadex_limit > 0:
        md_todo = [x for x in sorted(normalized, key=lambda r: -r["popularity"]) if str(x["id"]) not in md_cache and x["format"] != "NOVEL"][: args.mangadex_limit]
        print(f"Fetching MangaDex ratings for {len(md_todo)} titles...")
        md_hits = 0
        for idx, it in enumerate(md_todo, 1):
            aid, res = _fetch_mangadex_one(it)
            md_cache[aid] = res or {"miss": True}
            if res:
                md_hits += 1
                it["platforms"]["mangadex"] = {"score": float(res["score"]), "votes": int(res["votes"])}
            if idx % 20 == 0 or idx == len(md_todo):
                print(f"  MangaDex {idx}/{len(md_todo)}: hits={md_hits}")
            time.sleep(0.35)
        raw_cache["mangadex"] = md_cache

    # Polite Bangumi books enrichment (type=1)
    if not args.skip_external and args.bangumi_limit > 0:
        if args.retry_bangumi_misses:
            bgm_todo = [x for x in sorted(normalized, key=lambda r: (0 if r["format"] == "NOVEL" or r["country"] in ("CN", "TW") else 1, -r["popularity"])) if not (isinstance(bgm_cache.get(str(x["id"])), dict) and bgm_cache[str(x["id"])].get("score"))][: args.bangumi_limit]
        else:
            bgm_todo = [x for x in sorted(normalized, key=lambda r: -r["popularity"]) if str(x["id"]) not in bgm_cache][: args.bangumi_limit]
        print(f"Fetching Bangumi books (type=1) for {len(bgm_todo)} titles...")
        bgm_hits = 0
        for idx, it in enumerate(bgm_todo, 1):
            aid, res = _fetch_bangumi_one(it)
            bgm_cache[aid] = res or {"miss": True}
            if res:
                bgm_hits += 1
                it["platforms"]["bangumi"] = {"score": float(res["score"]), "votes": int(res["votes"])}
            if idx % 20 == 0 or idx == len(bgm_todo):
                print(f"  Bangumi {idx}/{len(bgm_todo)}: hits={bgm_hits}")
            time.sleep(0.4)
        raw_cache["bangumi"] = bgm_cache

    if not args.skip_external:
        with open(RAW_CACHE_PATH + ".tmp", "w", encoding="utf-8") as f:
            json.dump(raw_cache, f, ensure_ascii=False)
        os.replace(RAW_CACHE_PATH + ".tmp", RAW_CACHE_PATH)

    # Parallel cover download into public/posters_reading/<anilist_id>.jpg
    dl_ok = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(_dl_cover, str(it["id"]), it["cover_url"]): it for it in normalized}
        for fut in as_completed(futs):
            it = futs[fut]
            if fut.result():
                dl_ok += 1
            else:
                it["poster"] = ""
    print(f"Local reading covers ready: {dl_ok}/{len(normalized)}")

    # Strip cover_url from public output
    for it in normalized:
        it.pop("cover_url", None)

    # Preserve Shikimori web novels from raw_cache["shiki_web_novels"] so weekly refreshes never wipe them
    shiki_wn = raw_cache.get("shiki_web_novels") or {}
    if isinstance(shiki_wn, dict) and shiki_wn:
        existing_mal_set = {str(x.get("mal_id")) for x in normalized if x.get("mal_id")}
        anime_by_title: Dict[str, Dict[str, Any]] = {}
        for a in anime_cat:
            for tk in (a.get("en"), a.get("jp")):
                nk = re.sub(r"[^a-z0-9]", "", str(tk or "").lower())
                if len(nk) >= 5 and nk not in anime_by_title:
                    anime_by_title[nk] = a
        known_wn_anime = {
            "162032": "49818",
            "6978": "820",
            "35513": "12189",
            "121781": "32281",
            "117077": "36098",
        }
        status_map = {"released": "FINISHED", "ongoing": "RELEASING", "paused": "HIATUS", "discontinued": "CANCELLED", "anons": "NOT_YET_RELEASED"}
        for rid, r in shiki_wn.items():
            if rid in existing_mal_set or not isinstance(r, dict):
                continue
            sc = float(r.get("score") or 0)
            if sc <= 0:
                continue
            name = str(r.get("name") or "").strip()
            ru_raw = str(r.get("russian") or "").strip()
            ru_val = ru_raw if _CYR_RE.search(ru_raw) else ""
            aired_on = str(r.get("aired_on") or "")
            yr = int(aired_on[:4]) if len(aired_on) >= 4 and aired_on[:4].isdigit() else None
            out_jpg = os.path.join(POSTERS_DIR, f"shiki_{rid}.jpg")
            poster_path = f"/posters_reading/shiki_{rid}.jpg" if os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 1500 else ""
            nk_name = re.sub(r"[^a-z0-9]", "", name.lower())
            hit_a = anime_by_mal.get(known_wn_anime.get(rid, "")) or anime_by_title.get(nk_name)
            anime_adapt = None
            if hit_a:
                rc_val = hit_a.get("cqi_rank")
                anime_adapt = {
                    "mal_id": str(hit_a.get("mal_id") or hit_a.get("id")),
                    "en": str(hit_a.get("en") or ""),
                    "ru": str(hit_a.get("ru") or ""),
                    "cqi_rank": round(float(rc_val) if rc_val is not None else float(hit_a.get("cqi") or 0.0), 3),
                    "year": hit_a.get("year"),
                }
            wn_plats: Dict[str, Dict[str, Any]] = {"shikimori": {"score": round(sc, 2), "votes": 0}}
            wn_st_dist: Dict[str, int] = {}
            wn_native = ""
            wn_pop = 0
            wn_genres = ["Novel", "Web Novel"]
            wn_tags = ["Web Novel"]
            det = (raw_cache.get("shiki_ranobe_details") or {}).get(rid)
            if isinstance(det, dict) and det:
                jp_l = det.get("japanese") or []
                if isinstance(jp_l, list) and jp_l and jp_l[0]:
                    wn_native = str(jp_l[0]).strip()
                rv = sum(int(s.get("value") or 0) for s in (det.get("rates_scores_stats") or []) if isinstance(s, dict))
                if rv > 0:
                    wn_plats["shikimori"]["votes"] = rv
                st_m = {"Запланировано": "PLANNING", "Прочитано": "COMPLETED", "Читаю": "CURRENT", "Брошено": "DROPPED", "Отложено": "PAUSED"}
                for s in det.get("rates_statuses_stats") or []:
                    if isinstance(s, dict) and s.get("name") in st_m:
                        ks = st_m[s["name"]]
                        wn_st_dist[ks] = wn_st_dist.get(ks, 0) + int(s.get("value") or 0)
                wn_pop = sum(wn_st_dist.values())
                gr = [str(g.get("name") or "") for g in (det.get("genres") or []) if isinstance(g, dict) and g.get("name")]
                if gr:
                    wn_genres = gr[:6]
                    wn_tags = list(dict.fromkeys(["Web Novel"] + gr[:5]))[:8]
            bgm_wn = bgm_cache.get(f"wn_{rid}")
            if isinstance(bgm_wn, dict) and bgm_wn.get("score"):
                wn_plats["bangumi"] = {"score": float(bgm_wn["score"]), "votes": int(bgm_wn.get("votes") or 0)}
            normalized.append({
                "id": f"wn_{rid}",
                "anilist_id": None,
                "mal_id": rid,
                "en": name,
                "romaji": name,
                "ru": ru_val,
                "native": wn_native,
                "country": "CN" if "guimi" in name.lower() or "zhu" in name.lower() else ("KR" if "omniscient" in name.lower() or "solo" in name.lower() else "JP"),
                "format": "NOVEL",
                "source": "WEB_NOVEL",
                "is_web_novel": True,
                "status": status_map.get(str(r.get("status") or "").lower(), "FINISHED"),
                "chapters": int(r.get("chapters") or 0) or None,
                "volumes": int(r.get("volumes") or 0) or None,
                "year": yr,
                "popularity": wn_pop,
                "favourites": 0,
                "genres": wn_genres,
                "tags_top": wn_tags,
                "status_dist": wn_st_dist,
                "platforms": wn_plats,
                "poster": poster_path,
                "anime_adaptation": anime_adapt,
            })

    scored = score_reading_catalog(normalized)

    # Category summary manifest
    cat_counts: Dict[str, int] = {c: 0 for c in READING_CATEGORIES}
    for x in scored:
        cat_counts[x["reading_category"]] = cat_counts.get(x["reading_category"], 0) + 1
    manifest = {
        "total_titles": len(scored),
        "categories": cat_counts,
        "linked_anime_adaptations": sum(1 for x in scored if x.get("anime_adaptation")),
        "multi_platform_titles": sum(1 for x in scored if len(x.get("observed_platforms") or []) >= 2),
        "with_bangumi": sum(1 for x in scored if "bangumi" in (x.get("observed_platforms") or [])),
        "with_mangadex": sum(1 for x in scored if "mangadex" in (x.get("observed_platforms") or [])),
        "with_shikimori": sum(1 for x in scored if "shikimori" in (x.get("observed_platforms") or [])),
        "with_ru": sum(1 for x in scored if x.get("ru")),
    }

    for path in (OUT_DATA_PATH, OUT_PUB_PATH):
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(scored, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)
    with open(OUT_MANIFEST_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    os.replace(OUT_MANIFEST_PATH + ".tmp", OUT_MANIFEST_PATH)

    print(f"[OK] Reading Edition built: {manifest}")


if __name__ == "__main__":
    main()
