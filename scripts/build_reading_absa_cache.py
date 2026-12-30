"""
Blind 2-model ABSA pipeline for Reading Edition (manga, light novels, manhwa, manhua, web novels).
Scores strictly from real AniList reviews in data/reading_reviews_anilist.json (ZERO ref score anchoring!):
  - Axes: plot, art, worldbuilding, characters, pacing (1.0-10.0 or null)
  - Russian summary: why_loved, main_complaint
  - English summary: why_loved_en (from Gemini pass)

Model A: Groq qwen/qwen3.8-27b (multi-key concurrent)
Model B: Google gemini-3.5-flash-lite (blind independent scorer + EN summary)
Saves: data/reading_absa_cache.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from build_absa_llm_cache import _load_dotenv, _load_keys, select_balanced_reviews  # noqa: E402

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
REV_PATH = os.path.join(BASE_DIR, "data", "reading_reviews_anilist.json")
MAL_REV_PATH = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json")
CACHE_PATH = os.path.join(BASE_DIR, "data", "reading_absa_cache.json")
AXES = ("plot", "art", "worldbuilding", "characters", "pacing")
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

SYSTEM_PROMPT = (
    "You are an objective manga/novel critic scoring aspects strictly from real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid, 8.0 = good, 9.0 = outstanding; DO NOT use 1-5 scale). "
    "Return null if reviews do NOT meaningfully discuss an axis. "
    "Write concise Russian 'why_loved' and 'main_complaint' (1 short sentence each) AND English 'why_loved_en'. "
    "Return ONLY valid JSON: "
    '{"results":{"<id>":{"aspects":{"plot":float|null,"art":float|null,"worldbuilding":float|null,"characters":float|null,"pacing":float|null},'
    '"why_loved":string,"main_complaint":string,"why_loved_en":string}}}'
)


def _clean_asp(raw: Any) -> Dict[str, Optional[float]]:
    out: Dict[str, Optional[float]] = {}
    d = raw if isinstance(raw, dict) else {}
    for k in AXES:
        v = d.get(k)
        if v is None:
            out[k] = None
        else:
            try:
                out[k] = round(max(1.0, min(10.0, float(v))), 2)
            except (TypeError, ValueError):
                out[k] = None
    return out


def _call_openai_batch(url: str, model: str, api_key: str, prompt: str, batch_len: int = 5) -> Dict[str, Any]:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": min(980, 420 * max(1, batch_len)),
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}", "User-Agent": "AnimeTop/1.20"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=55) as r:
                txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except urllib.error.HTTPError as he:
            if he.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(6.0 * (attempt + 1))
                continue
            raise
        except Exception:
            if attempt >= 2:
                raise
            time.sleep(3.0)
    return {}


def _call_gemini_batch(api_key: str, prompt: str) -> Dict[str, Any]:
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    req = urllib.request.Request(
        GEMINI_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except urllib.error.HTTPError as he:
            if he.code == 429:
                err_body = he.read().decode("utf-8", "ignore")[:260]
                if "perday" in err_body.lower() or "requests per day" in err_body.lower():
                    raise RuntimeError(f"Gemini daily quota exhausted (500 RPD free tier): {err_body}") from he
                if attempt < 3:
                    time.sleep(4.0 * (attempt + 1))
                    continue
            if he.code in (500, 502, 503, 504) and attempt < 3:
                time.sleep(4.0 * (attempt + 1))
                continue
            if he.code == 400:
                print(f"    HTTP 400 body: {he.read().decode('utf-8', 'ignore')[:220]}", flush=True)
            raise
        except Exception:
            if attempt >= 3:
                raise
            time.sleep(3.0)
    return {}


def _save(cache: Dict[str, Any]) -> None:
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CACHE_PATH)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--batch-size", type=int, default=3, help="Qwen/Groq titles per request (max safe under OTPM=1000)")
    ap.add_argument("--gemini-batch-size", type=int, default=12, help="Gemini titles per request (safe for 500 RPD free tier & JSON output)")
    ap.add_argument("--gemini-only", action="store_true", help="Skip Groq/Qwen pass (use when Groq RPD is busy/exhausted)")
    ap.add_argument("--qwen-only", action="store_true", help="Skip Gemini pass (catch up Qwen blind audit on Gemini-only profiles)")
    args = ap.parse_args()

    if not os.path.exists(REV_PATH) and not os.path.exists(MAL_REV_PATH) and not os.path.exists(MAL_REV_PATH + ".gz"):
        print(f"Missing {REV_PATH} and {MAL_REV_PATH}; run review fetchers first.")
        return
    al_rev_cache: Dict[str, Any] = {}
    if os.path.exists(REV_PATH):
        al_rev_cache = json.load(open(REV_PATH, encoding="utf-8"))
    elif os.path.exists(REV_PATH + ".gz"):
        import gzip

        with gzip.open(REV_PATH + ".gz", "rt", encoding="utf-8") as gf:
            al_rev_cache = json.load(gf)
    mal_rev_cache: Dict[str, Any] = {}
    if os.path.exists(MAL_REV_PATH):
        mal_rev_cache = json.load(open(MAL_REV_PATH, encoding="utf-8"))
    elif os.path.exists(MAL_REV_PATH + ".gz"):
        import gzip

        with gzip.open(MAL_REV_PATH + ".gz", "rt", encoding="utf-8") as gf:
            mal_rev_cache = json.load(gf)
    # Prefer richer review corpus (merge MAL + AniList when both exist, MAL first for reactions)
    rev_cache: Dict[str, Any] = dict(al_rev_cache)
    for rid, m_revs in mal_rev_cache.items():
        if isinstance(m_revs, list) and m_revs:
            existing_al = rev_cache.get(rid) or []
            if not existing_al or len(m_revs) >= len(existing_al):
                rev_cache[rid] = m_revs + [r for r in existing_al if isinstance(r, dict)][:3]
            else:
                rev_cache[rid] = existing_al + [r for r in m_revs if isinstance(r, dict)][:3]
    items = json.load(open(READING_PATH, encoding="utf-8"))
    by_id = {str(x["id"]): x for x in items}
    cache: Dict[str, Any] = json.load(open(CACHE_PATH, encoding="utf-8")) if os.path.exists(CACHE_PATH) else {}

    url, model, q_keys = _load_keys()
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not q_keys and not gem_key:
        print("No Groq or Gemini API key configured.", file=sys.stderr)
        sys.exit(1)

    targets = [
        rid for rid, revs in rev_cache.items()
        if rid in by_id and isinstance(revs, list) and revs
        and (
            rid not in cache
            or (not args.qwen_only and gem_key and "gemini" not in (cache[rid].get("models") or []))
            or (not args.gemini_only and q_keys and "qwen" not in (cache[rid].get("models") or []))
        )
    ][: args.limit]
    q_bs = max(1, args.batch_size)
    g_bs = max(1, args.gemini_batch_size)
    print(
        f"Reading 2M ABSA: cached={len(cache)}, targeting={len(targets)} "
        f"(qwen_keys={len(q_keys)} bs={q_bs} enabled={not args.gemini_only}, gemini={bool(gem_key)} bs={g_bs} enabled={not args.qwen_only})",
        flush=True,
    )

    def _build_section(rid: str, per_rev_chars: int, per_title_chars: int) -> str:
        it = by_id[rid]
        revs_txt = "\n---\n".join(select_balanced_reviews(rev_cache[rid], max_chars=per_rev_chars)[:5])[:per_title_chars]
        return f"=== ID: {rid} | Title: {it.get('en')} | Category: {it.get('reading_category')} | Genres: {', '.join(it.get('genres') or [])} ===\n{revs_txt}"

    def _blend_and_store(rid: str, q_item: Any = None, g_item: Any = None) -> None:
        ent = dict(cache.get(rid) or {})
        models = set(ent.get("models") or [])
        if isinstance(q_item, dict):
            ent["qwen"] = _clean_asp(q_item.get("aspects"))
            ent["why_loved"] = ent.get("why_loved") or str(q_item.get("why_loved") or "").strip()[:220]
            ent["main_complaint"] = ent.get("main_complaint") or str(q_item.get("main_complaint") or "").strip()[:220]
            ent["why_loved_en"] = ent.get("why_loved_en") or str(q_item.get("why_loved_en") or "").strip()[:220]
            models.add("qwen")
        if isinstance(g_item, dict):
            ent["gemini"] = _clean_asp(g_item.get("aspects"))
            ent["why_loved"] = str(g_item.get("why_loved") or ent.get("why_loved") or "").strip()[:220]
            ent["main_complaint"] = str(g_item.get("main_complaint") or ent.get("main_complaint") or "").strip()[:220]
            ent["why_loved_en"] = str(g_item.get("why_loved_en") or ent.get("why_loved_en") or "").strip()[:220]
            models.add("gemini")
        if models:
            asp_out: Dict[str, Optional[float]] = {}
            for ax in AXES:
                vals = [float(ent[m][ax]) for m in ("qwen", "gemini") if m in ent and isinstance(ent[m], dict) and ent[m].get(ax) is not None]
                asp_out[ax] = round(sum(vals) / len(vals), 2) if vals else None
            ent["aspects"] = asp_out
            ent["models"] = sorted(models)
            ent["ref_score_omitted"] = True
            cache[rid] = ent

    ok_q = 0
    ok_g = 0
    if q_keys and not args.gemini_only:
        q_pending = [rid for rid in targets if rid not in cache or "qwen" not in (cache[rid].get("models") or [])]
        for i in range(0, len(q_pending), q_bs):
            batch = q_pending[i : i + q_bs]
            per_rev = 430
            per_title = 1650
            prompt = "\n\n".join(_build_section(rid, per_rev, per_title) for rid in batch)
            t0 = time.monotonic()
            q_res: Dict[str, Any] = {}
            try:
                q_res = _call_openai_batch(url, model, q_keys[(i // q_bs) % len(q_keys)], prompt, batch_len=len(batch))
            except Exception as exc:
                print(f"  [WARN] Qwen batch {i // q_bs + 1}: {exc}", flush=True)
            for rid in batch:
                if rid in q_res and isinstance(q_res[rid], dict):
                    _blend_and_store(rid, q_item=q_res[rid])
                    ok_q += 1
            _save(cache)
            print(f"  [Qwen] Batch {i // q_bs + 1}/{(len(q_pending) + q_bs - 1) // q_bs}: +{len(q_res)}/{len(batch)} (cached={len(cache)})", flush=True)
            min_sp = (61.0 if len(batch) >= 3 else 34.0) / max(1, len(q_keys))
            elapsed = time.monotonic() - t0
            if i + q_bs < len(q_pending) and elapsed < min_sp:
                time.sleep(min_sp - elapsed)

    if gem_key and not args.qwen_only:
        g_pending = [rid for rid in targets if rid not in cache or "gemini" not in (cache[rid].get("models") or [])]
        for i in range(0, len(g_pending), g_bs):
            batch = g_pending[i : i + g_bs]
            prompt = "\n\n".join(_build_section(rid, 480, 1900) for rid in batch)
            g_res: Dict[str, Any] = {}
            try:
                g_res = _call_gemini_batch(gem_key, prompt)
            except urllib.error.HTTPError as he:
                if he.code == 400 and len(batch) > 1:
                    g_res = {}
                    for rid_one in batch:
                        try:
                            g_res.update(_call_gemini_batch(gem_key, _build_section(rid_one, 480, 1900)))
                        except Exception as one_exc:
                            print(f"    [SKIP] Gemini {rid_one}: {one_exc}", flush=True)
                        time.sleep(0.25)
                else:
                    print(f"  [WARN] Gemini batch {i // g_bs + 1}: {he}", flush=True)
            except Exception as exc:
                print(f"  [WARN] Gemini batch {i // g_bs + 1}: {exc}", flush=True)
                if "daily quota exhausted" in str(exc).lower():
                    break
            for rid in batch:
                if rid in g_res and isinstance(g_res[rid], dict):
                    _blend_and_store(rid, g_item=g_res[rid])
                    ok_g += 1
            _save(cache)
            print(f"  [Gemini] Batch {i // g_bs + 1}/{(len(g_pending) + g_bs - 1) // g_bs}: +{len(g_res)}/{len(batch)} (cached={len(cache)})", flush=True)
            if i + g_bs < len(g_pending):
                time.sleep(1.0)

    print(f"[OK] Reading ABSA done: qwen={ok_q}, gemini={ok_g}, total_cached={len(cache)} -> {CACHE_PATH}", flush=True)


if __name__ == "__main__":
    main()
