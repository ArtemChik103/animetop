"""
Targeted Qwen retry for the 64 qwen_only catalog titles whose entry in
data/absa_llm_cache.json has all-null aspects despite real reviews and valid Gemini scores
(e.g. LoGH: Overture to a New War, Yu-Gi-Oh!, Doraemon, MASTER Keaton, Digimon Tamers).

Strictly blind (ZERO MAL score anchoring), uses Groq 3-key pool (batch_size=3),
updates data/absa_llm_cache.json only where non-null aspects are produced.
"""

from __future__ import annotations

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
AXES = ("plot", "animation", "sound", "characters", "pacing")
GROQ_MODEL = "qwen/qwen3.8-27b"

SYS_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece). "
    "Return null ONLY for an axis not mentioned at all. Do NOT anchor to external scores. "
    'Return ONLY valid JSON: {"results":{"<mal_id>":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null}}}'
)


def _load_gz(p: Path, default: Any) -> Any:
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    gz = Path(f"{p}.gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _build_revs() -> Dict[str, List[str]]:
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


def _call_groq(api_key: str, prompt: str) -> Dict[str, Any]:
    body = {
        "model": GROQ_MODEL,
        "temperature": 0.1,
        "max_tokens": 900,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYS_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}", "User-Agent": "AnimeTop/1.39"},
    )
    with urllib.request.urlopen(req, timeout=55) as r:
        txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    parsed = json.loads(m.group(0) if m else txt)
    return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    raw = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    keys = [k.strip().strip('"').strip("'") for k in raw.split(",") if k.strip().strip('"').strip("'")]
    if not keys:
        print("No GROQ keys", file=sys.stderr)
        sys.exit(1)

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    qwen = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem = json.loads(GEMINI_PATH.read_text(encoding="utf-8"))
    revs = _build_revs()

    todo = []
    for x in cat:
        mid = str(x.get("mal_id") or x.get("id"))
        if x.get("absa_source") != "llm:qwen/qwen3.8-27b":
            continue
        q_asp = (qwen.get(mid) or {}).get("aspects") or {}
        g_asp = gem.get(mid) or {}
        if all(q_asp.get(k) is None for k in AXES) and any(g_asp.get(k) is not None for k in AXES) and mid in revs:
            todo.append(x)
    print(f"Qwen null-aspect retry targets (with valid Gemini & reviews): {len(todo)}", flush=True)

    recovered = 0
    bs = 3
    k_idx = 0
    for i in range(0, len(todo), bs):
        batch = todo[i : i + bs]
        secs = []
        mids = []
        for it in batch:
            mid = str(it.get("mal_id") or it.get("id"))
            mids.append(mid)
            secs.append(f"=== MAL_ID: {mid} | Anime: {it.get('en')} ===\n" + "\n---\n".join(revs[mid][:5])[:1600])
        prompt = "\n\n".join(secs)
        res: Dict[str, Any] = {}
        for _attempt in range(len(keys)):
            try:
                res = _call_groq(keys[k_idx % len(keys)], prompt)
                k_idx += 1
                break
            except urllib.error.HTTPError:
                k_idx += 1
                time.sleep(2.5)
            except Exception:
                k_idx += 1
                time.sleep(2.0)
        got = 0
        for mid in mids:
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
                row = dict(qwen.get(mid) or {"pros": [], "cons": [], "confidence": "medium", "model": GROQ_MODEL})
                row["aspects"] = clean
                row["sampling"] = "balanced_v2"
                row["ref_mal_omitted"] = True
                qwen[mid] = row
                got += 1
                recovered += 1
        tmp = QWEN_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(qwen, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, QWEN_PATH)
        print(f"  Batch {i // bs + 1}/{(len(todo) + bs - 1) // bs}: recovered {got}/{len(batch)}", flush=True)
        time.sleep(1.2)
    print(f"[OK] Qwen recovery complete: +{recovered}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
