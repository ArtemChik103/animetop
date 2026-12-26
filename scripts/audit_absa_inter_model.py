"""
Inter-model blind ABSA reliability audit: Qwen (balanced_v2) vs Gemini 3.5 Flash Lite.
Feeds the exact same select_balanced_reviews() prose (ref_mal_omitted=True, zero MAL score)
to gemini-3.5-flash-lite on a deterministic sample of n=100 catalog titles.
Computes Spearman rho, Pearson r, MAE, mean bias, and ICC(2,1) per axis and overall.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
from build_absa_llm_cache import select_balanced_reviews  # noqa: E402

ABSA_QWEN_PATH = BASE_DIR / "data" / "absa_llm_cache.json"
REV_PATH = BASE_DIR / "data" / "full_aggregated_reviews.json"
HIST_REV_PATH = BASE_DIR / "data" / "historical_reviews_cache.json"
AL_SUPP_PATH = BASE_DIR / "data" / "anilist_reviews_supplement.json"
JIKAN_SUPP_PATH = BASE_DIR / "data" / "jikan_reviews_supplement.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
GEMINI_CACHE_PATH = BASE_DIR / "data" / "absa_gemini_audit_cache.json"
REPORT_PATH = BASE_DIR / "data" / "absa_inter_model_report.json"

AXES = ("plot", "animation", "sound", "characters", "pacing")
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

SYSTEM_PROMPT = (
    "You are an objective anime critic scoring aspects strictly from the provided real user reviews "
    "on a 1.0 to 10.0 scale (7.0 = solid/average, 8.0 = good, 9.0 = outstanding, 10.0 = masterpiece; "
    "DO NOT use a 1-5 scale). Return null for an axis if reviews do NOT meaningfully discuss it. "
    "For Music-genre anime, judge 'sound' strictly by actual OST, audio production, vocals, and voice acting. "
    "Return ONLY valid JSON: "
    '{"results":{"<mal_id>":{"plot":float|null,"animation":float|null,"sound":float|null,"characters":float|null,"pacing":float|null}}}'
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


def _load_json(path: Path, default: Any) -> Any:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    gz = Path(str(path) + ".gz")
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    return default


def _call_gemini_batch(api_key: str, prompt: str) -> Dict[str, Dict[str, Optional[float]]]:
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.1,
        },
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
            out: Dict[str, Dict[str, Optional[float]]] = {}
            for mid, asp in results.items():
                if not isinstance(asp, dict):
                    continue
                clean: Dict[str, Optional[float]] = {}
                for k in AXES:
                    v = asp.get(k)
                    if v is None:
                        clean[k] = None
                    else:
                        try:
                            clean[k] = round(max(1.0, min(10.0, float(v))), 2)
                        except (TypeError, ValueError):
                            clean[k] = None
                out[str(mid)] = clean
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
            if he.code == 400:
                print(f"    HTTP 400 body: {he.read().decode('utf-8', 'ignore')[:220]}", flush=True)
            raise
        except Exception:
            if attempt >= 4:
                raise
            time.sleep(2.5 * (attempt + 1))
    return {}


def _pearson(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0
    mx, my = sum(x) / n, sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return round(num / den, 4) if den > 1e-12 else 0.0


def _spearman(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        idx = sorted(range(n), key=lambda i: vals[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                out[idx[k]] = mr
            i = j + 1
        return out

    return _pearson(_ranks(x), _ranks(y))


def _icc_2_1(x: List[float], y: List[float]) -> float:
    """Two-way random effects, absolute agreement, single rater ICC(2,1) for k=2 raters."""
    n = len(x)
    if n < 3:
        return 0.0
    k = 2.0
    grand = (sum(x) + sum(y)) / (2.0 * n)
    row_means = [(a + b) / 2.0 for a, b in zip(x, y, strict=True)]
    col_means = [sum(x) / n, sum(y) / n]
    ssr = k * sum((rm - grand) ** 2 for rm in row_means)
    ssc = n * sum((cm - grand) ** 2 for cm in col_means)
    sst = sum((a - grand) ** 2 + (b - grand) ** 2 for a, b in zip(x, y, strict=True))
    sse = max(0.0, sst - ssr - ssc)
    msr = ssr / (n - 1)
    msc = ssc / (k - 1)
    mse = sse / ((n - 1) * (k - 1))
    denom = msr + (k - 1) * mse + (k / n) * (msc - mse)
    return round((msr - mse) / denom, 4) if denom > 1e-12 else 0.0


def _stats(pairs: List[Tuple[float, float]]) -> Dict[str, Any]:
    if len(pairs) < 3:
        return {"n": len(pairs), "spearman_rho": 0.0, "pearson_r": 0.0, "icc_2_1": 0.0, "mae": 0.0, "bias_gemini_minus_qwen": 0.0}
    qx = [p[0] for p in pairs]
    gy = [p[1] for p in pairs]
    mae = sum(abs(b - a) for a, b in pairs) / len(pairs)
    bias = sum(b - a for a, b in pairs) / len(pairs)
    return {
        "n": len(pairs),
        "spearman_rho": _spearman(qx, gy),
        "pearson_r": _pearson(qx, gy),
        "icc_2_1": _icc_2_1(qx, gy),
        "mae": round(mae, 3),
        "bias_gemini_minus_qwen": round(bias, 3),
        "qwen_mean": round(sum(qx) / len(qx), 3),
        "gemini_mean": round(sum(gy) / len(gy), 3),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=100)
    parser.add_argument("--batch-size", type=int, default=15, help="Titles per request (max safe for Gemini 500 RPD free tier)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY missing in .env", file=sys.stderr)
        sys.exit(1)

    qwen_cache: Dict[str, Any] = _load_json(ABSA_QWEN_PATH, {})
    catalog: List[Dict[str, Any]] = _load_json(CATALOG_PATH, [])
    cat_by_id = {str(x.get("mal_id") or x.get("id")): x for x in catalog}

    rev_map: Dict[str, List[str]] = {}
    for ent in _load_json(REV_PATH, []):
        mid = str(ent.get("mal_id") or ent.get("id") or "")
        txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=520)
        if mid and txts:
            rev_map[mid] = txts
    for mid, ent in _load_json(HIST_REV_PATH, {}).items():
        if mid not in rev_map and isinstance(ent, dict):
            txts = select_balanced_reviews(ent.get("reviews") or [], max_chars=520)
            if txts:
                rev_map[mid] = txts
    jikan_supp = _load_json(JIKAN_SUPP_PATH, {})
    if isinstance(jikan_supp, dict):
        for mid, revs in jikan_supp.items():
            if mid not in rev_map and isinstance(revs, list) and revs:
                txts = select_balanced_reviews(revs, max_chars=520)
                if txts:
                    rev_map[mid] = txts
    al_supp = _load_json(AL_SUPP_PATH, {})
    for mid, revs in (al_supp.get("reviews_by_mal") or {}).items():
        if mid not in rev_map and isinstance(revs, list):
            txts = select_balanced_reviews(revs, max_chars=520)
            if txts:
                rev_map[mid] = txts

    eligible = sorted(
        mid
        for mid, ent in qwen_cache.items()
        if isinstance(ent, dict)
        and ent.get("sampling") == "balanced_v2"
        and ent.get("ref_mal_omitted")
        and mid in rev_map
        and mid in cat_by_id
    )
    rng = random.Random(args.seed)
    sample_ids = rng.sample(eligible, min(args.sample, len(eligible)))

    gem_cache: Dict[str, Dict[str, Optional[float]]] = _load_json(GEMINI_CACHE_PATH, {})
    pending = [mid for mid in sample_ids if mid not in gem_cache]
    print(
        f"Inter-model ABSA audit: eligible={len(eligible)}, sample={len(sample_ids)}, "
        f"cached={len(sample_ids)-len(pending)}, pending={len(pending)}, batch_size={max(1, args.batch_size)}"
    )

    bs = max(1, args.batch_size)
    for i in range(0, len(pending), bs):
        batch = pending[i : i + bs]
        sections = []
        for mid in batch:
            it = cat_by_id[mid]
            genres = ", ".join(it.get("genres") or [])
            revs_block = "\n---\n".join(rev_map[mid][:6])[:2100]
            sections.append(f"=== MAL_ID: {mid} | Anime: {it.get('en')} | Genres: {genres} ===\n{revs_block}")
        prompt = "\n\n".join(sections)
        try:
            res = _call_gemini_batch(api_key, prompt)
        except urllib.error.HTTPError as he:
            if he.code != 400:
                raise
            print(f"  Batch {i // bs + 1}: HTTP 400, retrying {len(batch)} items individually...", flush=True)
            res = {}
            for mid, sec in zip(batch, sections, strict=True):
                try:
                    sub = _call_gemini_batch(api_key, sec)
                    res.update(sub)
                except Exception as exc:
                    print(f"    SKIP {mid}: {exc}", flush=True)
                time.sleep(0.25)
        for mid in batch:
            if mid in res:
                gem_cache[mid] = res[mid]
        tmp_gem = GEMINI_CACHE_PATH.with_suffix(".json.tmp")
        tmp_gem.write_text(json.dumps(gem_cache, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_gem, GEMINI_CACHE_PATH)
        print(f"  Batch {i // bs + 1}/{(len(pending) + bs - 1) // bs}: got {len(res)}/{len(batch)} (total cached={len(gem_cache)})", flush=True)
        time.sleep(1.0 if bs >= 12 else 0.5)

    # Compute agreement stats
    axis_pairs: Dict[str, List[Tuple[float, float]]] = {k: [] for k in AXES}
    comp_pairs: List[Tuple[float, float]] = []
    for mid in sample_ids:
        q_asp = (qwen_cache.get(mid) or {}).get("aspects") or {}
        g_asp = gem_cache.get(mid) or {}
        q_vals, g_vals = [], []
        for k in AXES:
            qv, gv = q_asp.get(k), g_asp.get(k)
            if qv is not None and gv is not None:
                qf, gf = float(qv), float(gv)
                axis_pairs[k].append((qf, gf))
                q_vals.append(qf)
                g_vals.append(gf)
        if q_vals and g_vals:
            comp_pairs.append((sum(q_vals) / len(q_vals), sum(g_vals) / len(g_vals)))

    report = {
        "model_a": "qwen/qwen3.8-27b (Groq, balanced_v2, ref_mal_omitted=true)",
        "model_b": f"{GEMINI_MODEL} (Google AI API, blind, ref_mal_omitted=true)",
        "seed": args.seed,
        "sample_requested": len(sample_ids),
        "sample_matched": len(comp_pairs),
        "composite": _stats(comp_pairs),
        "axes": {k: _stats(axis_pairs[k]) for k in AXES},
        "note": "Independent blind inter-rater reliability audit on identical balanced_v2 review prose without MAL score anchoring.",
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"DONE! Inter-model report -> {REPORT_PATH.name} | composite n={report['composite']['n']} "
        f"rho={report['composite']['spearman_rho']} ICC={report['composite']['icc_2_1']} "
        f"MAE={report['composite']['mae']} bias={report['composite']['bias_gemini_minus_qwen']}"
    )


if __name__ == "__main__":
    main()
