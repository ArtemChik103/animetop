"""
Batch-translate Russian ABSA why_loved and main_complaint summaries into natural concise English
via gemini-3.5-flash-lite -> data/absa_en_cache.json (resumable, preserves Russian ground truth).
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
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
ABSA_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
EN_CACHE_PATH = BASE_DIR / "data" / "absa_en_cache.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

SYSTEM_PROMPT = (
    "You translate short Russian anime review summaries into crisp, natural English (1 concise sentence each). "
    "Do NOT invent facts or add commentary. Return empty string if input is empty. "
    'Return ONLY valid JSON: {"results":{"<mal_id>":{"why_loved_en":string,"main_complaint_en":string}}}'
)


def _load_dotenv() -> None:
    env_p = BASE_DIR / ".env"
    if not env_p.exists():
        return
    for line in env_p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _translate_batch(api_key: str, rows: List[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    payload_in = {r["id"]: {"why_loved": r["why_loved"], "main_complaint": r["main_complaint"]} for r in rows}
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": json.dumps(payload_in, ensure_ascii=False)}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    for attempt in range(5):
        req = urllib.request.Request(GEMINI_URL, data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = resp["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            results = parsed.get("results") if isinstance(parsed.get("results"), dict) else parsed
            out: Dict[str, Dict[str, str]] = {}
            for mid, ent in results.items():
                if isinstance(ent, dict):
                    out[str(mid)] = {
                        "why_loved_en": str(ent.get("why_loved_en") or "").strip()[:240],
                        "main_complaint_en": str(ent.get("main_complaint_en") or "").strip()[:240],
                    }
            return out
        except urllib.error.HTTPError as he:
            if he.code == 429:
                err_body = he.read().decode("utf-8", "ignore")[:260]
                if "perday" in err_body.lower() or "requests per day" in err_body.lower():
                    raise RuntimeError(f"Gemini daily quota exhausted (500 RPD free tier): {err_body}") from he
                if attempt < 4:
                    time.sleep(4.0 * (attempt + 1))
                    continue
            if he.code in (500, 502, 503, 504) and attempt < 4:
                time.sleep(3.0 * (attempt + 1))
                continue
            raise
        except Exception:
            if attempt >= 4:
                raise
            time.sleep(2.5 * (attempt + 1))
    return {}


def _load_groq_keys() -> List[str]:
    raw = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    keys = [k.strip() for k in raw.split(",") if k.strip()]
    single = os.environ.get("GROQ_API_KEY", "").strip()
    if single and single not in keys:
        keys.append(single)
    return keys


def _translate_batch_groq(api_key: str, model: str, rows: List[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    payload_in = {r["id"]: {"why_loved": r["why_loved"], "main_complaint": r["main_complaint"]} for r in rows}
    url = os.environ.get("ABSA_LLM_BASE_URL", "https://api.groq.com/openai/v1/chat/completions").strip()
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": min(960, 110 * len(rows) + 120),
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(payload_in, ensure_ascii=False)},
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "AnimeTop/1.13",
    }
    for attempt in range(4):
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=75) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = resp["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            results = parsed.get("results") if isinstance(parsed.get("results"), dict) else parsed
            out: Dict[str, Dict[str, str]] = {}
            for mid, ent in results.items():
                if isinstance(ent, dict):
                    out[str(mid)] = {
                        "why_loved_en": str(ent.get("why_loved_en") or "").strip()[:240],
                        "main_complaint_en": str(ent.get("main_complaint_en") or "").strip()[:240],
                    }
            return out
        except urllib.error.HTTPError as he:
            if he.code in (429, 500, 502, 503, 504) and attempt < 3:
                ra = float(he.headers.get("retry-after") or 0)
                time.sleep(min(65.0, max(ra + 1.5, 4.0 * (attempt + 1))))
                continue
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=0, help="0 = provider safe max (50 for Gemini, 8 for Groq OTPM=1000)")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--provider", choices=["gemini", "groq"], default="gemini")
    args = parser.parse_args()

    groq_keys: List[str] = []
    groq_model = os.environ.get("ABSA_LLM_MODEL", "qwen/qwen3.8-27b").strip()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if args.provider == "groq":
        groq_keys = _load_groq_keys()
        if not groq_keys:
            print("GROQ_API_KEYS/GROQ_API_KEY missing in .env", file=sys.stderr)
            sys.exit(1)
    elif not api_key:
        print("GEMINI_API_KEY missing in .env", file=sys.stderr)
        sys.exit(1)

    absa: Dict[str, Any] = json.loads(ABSA_PATH.read_text(encoding="utf-8"))
    en_cache: Dict[str, Dict[str, str]] = json.loads(EN_CACHE_PATH.read_text(encoding="utf-8")) if EN_CACHE_PATH.exists() else {}
    cat_ids = {str(x.get("mal_id") or x.get("id")) for x in json.loads(CATALOG_PATH.read_text(encoding="utf-8"))}

    pending: List[Dict[str, str]] = []
    for mid, ent in absa.items():
        if not isinstance(ent, dict) or mid in en_cache:
            continue
        if mid not in cat_ids:
            continue
        wl = str(ent.get("why_loved") or "").strip()
        mc = str(ent.get("main_complaint") or "").strip()
        if not wl and not mc:
            continue
        pending.append({"id": mid, "why_loved": wl, "main_complaint": mc})

    if args.limit > 0:
        pending = pending[: args.limit]
    bs = max(1, args.batch_size) if args.batch_size > 0 else (8 if args.provider == "groq" else 50)
    print(f"Translating ABSA summaries to EN ({args.provider}, batch_size={bs}): already={len(en_cache)}, pending={len(pending)}")
    if not pending:
        return

    exhausted_groq = False
    for i in range(0, len(pending), bs):
        batch = pending[i : i + bs]
        if args.provider == "groq":
            res = {}
            for offset in range(len(groq_keys)):
                k = groq_keys[((i // bs) + offset) % len(groq_keys)]
                try:
                    res = _translate_batch_groq(k, groq_model, batch)
                    break
                except urllib.error.HTTPError as he:
                    if he.code == 429 and offset + 1 < len(groq_keys):
                        continue
                    print(f"  Groq rate-limited (HTTP {he.code}); stopping cleanly at total EN={len(en_cache)}", flush=True)
                    exhausted_groq = True
                    break
            if exhausted_groq:
                break
        else:
            try:
                res = _translate_batch(api_key, batch)
            except RuntimeError as exc:
                if "daily quota exhausted" in str(exc).lower():
                    print(f"  {exc}; stopping cleanly at total EN={len(en_cache)}", flush=True)
                    break
                raise
        for r in batch:
            mid = r["id"]
            if mid in res:
                en_cache[mid] = res[mid]
        tmp_en = EN_CACHE_PATH.with_suffix(".json.tmp")
        tmp_en.write_text(json.dumps(en_cache, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_en, EN_CACHE_PATH)
        print(f"  Batch {i // bs + 1}/{(len(pending) + bs - 1) // bs}: +{len(res)}/{len(batch)} (total EN={len(en_cache)})", flush=True)
        time.sleep((61.0 / max(1, len(groq_keys))) if args.provider == "groq" else 1.0)

    print(f"DONE! Total EN translations in {EN_CACHE_PATH.name}: {len(en_cache)}")


if __name__ == "__main__":
    main()
