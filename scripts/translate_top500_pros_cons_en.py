"""
Translate Russian pros/cons bullets for All-Time Top-500 anime into concise natural English
via gemini-3.5-flash-lite -> data/pros_cons_en_cache.json (resumable, zero Russian mutation).
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
TOP_PATH = BASE_DIR / "public" / "data" / "collections" / "all_time_top100.json"
OUT_PATH = BASE_DIR / "data" / "pros_cons_en_cache.json"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
SYSTEM_PROMPT = (
    "Translate short Russian anime pros/cons bullet points into crisp, natural English. "
    "Preserve exact count and meaning; do not invent facts or add commentary. "
    'Return ONLY valid JSON: {"results":{"<mal_id>":{"pros_en":[string],"cons_en":[string]}}}'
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


def _translate_batch_groq(groq_key: str, rows: List[Dict[str, Any]], model: str = "openai/gpt-oss-120b") -> Dict[str, Dict[str, List[str]]]:
    payload_in = {r["id"]: {"pros": r["pros"], "cons": r["cons"]} for r in rows}
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 3500,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(payload_in, ensure_ascii=False)},
        ],
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {groq_key}", "User-Agent": "AnimeTop/1.44"},
    )
    with urllib.request.urlopen(req, timeout=65) as r:
        txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    parsed = json.loads(m.group(0) if m else txt)
    return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}


def _load_groq_keys() -> List[str]:
    raw = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    keys = [k.strip().strip('"').strip("'") for k in raw.split(",") if k.strip().strip('"').strip("'")]
    single = os.environ.get("GROQ_API_KEY", "").strip().strip('"').strip("'")
    if single and single not in keys:
        keys.append(single)
    return keys


def _translate_batch(api_key: str, groq_keys: List[str], rows: List[Dict[str, Any]], gk_idx: int) -> Dict[str, Dict[str, List[str]]]:
    payload_in = {r["id"]: {"pros": r["pros"], "cons": r["cons"]} for r in rows}
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": json.dumps(payload_in, ensure_ascii=False)}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    req = urllib.request.Request(
        GEMINI_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=65) as r:
                txt = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except Exception as exc:
            print(f"    [gemini retry {attempt+1}] {exc}", flush=True)
            time.sleep(2.0 * (attempt + 1))
    # Fallback to Groq openai/gpt-oss-120b split into chunks of 10
    if groq_keys:
        out: Dict[str, Dict[str, List[str]]] = {}
        for j in range(0, len(rows), 10):
            sub = rows[j : j + 10]
            for att in range(len(groq_keys)):
                gk = groq_keys[(gk_idx + j + att) % len(groq_keys)]
                try:
                    out.update(_translate_batch_groq(gk, sub))
                    break
                except Exception as gexc:
                    print(f"    [groq retry] {gexc}", flush=True)
                    time.sleep(2.0)
        return out
    return {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY missing; skipping pros/cons EN translation.")
        return

    cache: Dict[str, Dict[str, List[str]]] = json.loads(OUT_PATH.read_text(encoding="utf-8")) if OUT_PATH.exists() else {}
    top_items = json.loads(TOP_PATH.read_text(encoding="utf-8"))
    pending: List[Dict[str, Any]] = []
    for it in top_items:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if not mid or mid in cache:
            continue
        pros = [str(x).strip() for x in (it.get("pros") or []) if str(x).strip()]
        cons = [str(x).strip() for x in (it.get("cons") or []) if str(x).strip()]
        if pros or cons:
            pending.append({"id": mid, "pros": pros[:3], "cons": cons[:3]})

    print(f"Top-500 pros/cons EN: cached={len(cache)}, pending={len(pending)}", flush=True)
    groq_keys = _load_groq_keys()
    bs = 20
    for i in range(0, len(pending), bs):
        batch = pending[i : i + bs]
        res = _translate_batch(api_key, groq_keys, batch, i // bs)
        added = 0
        for row in batch:
            ent = res.get(row["id"])
            if isinstance(ent, dict):
                pe = [str(x).strip()[:160] for x in (ent.get("pros_en") or []) if str(x).strip()][:3]
                ce = [str(x).strip()[:160] for x in (ent.get("cons_en") or []) if str(x).strip()][:3]
                if pe or ce:
                    cache[row["id"]] = {"pros_en": pe, "cons_en": ce}
                    added += 1
        tmp = str(OUT_PATH) + ".tmp"
        Path(tmp).write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, OUT_PATH)
        print(f"  Batch {i//bs+1}/{(len(pending)+bs-1)//bs}: +{added}/{len(batch)} (cached={len(cache)})", flush=True)
        if i + bs < len(pending):
            time.sleep(0.8)
    print(f"[OK] Saved {len(cache)} pros_en/cons_en entries -> {OUT_PATH.name}", flush=True)


if __name__ == "__main__":
    main()
