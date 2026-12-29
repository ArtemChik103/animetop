"""
Translate:
  1. Reading Edition `main_complaint` (RU -> EN) into `data/reading_complaints_en_cache.json`.
  2. Missing Anime `main_complaint_en` into `data/absa_en_cache.json`.
  3. Expand Anime `pros_en` / `cons_en` from Top-500 up to `--top-n` (default 1500)
     into `data/pros_cons_en_cache.json` (resumable, zero Russian mutation).

Uses gemini-3.5-flash-lite with Groq openai/gpt-oss-120b fallback on 429/503/400.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
READING_PATH = BASE_DIR / "public" / "data" / "reading_catalog.json"
READING_OUT = BASE_DIR / "data" / "reading_complaints_en_cache.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
ALL_COLLECTIONS_DIR = BASE_DIR / "public" / "data" / "collections"
ABSA_EN_PATH = BASE_DIR / "data" / "absa_en_cache.json"
PROS_OUT = BASE_DIR / "data" / "pros_cons_en_cache.json"

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"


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


def _load_groq_keys() -> List[str]:
    raw = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    keys = [k.strip().strip('"').strip("'") for k in raw.split(",") if k.strip().strip('"').strip("'")]
    single = os.environ.get("GROQ_API_KEY", "").strip().strip('"').strip("'")
    if single and single not in keys:
        keys.append(single)
    return keys


def _call_json(sys_prompt: str, payload_in: Dict[str, Any], gemini_key: str, groq_keys: List[str], gk_idx: int) -> Dict[str, Any]:
    if gemini_key:
        body = {
            "systemInstruction": {"parts": [{"text": sys_prompt}]},
            "contents": [{"parts": [{"text": json.dumps(payload_in, ensure_ascii=False)}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }
        req = urllib.request.Request(
            GEMINI_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": gemini_key},
        )
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=65) as r:
                    txt = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
                m = re.search(r"\{.*\}", txt, re.S)
                parsed = json.loads(m.group(0) if m else txt)
                res = parsed.get("results")
                if isinstance(res, dict):
                    return res
            except Exception as exc:
                print(f"    [gemini retry {attempt+1}] {exc}", flush=True)
                time.sleep(2.0 * (attempt + 1))

    if groq_keys:
        keys_list = list(payload_in.items())
        out: Dict[str, Any] = {}
        for j in range(0, len(keys_list), 12):
            sub = dict(keys_list[j : j + 12])
            gk = groq_keys[(gk_idx + j // 12) % len(groq_keys)]
            body = {
                "model": "openai/gpt-oss-120b",
                "temperature": 0.1,
                "max_tokens": 3500,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": json.dumps(sub, ensure_ascii=False)},
                ],
            }
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {gk}", "User-Agent": "AnimeTop/1.45"},
            )
            for att in range(2):
                try:
                    with urllib.request.urlopen(req, timeout=65) as r:
                        txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
                    m = re.search(r"\{.*\}", txt, re.S)
                    parsed = json.loads(m.group(0) if m else txt)
                    if isinstance(parsed.get("results"), dict):
                        out.update(parsed["results"])
                    break
                except Exception as exc:
                    print(f"    [groq retry {att+1}] {exc}", flush=True)
                    time.sleep(2.5)
        return out
    return {}


def _save(path: Path, data: Any) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def _translate_reading_complaints(gemini_key: str, groq_keys: List[str], batch_size: int = 35) -> int:
    rc: List[Dict[str, Any]] = json.loads(READING_PATH.read_text(encoding="utf-8"))
    cache: Dict[str, str] = json.loads(READING_OUT.read_text(encoding="utf-8")) if READING_OUT.exists() else {}
    todo = [
        (str(r["id"]), str(r["main_complaint"]).strip())
        for r in rc
        if str(r.get("main_complaint") or "").strip()
        and any("\u0400" <= ch <= "\u04ff" for ch in str(r.get("main_complaint") or ""))
        and str(r["id"]) not in cache
    ]
    if not todo:
        print(f"[OK] Reading main_complaint_en already complete ({len(cache)} cached).", flush=True)
        return 0
    sys_p = (
        "Translate short Russian manga/novel reader complaints into crisp, natural 1-sentence English. "
        "Preserve exact meaning; do not invent facts or ratings. "
        'Return ONLY valid JSON: {"results":{"<id>":"<english string>"}}'
    )
    print(f"Translating {len(todo)} Reading main_complaint entries (cached={len(cache)})...", flush=True)
    added = 0
    for i in range(0, len(todo), batch_size):
        chunk = dict(todo[i : i + batch_size])
        res = _call_json(sys_p, chunk, gemini_key, groq_keys, i // batch_size)
        ok = 0
        for rid, val in res.items():
            s = str(val or "").strip() if not isinstance(val, dict) else str(val.get("main_complaint_en") or "").strip()
            if s and rid in chunk:
                cache[rid] = s[:260]
                ok += 1
                added += 1
        _save(READING_OUT, cache)
        print(f"  Reading complaints batch {i // batch_size + 1}/{(len(todo) + batch_size - 1) // batch_size}: +{ok}/{len(chunk)}", flush=True)
        time.sleep(0.5)
    return added


def _translate_missing_anime_complaints(gemini_key: str, groq_keys: List[str]) -> int:
    cat: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    en_cache: Dict[str, Any] = json.loads(ABSA_EN_PATH.read_text(encoding="utf-8")) if ABSA_EN_PATH.exists() else {}
    todo: Dict[str, str] = {}
    for it in cat:
        mc = str(it.get("main_complaint") or "").strip()
        mc_en = str(it.get("main_complaint_en") or "").strip()
        mid = str(it.get("mal_id") or it.get("id"))
        if mc and not mc_en:
            todo[mid] = mc
    if not todo:
        print("[OK] Anime main_complaint_en already complete.", flush=True)
        return 0
    sys_p = (
        "Translate short Russian anime viewer complaints into crisp, natural 1-sentence English. "
        'Return ONLY valid JSON: {"results":{"<mal_id>":"<english string>"}}'
    )
    res = _call_json(sys_p, todo, gemini_key, groq_keys, 0)
    added = 0
    for mid, val in res.items():
        s = str(val or "").strip() if not isinstance(val, dict) else str(val.get("main_complaint_en") or "").strip()
        if s and mid in todo:
            ent = dict(en_cache.get(mid) or {})
            ent["main_complaint_en"] = s[:260]
            en_cache[mid] = ent
            added += 1
    _save(ABSA_EN_PATH, en_cache)
    print(f"[OK] Anime missing main_complaint_en: +{added}/{len(todo)}", flush=True)
    return added


def _collect_pros_cons(top_n: int) -> List[Dict[str, Any]]:
    cat: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    ranked_ids = [str(it.get("mal_id") or it.get("id")) for it in cat[:top_n]]
    wanted = set(ranked_ids)
    found: Dict[str, Dict[str, Any]] = {}
    for col_p in sorted(ALL_COLLECTIONS_DIR.glob("*.json")):
        try:
            col = json.loads(col_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        rows = col.get("items") if isinstance(col, dict) else col
        if not isinstance(rows, list):
            continue
        for x in rows:
            mid = str(x.get("mal_id") or x.get("id") or "")
            if mid not in wanted or mid in found:
                continue
            pros = [str(p).strip() for p in (x.get("pros") or []) if str(p).strip()]
            cons = [str(c).strip() for c in (x.get("cons") or []) if str(c).strip()]
            if pros or cons:
                found[mid] = {"id": mid, "pros": pros, "cons": cons}
        if len(found) >= len(wanted):
            break
    return [found[mid] for mid in ranked_ids if mid in found]


def _expand_anime_pros_cons(gemini_key: str, groq_keys: List[str], top_n: int, batch_size: int = 20) -> int:
    cache: Dict[str, Any] = json.loads(PROS_OUT.read_text(encoding="utf-8")) if PROS_OUT.exists() else {}
    rows = _collect_pros_cons(top_n)
    todo = [r for r in rows if r["id"] not in cache]
    if not todo:
        print(f"[OK] Anime pros_en/cons_en already complete for Top-{top_n} ({len(cache)} cached).", flush=True)
        return 0
    sys_p = (
        "Translate short Russian anime pros/cons bullet points into crisp, natural English. "
        "Preserve exact count and meaning; do not invent facts or add commentary. "
        'Return ONLY valid JSON: {"results":{"<mal_id>":{"pros_en":[string],"cons_en":[string]}}}'
    )
    print(f"Expanding Anime pros_en/cons_en: {len(todo)} pending in Top-{top_n} (cached={len(cache)})...", flush=True)
    added = 0
    for i in range(0, len(todo), batch_size):
        chunk = todo[i : i + batch_size]
        payload_in = {r["id"]: {"pros": r["pros"], "cons": r["cons"]} for r in chunk}
        res = _call_json(sys_p, payload_in, gemini_key, groq_keys, i // batch_size)
        ok = 0
        for r in chunk:
            ent = res.get(r["id"])
            if not isinstance(ent, dict):
                continue
            pe = [str(s).strip() for s in (ent.get("pros_en") or []) if str(s).strip()]
            ce = [str(s).strip() for s in (ent.get("cons_en") or []) if str(s).strip()]
            if pe or ce:
                cache[r["id"]] = {"pros_en": pe, "cons_en": ce}
                ok += 1
                added += 1
        _save(PROS_OUT, cache)
        print(f"  Pros/cons batch {i // batch_size + 1}/{(len(todo) + batch_size - 1) // batch_size}: +{ok}/{len(chunk)}", flush=True)
        time.sleep(0.5)
    return added


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=1500)
    ap.add_argument("--skip-pros", action="store_true")
    args = ap.parse_args()

    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_keys = _load_groq_keys()
    if not gem_key and not groq_keys:
        print("WARN: No GEMINI_API_KEY or GROQ_API_KEY found.", flush=True)
        return
    r_add = _translate_reading_complaints(gem_key, groq_keys)
    a_add = _translate_missing_anime_complaints(gem_key, groq_keys)
    p_add = 0 if args.skip_pros else _expand_anime_pros_cons(gem_key, groq_keys, top_n=args.top_n)
    print(f"[DONE] reading_complaints_en=+{r_add}, anime_mc_en=+{a_add}, anime_pros_en=+{p_add}", flush=True)


if __name__ == "__main__":
    main()
