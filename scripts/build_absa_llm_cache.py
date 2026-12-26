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
import gzip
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
AL_SUPP_REV_PATH = os.path.join(BASE_DIR, "data", "anilist_reviews_supplement.json")
JIKAN_SUPP_REV_PATH = os.path.join(BASE_DIR, "data", "jikan_reviews_supplement.json")

SYSTEM_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Return null for an axis if reviews do NOT meaningfully discuss it. "
    "For Music-genre anime, judge 'sound' strictly by actual OST, audio production, vocals, and voice acting — "
    "never confuse plot drama (losing an audition, stage fright) with poor sound quality. "
    "Write 'pros' and 'cons' concisely in Russian (max 3 each, grounded strictly in the reviews). "
    "Also provide 'why_loved' (1 short Russian sentence), 'main_complaint' (1 short Russian sentence or ''), "
    "and 'similar_to' (list of up to 3 anime titles mentioned or closely matching in tone). "
    "Return ONLY valid JSON: "
    '{"aspects":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null},'
    '"pros":[string],"cons":[string],"why_loved":string,"main_complaint":string,"similar_to":[string],"confidence":"high"|"medium"|"low"}'
)

BATCH_SYSTEM_PROMPT = (
    "You are an objective anime critic scoring aspects for EACH anime in the batch strictly from its own real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Return null for an axis if reviews do NOT meaningfully discuss it. "
    "For Music-genre anime, judge 'sound' strictly by actual OST, audio production, vocals, and voice acting — "
    "never confuse plot drama (losing an audition, stage fright) with poor sound quality. "
    "Write 'pros' and 'cons' concisely in Russian (max 3 each, grounded strictly in that anime's reviews). "
    "Also include 'why_loved', 'main_complaint' (concise Russian strings), and 'similar_to' (up to 3 strings). "
    "Return ONLY valid JSON matching exactly: "
    '{"results":{"<mal_id>":{"aspects":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null},'
    '"pros":[string],"cons":[string],"why_loved":string,"main_complaint":string,"similar_to":[string],"confidence":"high"|"medium"|"low"}}}'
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
    out: Dict[str, Any] = {
        "aspects": clean_asp,
        "pros": [str(x).strip()[:140] for x in (parsed.get("pros") or []) if str(x).strip()][:3],
        "cons": [str(x).strip()[:140] for x in (parsed.get("cons") or []) if str(x).strip()][:3],
        "confidence": str(parsed.get("confidence") or "high"),
        "model": model,
    }
    why_loved = str(parsed.get("why_loved") or "").strip()[:220]
    main_complaint = str(parsed.get("main_complaint") or "").strip()[:220]
    similar_to = [str(x).strip()[:80] for x in (parsed.get("similar_to") or []) if str(x).strip()][:3]
    if why_loved:
        out["why_loved"] = why_loved
    if main_complaint:
        out["main_complaint"] = main_complaint
    if similar_to:
        out["similar_to"] = similar_to
    return out


def select_balanced_reviews(reviews: List[Dict[str, Any]], max_chars: int = 650) -> List[str]:
    """
    Balanced review sampling: picks up to 2 highest-rated, 2 lowest-rated (critical),
    and 2 most helpful reviews (deduplicated) to eliminate early/positive ordering bias.
    """
    usable = [
        r for r in (reviews or [])
        if isinstance(r, dict) and str(r.get("text") or "").strip()
    ]
    if not usable:
        return []

    def _score(r: Dict[str, Any]) -> float:
        v = r.get("score") if r.get("score") is not None else r.get("rating")
        try:
            return float(v) if v is not None else 7.0
        except (TypeError, ValueError):
            return 7.0

    def _helpful(r: Dict[str, Any]) -> int:
        if r.get("is_funny_dominated"):
            return 0
        rx = r.get("reactions")
        if isinstance(rx, dict):
            meme = max(0, int(rx.get("funny") or 0)) + max(0, int(rx.get("confusing") or 0))
            substantive = (
                max(0, int(rx.get("nice") or 0))
                + max(0, int(rx.get("love_it") or 0))
                + max(0, int(rx.get("informative") or 0))
                + max(0, int(rx.get("well_written") or 0))
                + max(0, int(rx.get("creative") or 0))
            )
            if (meme + substantive) >= 10 and meme > substantive:
                return 0
            return substantive
        v = r.get("helpful_count") if r.get("helpful_count") is not None else r.get("upvotes")
        try:
            return int(v or 0)
        except (TypeError, ValueError):
            return 0

    pos = sorted(usable, key=_score, reverse=True)[:2]
    crit = sorted(usable, key=_score)[:2]
    hlp = sorted(usable, key=_helpful, reverse=True)[:2]

    picked: List[str] = []
    seen_sigs: set[str] = set()
    for r in pos + crit + hlp + usable:
        txt = str(r.get("text") or "").strip()
        sig = txt[:60].lower()
        if sig in seen_sigs:
            continue
        seen_sigs.add(sig)
        sc_lbl = f"[{_score(r):.0f}/10] " if (r.get("score") is not None or r.get("rating") is not None) else ""
        picked.append((sc_lbl + txt)[:max_chars])
        if len(picked) >= 6:
            break
    return picked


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
            return _sanitize_entry(parsed, model)
        except urllib.error.HTTPError as he:
            if he.code == 429:
                wait_s = min(4.0 + attempt * 4.0, 20.0)
                time.sleep(wait_s)
                continue
            if he.code in (500, 502, 503, 504):
                if attempt >= 2:
                    raise
                time.sleep(2.0 + attempt * 2.0)
                continue
            raise
        except Exception:
            if attempt >= 2:
                raise
            time.sleep(1.5 + attempt * 1.5)
    raise RuntimeError("Exceeded retry budget")


def _parse_reset_seconds(raw: Optional[str]) -> float:
    """Parse Groq rate-limit reset strings like '15.907s', '172ms', '1m2.5s'."""
    if not raw:
        return 0.0
    s = raw.strip().lower()
    total = 0.0
    for val, unit in re.findall(r"(\d+(?:\.\d+)?)(ms|s|m|h)", s):
        fv = float(val)
        if unit == "ms":
            total += fv / 1000.0
        elif unit == "s":
            total += fv
        elif unit == "m":
            total += fv * 60.0
        elif unit == "h":
            total += fv * 3600.0
    return total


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
    last_err = ""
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
                reset_tok = _parse_reset_seconds(hdrs.get("x-ratelimit-reset-tokens"))
                rem_req = hdrs.get("x-ratelimit-remaining-requests")
                rem_tok = hdrs.get("x-ratelimit-remaining-tokens")
                err_body = he.read().decode("utf-8", "ignore")[:320]
                last_err = f"HTTP 429 rem_req={rem_req} rem_tok={rem_tok} retry={retry_after:.1f}s reset_tok={reset_tok:.1f}s | {err_body[:140]}"
                if rem_req == "0" or retry_after > 180:
                    raise RuntimeError(
                        f"Daily RPD exhausted (rem={rem_req}, reset={hdrs.get('x-ratelimit-reset-requests')}, retry={retry_after}s)"
                    ) from he
                is_hard_otpm = (
                    "exceed the enforced limit" in err_body.lower()
                    or ("please try again in" not in err_body.lower() and hdrs.get("x-should-retry", "").lower() == "false")
                )
                if is_hard_otpm:
                    raise RuntimeError(f"Non-retryable Groq limit: {err_body}") from he
                m_try = re.search(r"try again in\s+([0-9.]+(?:ms|s|m))", err_body, re.I)
                body_wait = _parse_reset_seconds(m_try.group(1)) if m_try else 0.0
                wait_s = max(retry_after, reset_tok, body_wait, 8.0 + attempt * 6.0) + 1.5
                time.sleep(min(wait_s, 65.0))
                continue
            last_err = f"HTTP {he.code}"
            if he.code in (500, 502, 503, 504):
                if attempt >= 2:
                    raise
                time.sleep(2.5 + attempt * 2.5)
                continue
            raise
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {exc}"
            if attempt >= 2:
                raise
            time.sleep(2.0 + attempt * 2.0)
    raise RuntimeError(f"Exceeded batch retry budget ({last_err})")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    gz = path + ".gz"
    if os.path.exists(gz):
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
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
    parser.add_argument("--batch-size", type=int, default=3, help="Max safe for Groq qwen/qwen3.8-27b OTPM=1000 (~262 output tok/title)")
    parser.add_argument("--no-ref-mal", action="store_true", help="Omit reference MAL score from prompt to prevent anchoring")
    parser.add_argument("--reanalyze-top", type=int, default=0, help="Force re-analyze top N cached titles with balanced sampling")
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
        txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=650)
        if mid and txts:
            rev_map[mid] = txts
    for mid, ent in _load_json(HIST_REV_PATH, {}).items():
        if mid not in rev_map and isinstance(ent, dict):
            txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=650)
            if txts:
                rev_map[mid] = txts
    jikan_supp = _load_json(JIKAN_SUPP_REV_PATH, {})
    if isinstance(jikan_supp, dict):
        for mid, revs in jikan_supp.items():
            if mid not in rev_map and isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=650)
                if txts:
                    rev_map[mid] = txts
    al_supp = _load_json(AL_SUPP_REV_PATH, {})
    al_by_mal = al_supp.get("reviews_by_mal") if isinstance(al_supp, dict) else {}
    if isinstance(al_by_mal, dict):
        for mid, revs in al_by_mal.items():
            if mid not in rev_map and isinstance(revs, list):
                txts = select_balanced_reviews(revs, max_chars=650)
                if txts:
                    rev_map[mid] = txts

    seen: set[str] = set()
    targets: List[Dict[str, Any]] = []
    paths = [os.path.join(BASE_DIR, "public", "data", "collections", "all_time_top100.json")]
    paths += sorted(p for p in glob.glob(os.path.join(BASE_DIR, "public", "data", "collections", "*.json")) if not p.endswith("all_time_top100.json"))
    reanalyze_remaining = max(0, int(args.reanalyze_top))
    for p in paths:
        for it in _load_json(p, []):
            mid = str(it.get("mal_id") or it.get("id") or "")
            if not mid.isdigit() or mid in seen or mid not in rev_map:
                continue
            is_cached = mid in cache
            if is_cached:
                existing = cache[mid]
                already_balanced = isinstance(existing, dict) and existing.get("sampling") == "balanced_v2"
                if reanalyze_remaining <= 0 or already_balanced:
                    continue
                reanalyze_remaining -= 1
            seen.add(mid)
            targets.append({
                "mal_id": mid,
                "title": str(it.get("en") or mid),
                "genres": it.get("genres") or [],
                "mal_score": None if args.no_ref_mal else it.get("mal_score"),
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
        n_b = len(batch)
        per_title_char_limit = 1150 if n_b >= 5 else 1650 if n_b >= 3 else 2600
        per_rev_char_limit = 300 if n_b >= 5 else 430
        sections = []
        for t in batch:
            revs_clean = [txt[:per_rev_char_limit] for txt in rev_map[t["mal_id"]][:6]]
            revs_block = "\n---\n".join(revs_clean)[:per_title_char_limit]
            ref_part = f" | Ref MAL: {t['mal_score']}" if t["mal_score"] is not None else ""
            sections.append(
                f"=== MAL_ID: {t['mal_id']} | Anime: {t['title']} | Genres: {', '.join(t['genres'])}{ref_part} ===\n"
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
                rem_info = ""
                post_hdrs: Dict[str, str] = {}
                if len(batch) == 1:
                    t = batch[0]
                    revs_block = "\n---\n".join(rev_map[t["mal_id"]])[:3800]
                    ref_part = f" | Reference MAL Score: {t['mal_score']}" if t["mal_score"] is not None else ""
                    prompt = (
                        f"Anime: {t['title']} | Genres: {', '.join(t['genres'])}{ref_part}\n"
                        f"Reviews:\n---\n{revs_block}"
                    )
                    res_map = {t["mal_id"]: _call_one(url, model, api_key, prompt)}
                else:
                    prompt = _build_batch_prompt(batch)
                    res_map, post_hdrs = _call_batch(
                        url,
                        model,
                        api_key,
                        prompt,
                        expected_ids,
                        max_tokens=980 if len(batch) >= 3 else min(980, 420 * len(batch)),
                    )
                    rem_info = f" | rem={post_hdrs.get('x-ratelimit-remaining-requests', '?')} tok={post_hdrs.get('x-ratelimit-remaining-tokens', '?')}"
                with _save_lock:
                    for mid, res in res_map.items():
                        res["sampling"] = "balanced_v2"
                        if args.no_ref_mal:
                            res["ref_mal_omitted"] = True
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
            # Header-driven TPM/OTPM pacing (Groq enforces 8K TPM and 1K OTPM per key)
            needed_tok = 3200 if len(batch) >= 3 else 2000
            rem_tok_s = post_hdrs.get("x-ratelimit-remaining-tokens")
            reset_tok_s = _parse_reset_seconds(post_hdrs.get("x-ratelimit-reset-tokens"))
            # Groq enforces 1K OTPM sliding 60s window; 61s spacing guarantees Used=0 per batch=3 request
            min_spacing = 61.0 if len(batch) >= 3 else 34.0 if len(batch) == 2 else 18.0
            elapsed = time.monotonic() - t0
            wait_needed = max(0.0, min_spacing - elapsed)
            if rem_tok_s is not None and rem_tok_s.isdigit() and int(rem_tok_s) < needed_tok and reset_tok_s > 0:
                wait_needed = max(wait_needed, min(65.0, reset_tok_s + 1.5))
            if wait_needed > 0:
                time.sleep(wait_needed)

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
