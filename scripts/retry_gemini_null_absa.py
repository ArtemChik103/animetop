"""
Targeted Gemini 3.5 Flash Lite recovery for:
  1. qwen_only catalog titles whose entry in data/absa_gemini_audit_cache.json is all-null
     (e.g. classics with 40 reviews like FLCL, Maison Ikkoku, Serial Experiments Lain, K-ON!).
  2. Dual-ABSA catalog titles missing Russian/English why_loved summaries (fills
     data/absa_llm_cache.json["why_loved"]/["main_complaint"] and data/absa_en_cache.json).

Strictly blind (zero MAL score anchoring), resumes cleanly, uses safe batch_size=12.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
from build_absa_llm_cache import _load_dotenv, select_balanced_reviews  # noqa: E402

CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
QWEN_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
GEMINI_PATH = BASE_DIR / "data" / "absa_gemini_audit_cache.json"
EN_CACHE_PATH = BASE_DIR / "data" / "absa_en_cache.json"
REV_FILES = [
    BASE_DIR / "data" / "full_aggregated_reviews.json",
    BASE_DIR / "data" / "historical_reviews_cache.json",
    BASE_DIR / "data" / "jikan_reviews_supplement.json",
    BASE_DIR / "data" / "mal_reviews_newest_cache.json",
    BASE_DIR / "data" / "anilist_reviews_supplement.json",
]

AXES = ("plot", "animation", "sound", "characters", "pacing")
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

SYSTEM_ASPECTS_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Return null ONLY for an axis that the reviews do NOT mention at all. "
    "For Music-genre anime, judge 'sound' strictly by actual OST, audio production, vocals, and voice acting. "
    "Return ONLY valid JSON: "
    '{"results":{"<mal_id>":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null}}}'
)

SYSTEM_SUMMARY_PROMPT = (
    "You summarize real user anime reviews into 1 concise sentence each, strictly grounded in the text. "
    "Do NOT mention numeric ratings or invent facts. Write Russian 'why_loved' and 'main_complaint', "
    "plus natural English 'why_loved_en' and 'main_complaint_en'. Return empty string for main_complaint if none. "
    "Return ONLY valid JSON: "
    '{"results":{"<mal_id>":{"why_loved":string,"main_complaint":string,"why_loved_en":string,"main_complaint_en":string}}}'
)


def _load_json_gz(path: Path, default: Any) -> Any:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    gz = Path(str(path) + ".gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _build_rev_map() -> Dict[str, List[str]]:
    rev_map: Dict[str, List[str]] = {}
    full = _load_json_gz(REV_FILES[0], [])
    if isinstance(full, list):
        for ent in full:
            mid = str(ent.get("mal_id") or ent.get("id") or "")
            txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=520)
            if mid and txts:
                rev_map[mid] = txts
    hist = _load_json_gz(REV_FILES[1], {})
    if isinstance(hist, dict):
        for mid, ent in hist.items():
            if mid not in rev_map and isinstance(ent, dict):
                txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=520)
                if txts:
                    rev_map[str(mid)] = txts
    for rfile in (REV_FILES[2], REV_FILES[3]):
        sup = _load_json_gz(rfile, {})
        if isinstance(sup, dict):
            for mid, revs in sup.items():
                if str(mid) not in rev_map and isinstance(revs, list) and revs:
                    txts = select_balanced_reviews(revs, max_chars=520)
                    if txts:
                        rev_map[str(mid)] = txts
    al = _load_json_gz(REV_FILES[4], {})
    if isinstance(al, dict):
        for mid, revs in (al.get("reviews_by_mal") or {}).items():
            if str(mid) not in rev_map and isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=520)
                if txts:
                    rev_map[str(mid)] = txts
    return rev_map


def _call_gemini(api_key: str, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    for attempt in range(4):
        req = urllib.request.Request(GEMINI_URL, data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=65) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = resp["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except urllib.error.HTTPError as he:
            if he.code == 429:
                err_body = he.read().decode("utf-8", "ignore")[:260]
                if "perday" in err_body.lower() or "requests per day" in err_body.lower():
                    raise RuntimeError(f"Gemini daily quota exhausted: {err_body}") from he
                if attempt < 3:
                    time.sleep(5.0 * (attempt + 1))
                    continue
            if he.code in (500, 502, 503, 504) and attempt < 3:
                time.sleep(3.5 * (attempt + 1))
                continue
            if he.code == 400:
                print(f"    [HTTP 400] {he.read().decode('utf-8', 'ignore')[:260]}", flush=True)
            raise
        except Exception:
            if attempt >= 3:
                raise
            time.sleep(2.5 * (attempt + 1))
    return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=12)
    ap.add_argument("--skip-summaries", action="store_true")
    args = ap.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY missing", file=sys.stderr)
        sys.exit(1)

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    cat_by_id = {str(x.get("mal_id") or x.get("id")): x for x in catalog}
    qwen_cache = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem_cache = json.loads(GEMINI_PATH.read_text(encoding="utf-8"))
    en_cache = json.loads(EN_CACHE_PATH.read_text(encoding="utf-8")) if EN_CACHE_PATH.exists() else {}
    rev_map = _build_rev_map()

    # Phase 1: retry qwen_only titles whose Gemini cache is missing or all-null
    null_gem: List[str] = []
    for x in catalog:
        mid = str(x.get("mal_id") or x.get("id"))
        if x.get("absa_source") == "llm:qwen/qwen3.8-27b" and mid in rev_map:
            g_row = gem_cache.get(mid)
            if not isinstance(g_row, dict) or all(g_row.get(k) is None for k in AXES):
                null_gem.append(mid)
    print(f"Phase 1: {len(null_gem)} qwen_only titles with missing/all-null Gemini & real reviews", flush=True)

    bs = max(1, args.batch_size)
    recovered_asp = 0
    for i in range(0, len(null_gem), bs):
        batch = null_gem[i : i + bs]
        sections = []
        for mid in batch:
            it = cat_by_id[mid]
            genres = ", ".join(it.get("genres") or [])
            block = "\n---\n".join(rev_map[mid][:6])[:2100]
            sections.append(f"=== MAL_ID: {mid} | Anime: {it.get('en')} | Genres: {genres} ===\n{block}")
        try:
            res = _call_gemini(api_key, SYSTEM_ASPECTS_PROMPT, "\n\n".join(sections))
        except urllib.error.HTTPError as he:
            if he.code == 400:
                res = {}
                for mid, sec in zip(batch, sections, strict=True):
                    try:
                        res.update(_call_gemini(api_key, SYSTEM_ASPECTS_PROMPT, sec))
                    except Exception as inner:
                        print(f"    SKIP {mid}: {inner}", flush=True)
                    time.sleep(0.3)
            else:
                print(f"  [WARN] Phase 1 batch {i // bs + 1} stopped: {he}", flush=True)
                break
        except Exception as exc:
            print(f"  [WARN] Phase 1 batch {i // bs + 1} stopped: {exc}", flush=True)
            break
        batch_ok = 0
        for mid in batch:
            asp = res.get(mid)
            if not isinstance(asp, dict):
                continue
            clean: Dict[str, Optional[float]] = {}
            for k in AXES:
                v = asp.get(k)
                try:
                    clean[k] = round(max(1.0, min(10.0, float(v))), 2) if v is not None else None
                except (TypeError, ValueError):
                    clean[k] = None
            if any(v is not None for v in clean.values()):
                gem_cache[mid] = clean
                batch_ok += 1
                recovered_asp += 1
        tmp = GEMINI_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(gem_cache, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, GEMINI_PATH)
        print(f"  Phase 1 batch {i // bs + 1}/{(len(null_gem) + bs - 1) // bs}: recovered {batch_ok}/{len(batch)}", flush=True)
        time.sleep(1.0)

    # Phase 2: fill missing why_loved / why_loved_en for catalog items with real reviews
    if not args.skip_summaries:
        need_wl: List[str] = []
        for x in catalog:
            mid = str(x.get("mal_id") or x.get("id"))
            if not x.get("why_loved") and mid in rev_map:
                need_wl.append(mid)
        print(f"Phase 2: {len(need_wl)} titles missing why_loved with real reviews", flush=True)
        recovered_wl = 0
        for i in range(0, len(need_wl), bs):
            batch = need_wl[i : i + bs]
            sections = []
            for mid in batch:
                it = cat_by_id[mid]
                block = "\n---\n".join(rev_map[mid][:6])[:1900]
                sections.append(f"=== MAL_ID: {mid} | Anime: {it.get('en')} ===\n{block}")
            try:
                res = _call_gemini(api_key, SYSTEM_SUMMARY_PROMPT, "\n\n".join(sections))
            except Exception as exc:
                print(f"  [WARN] Phase 2 batch {i // bs + 1} stopped: {exc}", flush=True)
                break
            batch_ok = 0
            for mid in batch:
                ent = res.get(mid)
                if not isinstance(ent, dict):
                    continue
                wl_ru = str(ent.get("why_loved") or "").strip()[:220]
                mc_ru = str(ent.get("main_complaint") or "").strip()[:220]
                wl_en = str(ent.get("why_loved_en") or "").strip()[:240]
                mc_en = str(ent.get("main_complaint_en") or "").strip()[:240]
                if wl_ru:
                    q_row = dict(qwen_cache.get(mid) or {"aspects": {k: None for k in AXES}, "pros": [], "cons": [], "confidence": "medium", "model": GEMINI_MODEL})
                    q_row["why_loved"] = wl_ru
                    if mc_ru:
                        q_row["main_complaint"] = mc_ru
                    qwen_cache[mid] = q_row
                    if wl_en:
                        en_cache[mid] = {"why_loved_en": wl_en, "main_complaint_en": mc_en}
                    batch_ok += 1
                    recovered_wl += 1
            for path, obj in ((QWEN_PATH, qwen_cache), (EN_CACHE_PATH, en_cache)):
                tmp = path.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
                os.replace(tmp, path)
            print(f"  Phase 2 batch {i // bs + 1}/{(len(need_wl) + bs - 1) // bs}: filled {batch_ok}/{len(batch)}", flush=True)
            time.sleep(1.0)
        print(f"[OK] Gemini recovery complete: aspects=+{recovered_asp}, why_loved=+{recovered_wl}", flush=True)
    else:
        print(f"[OK] Gemini recovery complete: aspects=+{recovered_asp}", flush=True)


if __name__ == "__main__":
    main()
