"""
Multi-key concurrent offline LLM ABSA pipeline -> data/absa_llm_cache.json.
Rotates across multiple Groq API keys concurrently (GROQ_API_KEYS=k1,k2,k3 in .env)
using qwen/qwen3.8-27b with per-key rate-limit backoff and strict JSON validation.
Produces authentic 1.0-10.0 aspect scores (plot, animation, sound, characters, pacing)
plus concise Russian pros/cons grounded strictly in real user reviews.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import glob
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(BASE_DIR, "data", "absa_llm_cache.json")
REV_PATH = os.path.join(BASE_DIR, "data", "full_aggregated_reviews.json")
HIST_REV_PATH = os.path.join(BASE_DIR, "data", "historical_reviews_cache.json")

SYSTEM_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Return null for an axis if reviews do NOT meaningfully discuss it. "
    "For Music-genre anime, judge 'sound' strictly by actual OST, audio production, vocals, and voice acting — "
    "never confuse plot drama (losing an audition, stage fright) with poor sound quality. "
    "Write 'pros' and 'cons' concisely in Russian (max 3 each, grounded strictly in the reviews). "
    "Return ONLY valid JSON: "
    '{"aspects":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null},'
    '"pros":[string],"cons":[string],"confidence":"high"|"medium"|"low"}'
)

BATCH_SYSTEM_PROMPT = (
    "You are an objective anime critic scoring aspects for EACH anime in the batch strictly from its own real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Return null for an axis if reviews do NOT meaningfully discuss it. "
    "For Music-genre anime, judge 'sound' strictly by actual OST, audio production, vocals, and voice acting — "
    "never confuse plot drama (losing an audition, stage fright) with poor sound quality. "
    "Write 'pros' and 'cons' concisely in Russian (max 3 each, grounded strictly in that anime's reviews). "
    "Return ONLY valid JSON matching exactly: "
    '{"results":{"<mal_id>":{"aspects":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null},'
    '"pros":[string],"cons":[string],"confidence":"high"|"medium"|"low"}}}'
)

_save_lock = threading.Lock()


def _sanitize_entry(parsed: Dict[str, Any], model: str) -> Dict[str, Any]:
    raw_asp = parsed.get("aspects") or {}
    clean_asp: Dict[str, Optional[float]] = {}
    for k in ("plot", "animation", "sound", "characters", "pacing"):
        v = raw_asp.get(k)
        if v is None:
            clean_asp[k] = None
        else:
            fv = float(v)
            clean_asp[k] = round(max(1.0, min(10.0, fv)), 2)
    return {
        "aspects": clean_asp,
        "pros": [str(x).strip()[:140] for x in (parsed.get("pros") or []) if str(x).strip()][:3],
        "cons": [str(x).strip()[:140] for x in (parsed.get("cons") or []) if str(x).strip()][:3],
        "confidence": str(parsed.get("confidence") or "high"),
        "model": model,
    }


def _load_dotenv() -> None:
    env_path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


def _load_keys() -> tuple[str, str, List[str]]:
    if os.environ.get("GROQ_API_KEYS"):
        keys = [k.strip() for k in os.environ["GROQ_API_KEYS"].split(",") if k.strip()]
        if keys:
            return "https://api.groq.com/openai/v1/chat/completions", os.environ.get("LLM_MODEL", "qwen/qwen3.8-27b"), keys
    if os.environ.get("GROQ_API_KEY"):
        return "https://api.groq.com/openai/v1/chat/completions", os.environ.get("LLM_MODEL", "qwen/qwen3.8-27b"), [os.environ["GROQ_API_KEY"]]
    if os.environ.get("OPENAI_API_KEY"):
        return "https://api.openai.com/v1/chat/completions", os.environ.get("LLM_MODEL", "gpt-4o-mini"), [os.environ["OPENAI_API_KEY"]]
    if os.environ.get("OPENROUTER_API_KEY"):
        return "https://openrouter.ai/api/v1/chat/completions", os.environ.get("LLM_MODEL", "google/gemini-2.0-flash-001"), [os.environ["OPENROUTER_API_KEY"]]
    if os.environ.get("OLLAMA_MODEL"):
        return "http://127.0.0.1:11434/v1/chat/completions", os.environ["OLLAMA_MODEL"], ["ollama"]
    return "", "", []


def _call_one(url: str, model: str, api_key: str, user_prompt: str) -> Dict[str, Any]:
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 380,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "animetop/1.3",
    }
    for attempt in range(5):
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                resp = json.loads(r.read().decode("utf-8"))
            text = resp["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", text, re.S)
            parsed = json.loads(m.group(0) if m else text)
            raw_asp = parsed.get("aspects") or {}
            clean_asp: Dict[str, Optional[float]] = {}
            for k in ("plot", "animation", "sound", "characters", "pacing"):
                v = raw_asp.get(k)
                if v is None:
                    clean_asp[k] = None
                else:
                    fv = float(v)
                    clean_asp[k] = round(max(1.0, min(10.0, fv)), 2)
            return {
                "aspects": clean_asp,
                "pros": [str(x).strip()[:140] for x in (parsed.get("pros") or []) if str(x).strip()][:3],
                "cons": [str(x).strip()[:140] for x in (parsed.get("cons") or []) if str(x).strip()][:3],
                "confidence": str(parsed.get("confidence") or "high"),
                "model": model,
            }
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = 6.0 + attempt * 6.0
                time.sleep(wait_s)
                continue
            if he.code in (500, 502, 503, 504):
                time.sleep(3.0 + attempt * 3.0)
                continue
            raise
        except Exception:
            if attempt >= 4:
                raise
            time.sleep(2.5 + attempt * 2.5)
    raise RuntimeError("Exceeded retry budget")


def _call_batch(
    url: str,
    model: str,
    api_key: str,
    user_prompt: str,
    expected_ids: List[str],
    max_tokens: int = 1100,
) -> tuple[Dict[str, Dict[str, Any]], Dict[str, str]]:
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": BATCH_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "animetop/1.3",
    }
    for attempt in range(5):
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=75) as r:
                hdrs = {k.lower(): v for k, v in r.headers.items()}
                resp = json.loads(r.read().decode("utf-8"))
            text = resp["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", text, re.S)
            parsed = json.loads(m.group(0) if m else text)
            results_obj = parsed.get("results") if isinstance(parsed.get("results"), dict) else parsed
            out: Dict[str, Dict[str, Any]] = {}
            for mid in expected_ids:
                ent = results_obj.get(mid) if isinstance(results_obj, dict) else None
                if isinstance(ent, dict) and isinstance(ent.get("aspects"), dict):
                    out[mid] = _sanitize_entry(ent, model)
            if not out:
                raise ValueError(f"Batch returned 0 valid entries for {expected_ids}")
            return out, hdrs
        except urllib.error.HTTPError as he:
            hdrs = {k.lower(): v for k, v in he.headers.items()}
            if he.code == 429:
                retry_after = float(hdrs.get("retry-after") or 0)
                rem_req = hdrs.get("x-ratelimit-remaining-requests")
                if rem_req == "0" or retry_after > 180:
                    raise RuntimeError(
                        f"Daily RPD exhausted (rem={rem_req}, reset={hdrs.get('x-ratelimit-reset-requests')}, retry={retry_after}s)"
                    ) from he
                wait_s = max(retry_after + 1.5, 10.0 + attempt * 8.0)
                time.sleep(min(wait_s, 65.0))
                continue
            if he.code in (500, 502, 503, 504):
                time.sleep(4.0 + attempt * 4.0)
                continue
            raise
        except Exception:
            if attempt >= 4:
                raise
            time.sleep(3.0 + attempt * 3.0)
    raise RuntimeError("Exceeded batch retry budget")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def _save_cache(cache: Dict[str, Any]) -> None:
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CACHE_PATH)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--batch-size", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    url, model, keys = _load_keys()
    if args.dry_run or not keys:
        print(f"LLM ABSA ready: {bool(keys)} | model={model or 'none'} | keys={len(keys)}")
        sys.exit(0 if args.dry_run else 1)

    cache: Dict[str, Any] = _load_json(CACHE_PATH, {})
    rev_map: Dict[str, List[str]] = {}
    for ent in _load_json(REV_PATH, []):
        mid = str(ent.get("mal_id") or ent.get("id") or "")
        txts = [str(r.get("text") or "")[:650] for r in (ent.get("reviews") or [])[:8] if r.get("text")]
        if mid and txts:
            rev_map[mid] = txts
    for mid, ent in _load_json(HIST_REV_PATH, {}).items():
        if mid not in rev_map and isinstance(ent, dict):
            txts = [str(r.get("text") or "")[:650] for r in (ent.get("reviews") or [])[:8] if r.get("text")]
            if txts:
                rev_map[mid] = txts

    seen: set[str] = set()
    targets: List[Dict[str, Any]] = []
    paths = [os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")]
    paths += sorted(p for p in glob.glob(os.path.join(BASE_DIR, "public", "data", "collections", "*.json")) if not p.endswith("all_time_top100.json"))
    for p in paths:
        for it in _load_json(p, []):
            mid = str(it.get("mal_id") or it.get("id") or "")
            if mid.isdigit() and mid not in seen and mid not in cache and mid in rev_map:
                seen.add(mid)
                targets.append({
                    "mal_id": mid,
                    "title": str(it.get("en") or mid),
                    "genres": it.get("genres") or [],
                    "mal_score": it.get("mal_score"),
                })
    if args.limit > 0:
        targets = targets[: args.limit]

    batch_size = max(1, int(args.batch_size))
    print(f"Processing {len(targets)} titles (batch_size={batch_size}) with {len(keys)} concurrent key(s), model={model}, already cached={len(cache)}...")
    if not targets:
        print("Nothing pending!")
        return

    done_cnt = 0
    err_cnt = 0
    exhausted_keys = 0

    def _build_batch_prompt(batch: List[Dict[str, Any]]) -> str:
        per_title_char_limit = 1650 if len(batch) >= 3 else 2600
        sections = []
        for t in batch:
            revs_clean = [txt[:430] for txt in rev_map[t["mal_id"]][:5]]
            revs_block = "\n---\n".join(revs_clean)[:per_title_char_limit]
            sections.append(
                f"=== MAL_ID: {t['mal_id']} | Anime: {t['title']} | Genres: {', '.join(t['genres'])} | Ref MAL: {t['mal_score']} ===\n"
                f"{revs_block}"
            )
        return "\n\n".join(sections)

    batches = [targets[i : i + batch_size] for i in range(0, len(targets), batch_size)]

    def worker(slot_idx: int, key_batches: List[List[Dict[str, Any]]]) -> None:
        nonlocal done_cnt, err_cnt, exhausted_keys
        api_key = keys[slot_idx]
        for batch in key_batches:
            t0 = time.monotonic()
            expected_ids = [t["mal_id"] for t in batch]
            try:
                if len(batch) == 1:
                    t = batch[0]
                    revs_block = "\n---\n".join(rev_map[t["mal_id"]])[:3800]
                    prompt = (
                        f"Anime: {t['title']} | Genres: {', '.join(t['genres'])} | Reference MAL Score: {t['mal_score']}\n"
                        f"Reviews:\n---\n{revs_block}"
                    )
                    res_map = {t["mal_id"]: _call_one(url, model, api_key, prompt)}
                    rem_info = ""
                else:
                    prompt = _build_batch_prompt(batch)
                    res_map, hdrs = _call_batch(
                        url,
                        model,
                        api_key,
                        prompt,
                        expected_ids,
                        max_tokens=min(1800, 380 * len(batch)),
                    )
                    rem_info = f" | rem={hdrs.get('x-ratelimit-remaining-requests', '?')}"
                with _save_lock:
                    for mid, res in res_map.items():
                        cache[mid] = res
                        done_cnt += 1
                    missing_ids = [mid for mid in expected_ids if mid not in res_map]
                    if missing_ids:
                        err_cnt += len(missing_ids)
                        print(f"  [key#{slot_idx + 1}] partial batch missing={missing_ids}", flush=True)
                    _save_cache(cache)
                    sample_mid = next(iter(res_map))
                    print(
                        f"  [key#{slot_idx + 1}] Progress: {done_cnt}/{len(targets)} ok (errs={err_cnt}){rem_info} | "
                        f"batch={len(res_map)}/{len(batch)} | sample={sample_mid} {res_map[sample_mid]['aspects']}",
                        flush=True,
                    )
            except Exception as exc:
                msg = str(exc)
                with _save_lock:
                    err_cnt += len(batch)
                    print(f"  [key#{slot_idx + 1}] ERR batch={expected_ids}: {msg}", flush=True)
                    if "Daily RPD exhausted" in msg:
                        exhausted_keys += 1
                        return
            # Space requests per key (~20s for batch>=3, ~6.5s for single) to respect 8K TPM cleanly
            min_spacing = 20.0 if len(batch) >= 3 else 13.0 if len(batch) == 2 else 6.5
            elapsed = time.monotonic() - t0
            if elapsed < min_spacing:
                time.sleep(min_spacing - elapsed)

    # Shard batches evenly across all keys
    buckets: List[List[List[Dict[str, Any]]]] = [[] for _ in range(len(keys))]
    for i, b in enumerate(batches):
        buckets[i % len(keys)].append(b)

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(keys)) as pool:
        futs = [pool.submit(worker, i, b) for i, b in enumerate(buckets) if b]
        for f in futs:
            f.result()

    _save_cache(cache)
    print(f"Done! New LLM ABSA entries: {done_cnt}, errors: {err_cnt}, exhausted_keys: {exhausted_keys}, total cached: {len(cache)}.")


if __name__ == "__main__":
    main()
