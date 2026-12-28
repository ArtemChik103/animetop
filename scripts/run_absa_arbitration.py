"""
Blind 3rd-model arbitration for high-disagreement ABSA titles (|Qwen - Gemini| > 1.5).

Uses an independent 3rd model family (openai/gpt-oss-120b via Groq 3-key pool, with
automatic fallback to gemini-2.5-flash if Groq is unavailable) on identical balanced_v2
review prose (ZERO MAL score anchoring). Does NOT mutate Qwen or Gemini caches; stores
arbitrated scores in data/absa_arbitration_cache.json and validates whether 3-model median
improves external validity (Spearman rho vs rev_adj and vs east_z) in
public/data/absa_arbitration_report.json.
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

import numpy as np
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
from build_absa_llm_cache import _load_dotenv, select_balanced_reviews  # noqa: E402

ANIME_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
QWEN_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
GEMINI_PATH = BASE_DIR / "data" / "absa_gemini_audit_cache.json"
READING_ABSA_PATH = BASE_DIR / "data" / "reading_absa_cache.json"
CACHE_PATH = BASE_DIR / "data" / "absa_arbitration_cache.json"
OUT_REPORT = BASE_DIR / "public" / "data" / "absa_arbitration_report.json"

ANIME_AXES = ("plot", "animation", "sound", "characters", "pacing")
READING_AXES = ("plot", "art", "worldbuilding", "characters", "pacing")
GROQ_MODEL = "openai/gpt-oss-120b"
GEMINI_FALLBACK_MODEL = "gemini-3.1-flash-lite"

SYSTEM_PROMPT_ANIME = (
    "You are an independent 3rd anime critic breaking ties strictly from the provided user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece). "
    "Return null if an axis is not discussed. Do NOT anchor to popularity or external scores. "
    'Return ONLY valid JSON: {"results":{"<id>":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null}}}'
)

SYSTEM_PROMPT_READING = (
    "You are an independent 3rd manga/novel critic breaking ties strictly from the provided user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece). "
    "Return null if an axis is not discussed. "
    'Return ONLY valid JSON: {"results":{"<id>":{"plot":float|null,"art":float|null,"worldbuilding":float|null,"characters":float|null,"pacing":float|null}}}'
)


def _load_gz(path: Path, default: Any) -> Any:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    gz = Path(str(path) + ".gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _build_anime_revs() -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    full = _load_gz(BASE_DIR / "data" / "full_aggregated_reviews.json", [])
    if isinstance(full, list):
        for ent in full:
            mid = str(ent.get("mal_id") or ent.get("id") or "")
            txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=480)
            if mid and txts:
                out[mid] = txts
    for fn in ("historical_reviews_cache.json", "jikan_reviews_supplement.json", "mal_reviews_newest_cache.json"):
        obj = _load_gz(BASE_DIR / "data" / fn, {})
        if isinstance(obj, dict):
            for mid, val in obj.items():
                if str(mid) in out:
                    continue
                revs = val.get("reviews") if isinstance(val, dict) else val
                if isinstance(revs, list) and revs:
                    txts = select_balanced_reviews(revs, max_chars=480)
                    if txts:
                        out[str(mid)] = txts
    al = _load_gz(BASE_DIR / "data" / "anilist_reviews_supplement.json", {})
    if isinstance(al, dict):
        for mid, revs in (al.get("reviews_by_mal") or {}).items():
            if str(mid) not in out and isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=480)
                if txts:
                    out[str(mid)] = txts
    return out


def _build_reading_revs() -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    al = _load_gz(BASE_DIR / "data" / "reading_reviews_anilist.json", {})
    if isinstance(al, dict):
        for k, revs in al.items():
            if isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=480)
                if txts:
                    out[str(k)] = txts
    mal = _load_gz(BASE_DIR / "data" / "reading_mal_reviews.json", {})
    if isinstance(mal, dict):
        for k, revs in mal.items():
            if str(k) not in out and isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=480)
                if txts:
                    out[str(k)] = txts
    return out


def _load_groq_keys() -> List[str]:
    raw = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    keys = [k.strip().strip('"').strip("'") for k in raw.split(",") if k.strip().strip('"').strip("'")]
    single = os.environ.get("GROQ_API_KEY", "").strip().strip('"').strip("'")
    if single and single not in keys:
        keys.append(single)
    return keys


def _call_groq(api_key: str, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    body = {
        "model": GROQ_MODEL,
        "temperature": 0.1,
        "max_tokens": 1800,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}", "User-Agent": "AnimeTop/1.38"},
    )
    with urllib.request.urlopen(req, timeout=55) as r:
        txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    parsed = json.loads(m.group(0) if m else txt)
    return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}


def _call_gemini_fb(api_key: str, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_FALLBACK_MODEL}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json", "x-goog-api-key": api_key})
    with urllib.request.urlopen(req, timeout=65) as r:
        txt = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
    m = re.search(r"\{.*\}", txt, re.S)
    parsed = json.loads(m.group(0) if m else txt)
    return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}


def _clean_axes(raw: Any, axes: tuple[str, ...]) -> Dict[str, Optional[float]]:
    out: Dict[str, Optional[float]] = {}
    d = raw if isinstance(raw, dict) else {}
    for k in axes:
        v = d.get(k)
        try:
            out[k] = round(max(1.0, min(10.0, float(v))), 2) if v is not None else None
        except (TypeError, ValueError):
            out[k] = None
    return out


def _mean_asp(d: Dict[str, Any], axes: tuple[str, ...]) -> Optional[float]:
    vals = [float(d[k]) for k in axes if isinstance(d.get(k), (int, float))]
    return (sum(vals) / len(vals)) if vals else None


def _spearman(xs: List[float], ys: List[float]) -> float:
    if len(xs) < 10:
        return 0.0
    res = spearmanr(xs, ys)
    val = float(res.statistic) if hasattr(res, "statistic") else float(res[0])
    return round(val, 4) if np.isfinite(val) else 0.0


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=1.5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--provider", choices=["auto", "groq", "gemini"], default="auto")
    args = ap.parse_args()

    groq_keys = _load_groq_keys()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    anime = json.loads(ANIME_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))
    qwen_cache = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem_cache = json.loads(GEMINI_PATH.read_text(encoding="utf-8"))
    r_absa = json.loads(READING_ABSA_PATH.read_text(encoding="utf-8")) if READING_ABSA_PATH.exists() else {}
    cache: Dict[str, Any] = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {"anime": {}, "reading": {}}
    cache.setdefault("anime", {})
    cache.setdefault("reading", {})

    disputed_anime = [
        x for x in anime
        if (x.get("absa_disagreement") or 0) > args.threshold
    ]
    disputed_reading = [
        x for x in reading
        if (x.get("absa_disagreement") or 0) > args.threshold
    ]
    if args.limit > 0:
        disputed_anime = disputed_anime[: args.limit]
    print(f"Arbitration targets (>{args.threshold}): anime={len(disputed_anime)} (cached={len(cache['anime'])}), reading={len(disputed_reading)} (cached={len(cache['reading'])})", flush=True)

    anime_revs = _build_anime_revs()
    reading_revs = _build_reading_revs()

    def _run_items(domain: str, items: List[Dict[str, Any]], rev_map: Dict[str, List[str]], axes: tuple[str, ...], sys_prompt: str) -> None:
        todo = [x for x in items if str(x.get("mal_id") or x.get("id")) not in cache[domain] and (str(x.get("mal_id") or x.get("id")) in rev_map or str(x.get("id")) in rev_map)]
        if not todo:
            return
        print(f"  [{domain}] pending={len(todo)}", flush=True)
        use_groq = (args.provider in ("auto", "groq")) and bool(groq_keys)
        bs = 2 if use_groq else 10
        key_idx = 0
        for i in range(0, len(todo), bs):
            batch = todo[i : i + bs]
            sections = []
            id_keys = []
            for it in batch:
                cid = str(it.get("mal_id") or it.get("id"))
                rid = str(it.get("id") or cid)
                revs = rev_map.get(cid) or rev_map.get(rid) or []
                id_keys.append(cid)
                sections.append(f"=== ID: {cid} | Title: {it.get('en')} ===\n" + "\n---\n".join(revs[:5])[:1650])
            user_prompt = "\n\n".join(sections)
            res: Dict[str, Any] = {}
            model_used = GROQ_MODEL
            ok = False
            if use_groq:
                for _attempt in range(len(groq_keys)):
                    gk = groq_keys[key_idx % len(groq_keys)]
                    key_idx += 1
                    try:
                        res = _call_groq(gk, sys_prompt, user_prompt)
                        ok = True
                        break
                    except urllib.error.HTTPError as he:
                        if he.code in (429, 500, 502, 503):
                            time.sleep(2.5)
                            continue
                        print(f"    [WARN] Groq HTTP {he.code}: switching to Gemini fallback.", flush=True)
                        use_groq = False
                        break
                    except Exception:
                        time.sleep(2.0)
            if not ok and gemini_key and args.provider != "groq":
                try:
                    res = _call_gemini_fb(gemini_key, sys_prompt, user_prompt)
                    model_used = GEMINI_FALLBACK_MODEL
                    ok = True
                except Exception as exc:
                    print(f"    [WARN] Gemini fallback failed at batch {i // bs + 1}: {exc}", flush=True)
                    break
            if ok:
                got = 0
                for cid in id_keys:
                    if cid in res:
                        clean = _clean_axes(res[cid], axes)
                        if any(v is not None for v in clean.values()):
                            cache[domain][cid] = {"aspects": clean, "model": model_used}
                            got += 1
                tmp = CACHE_PATH.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
                os.replace(tmp, CACHE_PATH)
                print(f"    [{domain}] batch {i // bs + 1}/{(len(todo) + bs - 1) // bs} ({model_used}): +{got}/{len(batch)}", flush=True)
            time.sleep(1.2 if use_groq else 1.0)

    _run_items("anime", disputed_anime, anime_revs, ANIME_AXES, SYSTEM_PROMPT_ANIME)
    _run_items("reading", disputed_reading, reading_revs, READING_AXES, SYSTEM_PROMPT_READING)

    # Validity evaluation: on arbitrated anime, compare 2M mean vs 3M median (Qwen, Gemini, Arbiter)
    # against external signals (rev_adj and east_z).
    m2_scores, m3_scores, q_scores, g_scores, a_scores = [], [], [], [], []
    revs_t, easts_t = [], []
    closer_to_q = 0
    closer_to_g = 0
    model_counts: Dict[str, int] = {}
    for it in anime:
        mid = str(it.get("mal_id") or it.get("id"))
        arb = cache["anime"].get(mid)
        if not isinstance(arb, dict):
            continue
        model_counts[arb.get("model", "unknown")] = model_counts.get(arb.get("model", "unknown"), 0) + 1
        qa = (qwen_cache.get(mid) or {}).get("aspects") or {}
        ga = gem_cache.get(mid) or {}
        aa = arb.get("aspects") or {}
        # Align Gemini's known global offset (-0.41) lightly only via shared bias? Compare raw median across shared axes.
        q_m, g_m, a_m = _mean_asp(qa, ANIME_AXES), _mean_asp(ga, ANIME_AXES), _mean_asp(aa, ANIME_AXES)
        rev_v = it.get("rev_adj")
        ez_v = (it.get("cultural") or {}).get("z_east")
        if q_m is None or g_m is None or a_m is None or rev_v is None:
            continue
        med3_axes = []
        for k in ANIME_AXES:
            vs = [float(d[k]) for d in (qa, ga, aa) if isinstance(d.get(k), (int, float))]
            if vs:
                med3_axes.append(float(np.median(vs)))
        if not med3_axes:
            continue
        m2_scores.append((q_m + g_m) / 2.0)
        m3_scores.append(sum(med3_axes) / len(med3_axes))
        q_scores.append(q_m)
        g_scores.append(g_m)
        a_scores.append(a_m)
        revs_t.append(float(rev_v))
        easts_t.append(float(ez_v) if ez_v is not None else float("nan"))
        if abs(a_m - q_m) < abs(a_m - g_m):
            closer_to_q += 1
        elif abs(a_m - g_m) < abs(a_m - q_m):
            closer_to_g += 1

    valid_e = [i for i, e in enumerate(easts_t) if np.isfinite(e)]
    # Reading arbitration summary
    r_arb_n = sum(1 for k in cache["reading"] if k in r_absa)

    report = {
        "threshold": args.threshold,
        "models_used": model_counts,
        "anime_disputed_total": len(disputed_anime),
        "anime_arbitrated": len(m2_scores),
        "reading_disputed_total": len(disputed_reading),
        "reading_arbitrated": r_arb_n,
        "tie_break_vote": {
            "closer_to_qwen": closer_to_q,
            "closer_to_gemini": closer_to_g,
            "exact_tie": max(0, len(m2_scores) - closer_to_q - closer_to_g),
        },
        "validity_vs_rev_adj": {
            "n": len(m2_scores),
            "rho_qwen": _spearman(q_scores, revs_t),
            "rho_gemini": _spearman(g_scores, revs_t),
            "rho_arbiter": _spearman(a_scores, revs_t),
            "rho_2m_mean": _spearman(m2_scores, revs_t),
            "rho_3m_median": _spearman(m3_scores, revs_t),
        },
        "validity_vs_east_z": {
            "n": len(valid_e),
            "rho_2m_mean": _spearman([m2_scores[i] for i in valid_e], [easts_t[i] for i in valid_e]),
            "rho_3m_median": _spearman([m3_scores[i] for i in valid_e], [easts_t[i] for i in valid_e]),
            "rho_arbiter": _spearman([a_scores[i] for i in valid_e], [easts_t[i] for i in valid_e]),
        },
    }
    tmp_r = OUT_REPORT.with_suffix(".json.tmp")
    tmp_r.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_r, OUT_REPORT)
    print(
        f"[OK] Arbitration report -> {OUT_REPORT.name}: anime={len(m2_scores)}, "
        f"2M vs rev_adj={report['validity_vs_rev_adj']['rho_2m_mean']} -> 3M median={report['validity_vs_rev_adj']['rho_3m_median']} | "
        f"votes Q={closer_to_q} vs G={closer_to_g}",
        flush=True,
    )


if __name__ == "__main__":
    main()
