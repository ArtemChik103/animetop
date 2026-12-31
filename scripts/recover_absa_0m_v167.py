"""
Targeted blind 2-model ABSA recovery for v1.67.0:
- Finds catalog titles with absa_models == [] (missing, all-null, or zero shared axis)
  OR missing why_loved / why_loved_en that have real review prose in any local archive
  (full_aggregated_reviews, historical_reviews_cache, jikan_reviews_supplement,
   mal_reviews_newest_cache, anilist_reviews_supplement).
- Strictly blind: ZERO MAL/AniList/Bangumi numeric score is ever passed to either LLM.
- Uses Groq qwen/qwen3.8-27b pool (sampling='balanced_v2', ref_mal_omitted=True)
  for Qwen aspects/pros/cons/why_loved, and Gemini gemini-3.5-flash-lite for
  Gemini blind aspects + missing RU/EN summaries (why_loved, main_complaint, why_loved_en,
  main_complaint_en).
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
AXES = ("plot", "animation", "sound", "characters", "pacing")

GROQ_MODEL = "qwen/qwen3.8-27b"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

GROQ_SYS_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Score EVERY axis that is even briefly discussed in the reviews; "
    "return null only when an axis is truly unmentioned. Do NOT guess or anchor to any external rating. "
    "Write concise Russian 'pros' (max 3), 'cons' (max 3), 'why_loved' (1 short sentence), "
    "and 'main_complaint' (1 short sentence or ''). "
    'Return ONLY valid JSON: {"results":{"<mal_id>":'
    '{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null,'
    '"pros":[string],"cons":[string],"why_loved":string,"main_complaint":string}}}'
)

GEMINI_SYS_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Score EVERY axis that is even briefly discussed in the reviews; "
    "return null only when an axis is truly unmentioned. Do NOT anchor to any external rating. "
    "Also provide 1-sentence grounded summaries: Russian 'why_loved' and 'main_complaint', "
    "plus English 'why_loved_en' and 'main_complaint_en' (empty string if no complaint). "
    'Return ONLY valid JSON: {"results":{"<mal_id>":'
    '{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null,'
    '"why_loved":string,"main_complaint":string,"why_loved_en":string,"main_complaint_en":string}}}'
)


def _load_gz(p: Path, default: Any) -> Any:
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    gz = Path(f"{p}.gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _save_min(path: Path, data: Any) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)


def _build_revs() -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    full = _load_gz(BASE_DIR / "data" / "full_aggregated_reviews.json", [])
    if isinstance(full, list):
        for ent in full:
            mid = str(ent.get("mal_id") or ent.get("id") or "")
            txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=560)
            if mid and txts:
                out[mid] = txts
    for fn in ("historical_reviews_cache.json", "mal_reviews_newest_cache.json", "jikan_reviews_supplement.json"):
        obj = _load_gz(BASE_DIR / "data" / fn, {})
        if isinstance(obj, dict):
            for mid, val in obj.items():
                ms = str(mid)
                if ms in out:
                    continue
                revs = val.get("reviews") if isinstance(val, dict) else val
                if isinstance(revs, list) and revs:
                    txts = select_balanced_reviews(revs, max_chars=560)
                    if txts:
                        out[ms] = txts
    al = _load_gz(BASE_DIR / "data" / "anilist_reviews_supplement.json", {})
    if isinstance(al, dict):
        for mid, revs in (al.get("reviews_by_mal") or {}).items():
            ms = str(mid)
            if ms not in out and isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=560)
                if txts:
                    out[ms] = txts
    return out


def _clean_score(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        fv = float(val)
    except (TypeError, ValueError):
        return None
    return round(max(1.0, min(10.0, fv)), 2)


def _call_groq(api_key: str, prompt: str) -> Dict[str, Any]:
    body = {
        "model": GROQ_MODEL,
        "temperature": 0.1,
        "max_tokens": 1100,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": GROQ_SYS_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "AnimeTop/1.67 (+https://github.com/ArtemChik103/animetop)",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    parsed = json.loads(m.group(0) if m else txt)
    return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}


def _call_gemini(api_key: str, prompt: str) -> Dict[str, Any]:
    body = {
        "systemInstruction": {"parts": [{"text": GEMINI_SYS_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    for attempt in range(4):
        req = urllib.request.Request(GEMINI_URL, data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=70) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = resp["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except urllib.error.HTTPError as he:
            eb = he.read().decode("utf-8", "ignore")[:260]
            if he.code == 429 and ("perday" in eb.lower() or "requests per day" in eb.lower()):
                raise RuntimeError(f"Gemini daily quota exhausted: {eb}") from he
            if he.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(4.5 * (attempt + 1))
                continue
            raise RuntimeError(f"Gemini HTTP {he.code}: {eb}") from he
        except Exception:
            if attempt >= 3:
                raise
            time.sleep(2.5 * (attempt + 1))
    return {}


def _strip_rating_prefix(txt: str) -> str:
    """Strip leading [8/10] tag so both LLMs stay strictly blind to numeric ratings."""
    return re.sub(r"^\[\d+(?:\.\d+)?/10\]\s*", "", txt)


def _shared_axes(q_asp: Dict[str, Any], g_asp: Dict[str, Any]) -> int:
    return sum(1 for k in AXES if q_asp.get(k) is not None and g_asp.get(k) is not None)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()

    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-qwen", action="store_true")
    ap.add_argument("--skip-gemini", action="store_true")
    ap.add_argument("--gem-batch", type=int, default=8)
    ap.add_argument("--groq-batch", type=int, default=3)
    args = ap.parse_args()

    raw_gk = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    groq_keys = [k.strip().strip('"').strip("'") for k in raw_gk.split(",") if k.strip().strip('"').strip("'")]
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    print(f"Keys available: groq={len(groq_keys)}, gemini={1 if gem_key else 0}", flush=True)

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    qwen = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem = json.loads(GEMINI_PATH.read_text(encoding="utf-8"))
    en_c = json.loads(EN_CACHE_PATH.read_text(encoding="utf-8"))
    revs = _build_revs()

    need_gem: List[Dict[str, Any]] = []
    need_qwen: List[Dict[str, Any]] = []
    for x in sorted(cat, key=lambda r: -int(r.get("members") or 0)):
        mid = str(x.get("mal_id") or x.get("id"))
        if mid not in revs:
            continue
        am = x.get("absa_models") or []
        q_ent = qwen.get(mid) if isinstance(qwen.get(mid), dict) else {}
        g_ent = gem.get(mid) if isinstance(gem.get(mid), dict) else {}
        q_asp = q_ent.get("aspects") or {}
        q_nn = sum(1 for k in AXES if q_asp.get(k) is not None)
        g_nn = sum(1 for k in AXES if g_ent.get(k) is not None)
        sh = _shared_axes(q_asp, g_ent)
        no_wl = not x.get("why_loved") or not x.get("why_loved_en")

        if len(am) == 0 or sh == 0 or no_wl:
            if g_nn == 0 or sh == 0 or not (en_c.get(mid) or {}).get("why_loved_en") or not q_ent.get("why_loved"):
                need_gem.append(x)
            if q_nn == 0 or sh == 0 or not q_ent.get("pros") or not q_ent.get("why_loved"):
                need_qwen.append(x)

    print(f"Targets with real reviews: need_gemini={len(need_gem)}, need_qwen={len(need_qwen)}", flush=True)
    if args.dry_run:
        for it in need_gem[:25]:
            print(f"  GEM {it['mal_id']:>6} ({it.get('year')}) {it['en'][:42]:42s} mem={it.get('members')}")
        return

    gem_ok = 0
    if not args.skip_gemini and gem_key and need_gem:
        print(f"[Gemini] Scoring {len(need_gem)} targets (batch={args.gem_batch})...", flush=True)
        for i in range(0, len(need_gem), args.gem_batch):
            batch = need_gem[i : i + args.gem_batch]
            secs = []
            mids = []
            for it in batch:
                mid = str(it["mal_id"])
                mids.append(mid)
                clean_txts = [_strip_rating_prefix(t) for t in revs[mid][:5]]
                secs.append(f"=== MAL_ID: {mid} | Anime: {it['en']} ===\n" + "\n---\n".join(clean_txts)[:1800])
            try:
                res = _call_gemini(gem_key, "\n\n".join(secs))
            except Exception as exc:
                print(f"  [Gemini ERR] batch {i}: {exc}", flush=True)
                if "daily quota" in str(exc).lower():
                    break
                continue
            b_ok = 0
            for mid in mids:
                row = res.get(mid)
                if not isinstance(row, dict):
                    continue
                asp = {k: _clean_score(row.get(k)) for k in AXES}
                if any(asp[k] is not None for k in AXES):
                    # Merge: keep any existing non-null axis if Gemini returned null on retry
                    prev = gem.get(mid) if isinstance(gem.get(mid), dict) else {}
                    merged = {k: (asp[k] if asp[k] is not None else prev.get(k)) for k in AXES}
                    gem[mid] = merged
                    b_ok += 1
                    gem_ok += 1
                wl = str(row.get("why_loved") or "").strip()[:220]
                mc = str(row.get("main_complaint") or "").strip()[:220]
                wl_en = str(row.get("why_loved_en") or "").strip()[:220]
                mc_en = str(row.get("main_complaint_en") or "").strip()[:220]
                if wl and (mid not in qwen or not isinstance(qwen.get(mid), dict) or not qwen[mid].get("why_loved")):
                    q_cur = qwen.get(mid) if isinstance(qwen.get(mid), dict) else {"aspects": {k: None for k in AXES}, "pros": [], "cons": [], "confidence": "medium", "model": GROQ_MODEL, "sampling": "balanced_v2", "ref_mal_omitted": True}
                    q_cur["why_loved"] = wl
                    if mc and not q_cur.get("main_complaint"):
                        q_cur["main_complaint"] = mc
                    qwen[mid] = q_cur
                if wl_en:
                    en_cur = en_c.get(mid) if isinstance(en_c.get(mid), dict) else {}
                    if not en_cur.get("why_loved_en"):
                        en_cur["why_loved_en"] = wl_en
                    if mc_en and not en_cur.get("main_complaint_en"):
                        en_cur["main_complaint_en"] = mc_en
                    en_c[mid] = en_cur
            _save_min(GEMINI_PATH, gem)
            _save_min(QWEN_PATH, qwen)
            _save_min(EN_CACHE_PATH, en_c)
            print(f"  [Gemini] batch {i // args.gem_batch + 1}: +{b_ok}/{len(batch)} (total ok={gem_ok})", flush=True)
            time.sleep(1.5)

    qwen_ok = 0
    if not args.skip_qwen and groq_keys and need_qwen:
        print(f"[Qwen/Groq] Scoring {len(need_qwen)} targets (batch={args.groq_batch}, keys={len(groq_keys)})...", flush=True)
        k_idx = 0
        for i in range(0, len(need_qwen), args.groq_batch):
            t0 = time.monotonic()
            batch = need_qwen[i : i + args.groq_batch]
            secs = []
            mids = []
            for it in batch:
                mid = str(it["mal_id"])
                mids.append(mid)
                clean_txts = [_strip_rating_prefix(t) for t in revs[mid][:5]]
                secs.append(f"=== MAL_ID: {mid} | Anime: {it['en']} ===\n" + "\n---\n".join(clean_txts)[:1550])
            prompt = "\n\n".join(secs)
            res: Dict[str, Any] = {}
            for _att in range(len(groq_keys)):
                try:
                    res = _call_groq(groq_keys[k_idx % len(groq_keys)], prompt)
                    k_idx += 1
                    break
                except urllib.error.HTTPError as he:
                    print(f"  [Groq HTTP {he.code}] key#{(k_idx % len(groq_keys)) + 1}", flush=True)
                    k_idx += 1
                    time.sleep(3.0)
                except Exception as exc:
                    print(f"  [Groq ERR] {exc}", flush=True)
                    k_idx += 1
                    time.sleep(2.0)
            b_ok = 0
            for mid in mids:
                row = res.get(mid)
                if not isinstance(row, dict):
                    continue
                asp = {k: _clean_score(row.get(k)) for k in AXES}
                prev = qwen.get(mid) if isinstance(qwen.get(mid), dict) else {}
                prev_asp = prev.get("aspects") or {}
                merged_asp = {k: (asp[k] if asp[k] is not None else prev_asp.get(k)) for k in AXES}
                if any(merged_asp[k] is not None for k in AXES):
                    pros = [str(s).strip()[:140] for s in (row.get("pros") or []) if str(s).strip()][:3]
                    cons = [str(s).strip()[:140] for s in (row.get("cons") or []) if str(s).strip()][:3]
                    wl = str(row.get("why_loved") or "").strip()[:220]
                    mc = str(row.get("main_complaint") or "").strip()[:220]
                    q_out: Dict[str, Any] = {
                        **prev,
                        "aspects": merged_asp,
                        "pros": pros if pros else (prev.get("pros") or []),
                        "cons": cons if cons else (prev.get("cons") or []),
                        "confidence": prev.get("confidence") or "medium",
                        "model": GROQ_MODEL,
                        "sampling": "balanced_v2",
                        "ref_mal_omitted": True,
                    }
                    if wl:
                        q_out["why_loved"] = wl
                    if mc:
                        q_out["main_complaint"] = mc
                    qwen[mid] = q_out
                    b_ok += 1
                    qwen_ok += 1
            _save_min(QWEN_PATH, qwen)
            print(f"  [Qwen] batch {i // args.groq_batch + 1}: +{b_ok}/{len(batch)} (total ok={qwen_ok})", flush=True)
            # Respect Groq OTPM gently across key pool
            if i + args.groq_batch < len(need_qwen):
                wait = max(0.0, (62.0 / max(1, len(groq_keys))) - (time.monotonic() - t0))
                if wait > 0:
                    time.sleep(wait)

    print(f"[DONE] gem_ok={gem_ok}, qwen_ok={qwen_ok}", flush=True)


if __name__ == "__main__":
    main()
