"""
Targeted blind 1M -> 2M ABSA pair closer for v1.70.0.
Only queries titles where catalog `absa_models == []` AND at least one model
(Qwen or Gemini) already holds non-null scores, filling strictly the missing side
(or re-asking for unshared axes when 0 axes overlap).
Strictly blind: ZERO external numeric scores are ever passed to either LLM.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_absa_llm_cache import _load_dotenv  # noqa: E402
from recover_absa_0m_v167 import (  # noqa: E402
    AXES,
    CATALOG_PATH,
    EN_CACHE_PATH,
    GEMINI_PATH,
    GROQ_MODEL,
    QWEN_PATH,
    _build_revs,
    _call_gemini,
    _call_groq,
    _clean_score,
    _save_min,
    _shared_axes,
    _strip_rating_prefix,
)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()

    raw_gk = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
    groq_keys = [k.strip().strip('"').strip("'") for k in raw_gk.split(",") if k.strip().strip('"').strip("'")]
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip().strip('"').strip('"')

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    qwen = json.loads(QWEN_PATH.read_text(encoding="utf-8"))
    gem = json.loads(GEMINI_PATH.read_text(encoding="utf-8"))
    en_c = json.loads(EN_CACHE_PATH.read_text(encoding="utf-8"))
    revs = _build_revs()

    need_gem: List[Dict[str, Any]] = []
    need_qwen: List[Dict[str, Any]] = []
    for x in sorted(cat, key=lambda r: -int(r.get("members") or 0)):
        if len(x.get("absa_models") or []) > 0:
            continue
        mid = str(x.get("mal_id") or x.get("id"))
        if mid not in revs:
            continue
        q_asp = (qwen.get(mid) or {}).get("aspects") or {} if isinstance(qwen.get(mid), dict) else {}
        g_ent = gem.get(mid) if isinstance(gem.get(mid), dict) else {}
        q_has = any(q_asp.get(k) is not None for k in AXES)
        g_has = any(g_ent.get(k) is not None for k in AXES)
        sh = _shared_axes(q_asp, g_ent)
        if q_has and (not g_has or sh == 0):
            need_gem.append(x)
        if g_has and (not q_has or sh == 0):
            need_qwen.append(x)

    print(f"Targeted 1M->2M closure: need_gem={len(need_gem)}, need_qwen={len(need_qwen)} (groq={len(groq_keys)}, gem={1 if gem_key else 0})", flush=True)

    gem_ok = 0
    if gem_key and need_gem:
        for i in range(0, len(need_gem), 3):
            batch = need_gem[i : i + 3]
            secs = [
                f"=== MAL_ID: {it['mal_id']} | Anime: {it['en']} ===\n"
                + "\n---\n".join(_strip_rating_prefix(t) for t in revs[str(it["mal_id"])][:5])[:2200]
                for it in batch
            ]
            try:
                res = _call_gemini(gem_key, "\n\n".join(secs))
            except Exception as exc:
                print(f"  [Gemini ERR] {exc}", flush=True)
                continue
            b_ok = 0
            for it in batch:
                mid = str(it["mal_id"])
                row = res.get(mid)
                if not isinstance(row, dict):
                    continue
                asp = {k: _clean_score(row.get(k)) for k in AXES}
                if any(asp[k] is not None for k in AXES):
                    prev = gem.get(mid) if isinstance(gem.get(mid), dict) else {}
                    gem[mid] = {k: (asp[k] if asp[k] is not None else prev.get(k)) for k in AXES}
                    gem_ok += 1
                    b_ok += 1
                wl_en = str(row.get("why_loved_en") or "").strip()[:220]
                mc_en = str(row.get("main_complaint_en") or "").strip()[:220]
                if wl_en:
                    ec = en_c.get(mid) if isinstance(en_c.get(mid), dict) else {}
                    ec.setdefault("why_loved_en", wl_en)
                    if mc_en:
                        ec.setdefault("main_complaint_en", mc_en)
                    en_c[mid] = ec
            _save_min(GEMINI_PATH, gem)
            _save_min(EN_CACHE_PATH, en_c)
            print(f"  [Gemini] batch {i // 3 + 1}: +{b_ok}/{len(batch)} (ok={gem_ok})", flush=True)
            time.sleep(1.8)

    qwen_ok = 0
    if groq_keys and need_qwen:
        k_idx = 0
        for i in range(0, len(need_qwen), 2):
            t0 = time.monotonic()
            batch = need_qwen[i : i + 2]
            secs = [
                f"=== MAL_ID: {it['mal_id']} | Anime: {it['en']} ===\n"
                + "\n---\n".join(_strip_rating_prefix(t) for t in revs[str(it["mal_id"])][:5])[:2000]
                for it in batch
            ]
            prompt = "\n\n".join(secs)
            res: Dict[str, Any] = {}
            for _att in range(len(groq_keys)):
                try:
                    res = _call_groq(groq_keys[k_idx % len(groq_keys)], prompt)
                    k_idx += 1
                    break
                except urllib.error.HTTPError as he:
                    print(f"  [Groq HTTP {he.code}] key#{(k_idx % len(groq_keys)) + 1}", flush=True)
                    k_idx += 1
                    time.sleep(3.0)
                except Exception as exc:
                    print(f"  [Groq ERR] {exc}", flush=True)
                    k_idx += 1
                    time.sleep(2.0)
            b_ok = 0
            for it in batch:
                mid = str(it["mal_id"])
                row = res.get(mid)
                if not isinstance(row, dict):
                    continue
                asp = {k: _clean_score(row.get(k)) for k in AXES}
                prev = qwen.get(mid) if isinstance(qwen.get(mid), dict) else {}
                prev_asp = prev.get("aspects") or {}
                merged = {k: (asp[k] if asp[k] is not None else prev_asp.get(k)) for k in AXES}
                if any(merged[k] is not None for k in AXES):
                    pros = [str(s).strip()[:140] for s in (row.get("pros") or []) if str(s).strip()][:3]
                    cons = [str(s).strip()[:140] for s in (row.get("cons") or []) if str(s).strip()][:3]
                    q_out: Dict[str, Any] = {
                        **prev,
                        "aspects": merged,
                        "pros": pros or (prev.get("pros") or []),
                        "cons": cons or (prev.get("cons") or []),
                        "confidence": prev.get("confidence") or "medium",
                        "model": GROQ_MODEL,
                        "sampling": "balanced_v2",
                        "ref_mal_omitted": True,
                    }
                    wl = str(row.get("why_loved") or "").strip()[:220]
                    mc = str(row.get("main_complaint") or "").strip()[:220]
                    if wl:
                        q_out["why_loved"] = wl
                    if mc:
                        q_out["main_complaint"] = mc
                    qwen[mid] = q_out
                    qwen_ok += 1
                    b_ok += 1
            _save_min(QWEN_PATH, qwen)
            print(f"  [Qwen] batch {i // 2 + 1}: +{b_ok}/{len(batch)} (ok={qwen_ok})", flush=True)
            if i + 2 < len(need_qwen):
                wait = max(0.0, (62.0 / max(1, len(groq_keys))) - (time.monotonic() - t0))
                if wait > 0:
                    time.sleep(wait)

    print(f"[DONE] 1M->2M closure: gem_ok={gem_ok}, qwen_ok={qwen_ok}", flush=True)


if __name__ == "__main__":
    main()
