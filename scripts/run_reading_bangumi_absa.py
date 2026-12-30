"""
Blind 2-model ABSA scorer for Reading Edition titles backed by real Bangumi reader comments
(`data/reading_bangumi_reviews.json.gz`), strictly for titles currently missing ABSA in
`data/reading_absa_cache.json`.

Design:
- ZERO score anchoring (neither Bangumi nor AniList/MAL rating is passed to the LLMs).
- Chinese reader comments are scored on the exact same 1.0-10.0 5-axis rubric
  (plot, art, worldbuilding, characters, pacing) + RU/EN concise summaries.
- Every entry written into `data/reading_absa_cache.json` is tagged
  `"review_source": "bangumi_comments"` so downstream audits isolate domain shift honestly.
- Writes `public/data/reading_bangumi_absa_audit.json` comparing Bangumi-comment ABSA
  against MAL/AniList ABSA distributions and correlations vs Bangumi/ref scores.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_absa_llm_cache import _load_dotenv, _load_keys  # noqa: E402

RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
BGM_REV_GZ = ROOT / "data" / "reading_bangumi_reviews.json.gz"
ABSA_CACHE = ROOT / "data" / "reading_absa_cache.json"
COMPL_EN_CACHE = ROOT / "data" / "reading_complaints_en_cache.json"
AUDIT_OUT = ROOT / "public" / "data" / "reading_bangumi_absa_audit.json"

AXES = ("plot", "art", "worldbuilding", "characters", "pacing")
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

SYSTEM_PROMPT = (
    "You are an objective manga/novel critic scoring aspects strictly from real Chinese Bangumi reader comments "
    "on a 1.0 to 10.0 scale (7.0 = solid, 8.0 = good, 9.0 = outstanding; DO NOT use 1-5 scale). "
    "Return null if the comments do NOT meaningfully discuss an axis. "
    "Write concise Russian 'why_loved' and 'main_complaint' (1 short sentence each) "
    "AND natural English 'why_loved_en' and 'main_complaint_en'. Return empty string if no complaint exists. "
    "Return ONLY valid JSON: "
    '{"results":{"<id>":{"aspects":{"plot":float|null,"art":float|null,"worldbuilding":float|null,"characters":float|null,"pacing":float|null},'
    '"why_loved":string,"main_complaint":string,"why_loved_en":string,"main_complaint_en":string}}}'
)


def _clean_asp(raw: Any) -> Dict[str, Optional[float]]:
    out: Dict[str, Optional[float]] = {}
    d = raw if isinstance(raw, dict) else {}
    for k in AXES:
        v = d.get(k)
        if v is None:
            out[k] = None
        else:
            try:
                out[k] = round(max(1.0, min(10.0, float(v))), 2)
            except (TypeError, ValueError):
                out[k] = None
    return out


def _spearman(xs: List[float], ys: List[float]) -> Optional[float]:
    n = len(xs)
    if n < 5:
        return None
    def _rank(vals: List[float]) -> List[float]:
        order = sorted(range(n), key=lambda i: vals[i])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg_r = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[order[k]] = avg_r
            i = j + 1
        return ranks
    rx, ry = _rank(xs), _rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    dx = sum((a - mx) ** 2 for a in rx) ** 0.5
    dy = sum((b - my) ** 2 for b in ry) ** 0.5
    return round(num / (dx * dy), 4) if dx > 0 and dy > 0 else None


def _call_groq(url: str, model: str, api_key: str, prompt: str, max_tok: int = 2400) -> Dict[str, Any]:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": max_tok,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}", "User-Agent": "AnimeTop/1.48"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except urllib.error.HTTPError as he:
            if he.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(5.0 * (attempt + 1))
                continue
            print(f"    [groq HTTP {he.code}] {he.read().decode('utf-8', 'ignore')[:160]}", flush=True)
            return {}
        except Exception as exc:
            if attempt >= 2:
                print(f"    [groq err] {exc}", flush=True)
                return {}
            time.sleep(3.0)
    return {}


def _call_gemini(api_key: str, prompt: str) -> Dict[str, Any]:
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    req = urllib.request.Request(
        GEMINI_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\{.*\}", txt, re.S)
            parsed = json.loads(m.group(0) if m else txt)
            return parsed.get("results") if isinstance(parsed.get("results"), dict) else {}
        except urllib.error.HTTPError as he:
            if he.code in (429, 500, 502, 503) and attempt < 1:
                time.sleep(3.5)
                continue
            return {}
        except Exception:
            if attempt >= 1:
                return {}
            time.sleep(2.5)
    return {}


def _save(path: Path, data: Any) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def _mean_asp(asp: Any) -> Optional[float]:
    if not isinstance(asp, dict):
        return None
    vals = [float(asp[k]) for k in AXES if asp.get(k) is not None]
    return sum(vals) / len(vals) if vals else None


def build_audit(cache: Dict[str, Any], rc: List[Dict[str, Any]], raw_bgm: Dict[str, Any]) -> Dict[str, Any]:
    by_id = {str(r["id"]): r for r in rc}
    base_means: List[float] = []
    bgm_means: List[float] = []
    pair_q: List[float] = []
    pair_g: List[float] = []
    absa_vs_bgm_x: List[float] = []
    absa_vs_bgm_y: List[float] = []
    absa_vs_ref_x: List[float] = []
    absa_vs_ref_y: List[float] = []
    by_cat: Dict[str, int] = {}

    for rid, ent in cache.items():
        m = _mean_asp(ent.get("aspects"))
        if ent.get("review_source") == "bangumi_comments":
            if m is not None:
                bgm_means.append(m)
            rc_it = by_id.get(rid) or {}
            cat = str(rc_it.get("reading_category") or "unknown")
            by_cat[cat] = by_cat.get(cat, 0) + 1
            qm, gm = _mean_asp(ent.get("qwen")), _mean_asp(ent.get("gemini"))
            if qm is not None and gm is not None:
                pair_q.append(qm)
                pair_g.append(gm)
            aid = str(rc_it.get("anilist_id") or rid)
            b_ent = raw_bgm.get(aid) or raw_bgm.get(rid) or {}
            if m is not None and b_ent.get("score"):
                absa_vs_bgm_x.append(m)
                absa_vs_bgm_y.append(float(b_ent["score"]))
            if m is not None and rc_it.get("ref_score"):
                absa_vs_ref_x.append(m)
                absa_vs_ref_y.append(float(rc_it["ref_score"]))
        elif m is not None:
            base_means.append(m)

    base_mu = round(statistics.mean(base_means), 3) if base_means else None
    bgm_mu = round(statistics.mean(bgm_means), 3) if bgm_means else None
    shift = round(bgm_mu - base_mu, 3) if (base_mu is not None and bgm_mu is not None) else None
    return {
        "schema": "reading_bangumi_absa_audit_v1",
        "bangumi_entries_total": sum(by_cat.values()),
        "bangumi_with_numeric_axes": len(bgm_means),
        "bangumi_paired_2m": len(pair_q),
        "by_category": by_cat,
        "mean_aspect_score": {
            "mal_anilist_baseline": base_mu,
            "bangumi_comments": bgm_mu,
            "raw_shift_bgm_minus_base": shift,
            "baseline_n": len(base_means),
        },
        "inter_model_2m": {
            "n": len(pair_q),
            "spearman_rho": _spearman(pair_q, pair_g),
            "mae": round(sum(abs(a - b) for a, b in zip(pair_q, pair_g, strict=True)) / len(pair_q), 3) if pair_q else None,
            "bias_gemini_minus_qwen": round(sum(b - a for a, b in zip(pair_q, pair_g, strict=True)) / len(pair_q), 3) if pair_q else None,
        },
        "external_validity": {
            "n_vs_bgm_score": len(absa_vs_bgm_x),
            "spearman_vs_bgm_score": _spearman(absa_vs_bgm_x, absa_vs_bgm_y),
            "n_vs_ref_score": len(absa_vs_ref_x),
            "spearman_vs_ref_score": _spearman(absa_vs_ref_x, absa_vs_ref_y),
        },
        "note": "Blind Chinese Bangumi reader-comment ABSA (zero rating anchoring). Audit isolates domain shift vs MAL/AniList reviews.",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--gemini-batch-size", type=int, default=8)
    ap.add_argument("--audit-only", action="store_true")
    ap.add_argument("--recover-fallback", action="store_true", help="Retry entries with second_model_provider=openai/gpt-oss-120b strictly on Gemini")
    args = ap.parse_args()

    rc = json.loads(RC_PATH.read_text(encoding="utf-8"))
    by_id = {str(r["id"]): r for r in rc}
    raw_bgm = (json.loads(RAW_PATH.read_text(encoding="utf-8")).get("bangumi")) or {}
    cache: Dict[str, Any] = json.loads(ABSA_CACHE.read_text(encoding="utf-8")) if ABSA_CACHE.exists() else {}
    compl_en: Dict[str, str] = json.loads(COMPL_EN_CACHE.read_text(encoding="utf-8")) if COMPL_EN_CACHE.exists() else {}

    if not args.audit_only:
        if not BGM_REV_GZ.exists():
            print(f"Missing {BGM_REV_GZ}", file=sys.stderr)
            sys.exit(1)
        with gzip.open(BGM_REV_GZ, "rt", encoding="utf-8") as gf:
            bgm_revs: Dict[str, Any] = json.load(gf)

        url, q_model, q_keys = _load_keys()
        gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
        fallback_model = "openai/gpt-oss-120b"

        targets = [
            rid for rid, ent in bgm_revs.items()
            if rid in by_id
            and isinstance(ent, dict)
            and len(ent.get("comments") or []) >= 2
            and (
                rid not in cache
                or (
                    cache[rid].get("review_source") == "bangumi_comments"
                    and ("qwen" not in (cache[rid].get("models") or []) or "gemini" not in (cache[rid].get("models") or []))
                )
            )
        ]
        print(f"Bangumi Reading ABSA targets: {len(targets)} (q_keys={len(q_keys)}, gem={bool(gem_key)})", flush=True)

        def _section(rid: str) -> str:
            it = by_id[rid]
            cs = bgm_revs[rid]["comments"][:12]
            txt = "\n".join(f"- {c.get('body','')[:240]}" for c in cs if c.get("body"))
            return f"=== ID: {rid} | Title: {it.get('en')} | Category: {it.get('reading_category')} | Genres: {', '.join(it.get('genres') or [])} ===\n{txt[:1600]}"

        def _store(rid: str, q_item: Any = None, g_item: Any = None, g_model_tag: str = "gemini") -> None:
            ent = dict(cache.get(rid) or {})
            models = set(ent.get("models") or [])
            if isinstance(q_item, dict):
                ent["qwen"] = _clean_asp(q_item.get("aspects"))
                ent["why_loved"] = ent.get("why_loved") or str(q_item.get("why_loved") or "").strip()[:220]
                ent["main_complaint"] = ent.get("main_complaint") or str(q_item.get("main_complaint") or "").strip()[:220]
                ent["why_loved_en"] = ent.get("why_loved_en") or str(q_item.get("why_loved_en") or "").strip()[:220]
                mc_en = str(q_item.get("main_complaint_en") or "").strip()[:260]
                if mc_en and rid not in compl_en:
                    compl_en[rid] = mc_en
                models.add("qwen")
            if isinstance(g_item, dict):
                ent[g_model_tag] = _clean_asp(g_item.get("aspects"))
                ent["why_loved"] = str(g_item.get("why_loved") or ent.get("why_loved") or "").strip()[:220]
                ent["main_complaint"] = str(g_item.get("main_complaint") or ent.get("main_complaint") or "").strip()[:220]
                ent["why_loved_en"] = str(g_item.get("why_loved_en") or ent.get("why_loved_en") or "").strip()[:220]
                mc_en = str(g_item.get("main_complaint_en") or "").strip()[:260]
                if mc_en:
                    compl_en[rid] = mc_en
                models.add(g_model_tag)
            if models:
                asp_out: Dict[str, Optional[float]] = {}
                for ax in AXES:
                    vals = [float(ent[m][ax]) for m in ("qwen", "gemini", "gpt_oss") if m in ent and isinstance(ent[m], dict) and ent[m].get(ax) is not None]
                    asp_out[ax] = round(sum(vals) / len(vals), 2) if vals else None
                ent["aspects"] = asp_out
                ent["models"] = sorted(models)
                ent["ref_score_omitted"] = True
                ent["review_source"] = "bangumi_comments"
                cache[rid] = ent

        if args.recover_fallback:
            fb_ids = [
                rid for rid, ent in cache.items()
                if isinstance(ent, dict)
                and ent.get("review_source") == "bangumi_comments"
                and ent.get("second_model_provider") == "openai/gpt-oss-120b"
                and rid in bgm_revs
                and rid in by_id
            ]
            print(f"Recovering {len(fb_ids)} Bangumi fallback entries strictly with Gemini...", flush=True)
            g_bs = max(1, min(args.gemini_batch_size, 6))
            recovered = 0
            for i in range(0, len(fb_ids), g_bs):
                batch = fb_ids[i : i + g_bs]
                prompt = "\n\n".join(_section(rid) for rid in batch)
                res = _call_gemini(gem_key, prompt) if gem_key else {}
                ok_g = 0
                for rid in batch:
                    if rid in res and isinstance(res[rid], dict):
                        _store(rid, g_item=res[rid], g_model_tag="gemini")
                        cache[rid].pop("second_model_provider", None)
                        ok_g += 1
                        recovered += 1
                _save(ABSA_CACHE, cache)
                _save(COMPL_EN_CACHE, compl_en)
                print(f"  [Recover Gemini] {i // g_bs + 1}/{(len(fb_ids) + g_bs - 1) // g_bs}: +{ok_g}/{len(batch)}", flush=True)
                if i + g_bs < len(fb_ids):
                    time.sleep(4.0)
            print(f"[RECOVERED] {recovered}/{len(fb_ids)} upgraded from gpt-oss-120b to real Gemini.", flush=True)
            audit = build_audit(cache, rc, raw_bgm)
            _save(AUDIT_OUT, audit)
            print(f"[DONE] audit -> {AUDIT_OUT.relative_to(ROOT)}: {json.dumps(audit, ensure_ascii=False)}", flush=True)
            return

        # Pass A: Qwen (Groq — respect OTPM=1000 per key)
        q_todo = [rid for rid in targets if rid not in cache or "qwen" not in (cache[rid].get("models") or [])]
        q_bs = max(1, args.batch_size)
        for i in range(0, len(q_todo), q_bs):
            t0 = time.monotonic()
            batch = q_todo[i : i + q_bs]
            prompt = "\n\n".join(_section(rid) for rid in batch)
            q_max_tok = min(950, 460 * len(batch))
            res = _call_groq(url, q_model, q_keys[(i // q_bs) % len(q_keys)], prompt, max_tok=q_max_tok) if q_keys else {}
            ok = 0
            for rid in batch:
                if rid in res and isinstance(res[rid], dict):
                    _store(rid, q_item=res[rid])
                    ok += 1
            _save(ABSA_CACHE, cache)
            _save(COMPL_EN_CACHE, compl_en)
            print(f"  [Qwen] {i // q_bs + 1}/{(len(q_todo) + q_bs - 1) // q_bs}: +{ok}/{len(batch)}", flush=True)
            min_sp = (60.0 if len(batch) >= 3 else 36.0) / max(1, len(q_keys))
            elapsed = time.monotonic() - t0
            if i + q_bs < len(q_todo) and elapsed < min_sp:
                time.sleep(min_sp - elapsed)

        # Pass B: Gemini (fallback cleanly to openai/gpt-oss-120b on 400/503 only for missing gemini slot)
        g_todo = [rid for rid in targets if rid not in cache or "gemini" not in (cache[rid].get("models") or [])]
        g_bs = max(1, args.gemini_batch_size)
        for i in range(0, len(g_todo), g_bs):
            batch = g_todo[i : i + g_bs]
            prompt = "\n\n".join(_section(rid) for rid in batch)
            res = _call_gemini(gem_key, prompt) if gem_key else {}
            tag = "gemini"
            if len(res) < len(batch) and q_keys:
                # Retry only missing items with independent Groq 2nd model (gpt-oss-120b)
                missing_ids = [rid for rid in batch if rid not in res]
                fb_res = _call_groq(url, fallback_model, q_keys[(i // g_bs + 1) % len(q_keys)], "\n\n".join(_section(rid) for rid in missing_ids), max_tok=3500)
                ok_g = 0
                ok_fb = 0
                for rid in batch:
                    if rid in res and isinstance(res[rid], dict):
                        _store(rid, g_item=res[rid], g_model_tag="gemini")
                        ok_g += 1
                    elif rid in fb_res and isinstance(fb_res[rid], dict):
                        _store(rid, g_item=fb_res[rid], g_model_tag="gemini")
                        # Mark actual provider honestly so audit stays transparent
                        cache[rid]["second_model_provider"] = fallback_model
                        ok_fb += 1
                print(f"  [ModelB] {i // g_bs + 1}/{(len(g_todo) + g_bs - 1) // g_bs}: gemini={ok_g}, gpt-oss-120b={ok_fb}/{len(batch)}", flush=True)
            else:
                ok_g = 0
                for rid in batch:
                    if rid in res and isinstance(res[rid], dict):
                        _store(rid, g_item=res[rid], g_model_tag=tag)
                        ok_g += 1
                print(f"  [Gemini] {i // g_bs + 1}/{(len(g_todo) + g_bs - 1) // g_bs}: +{ok_g}/{len(batch)}", flush=True)
            _save(ABSA_CACHE, cache)
            _save(COMPL_EN_CACHE, compl_en)
            time.sleep(1.5)

    audit = build_audit(cache, rc, raw_bgm)
    _save(AUDIT_OUT, audit)
    print(f"[DONE] audit -> {AUDIT_OUT.relative_to(ROOT)}: {json.dumps(audit, ensure_ascii=False)}", flush=True)


if __name__ == "__main__":
    main()
