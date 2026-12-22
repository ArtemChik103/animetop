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
            if he.code in (429, 500, 502, 503, 504) and attempt < 4:
                time.sleep(3.0 * (attempt + 1))
                continue
            raise
        except Exception:
            if attempt >= 4:
                raise
            time.sleep(2.5 * (attempt + 1))
    return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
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
    print(f"Translating ABSA summaries to EN: already={len(en_cache)}, pending={len(pending)}")
    if not pending:
        return

    bs = max(1, args.batch_size)
    for i in range(0, len(pending), bs):
        batch = pending[i : i + bs]
        res = _translate_batch(api_key, batch)
        for r in batch:
            mid = r["id"]
            if mid in res:
                en_cache[mid] = res[mid]
        EN_CACHE_PATH.write_text(json.dumps(en_cache, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  Batch {i // bs + 1}/{(len(pending) + bs - 1) // bs}: +{len(res)}/{len(batch)} (total EN={len(en_cache)})", flush=True)
        time.sleep(0.4)

    print(f"DONE! Total EN translations in {EN_CACHE_PATH.name}: {len(en_cache)}")


if __name__ == "__main__":
    main()
