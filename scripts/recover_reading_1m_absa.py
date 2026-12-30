"""
Targeted recovery pass for Reading Edition entries where absa_active_models == 1
(i.e. one model returned numeric axes and the other returned all-null axes).
Only overwrites the missing numeric model slot using real reviews from MAL/AniList/Bangumi.
Never fabricates scores: leaves honest null if the LLM genuinely sees insufficient evidence.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_absa_llm_cache import _load_dotenv, _load_keys, select_balanced_reviews  # noqa: E402
from build_reading_absa_cache import AXES, _call_gemini_batch, _call_openai_batch, _clean_asp  # noqa: E402

RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
CACHE_PATH = ROOT / "data" / "reading_absa_cache.json"
AL_REV_PATH = ROOT / "data" / "reading_reviews_anilist.json"
AL_REV_GZ = ROOT / "data" / "reading_reviews_anilist.json.gz"
MAL_REV_GZ = ROOT / "data" / "reading_mal_reviews.json.gz"
BGM_REV_GZ = ROOT / "data" / "reading_bangumi_reviews.json.gz"


def _has_nums(d: Any) -> bool:
    return isinstance(d, dict) and any(isinstance(v, (int, float)) for v in d.values())


def _load_reviews() -> Dict[str, List[Dict[str, Any]]]:
    out: Dict[str, List[Dict[str, Any]]] = {}
    if AL_REV_PATH.exists():
        out.update(json.loads(AL_REV_PATH.read_text(encoding="utf-8")))
    elif AL_REV_GZ.exists():
        with gzip.open(AL_REV_GZ, "rt", encoding="utf-8") as gf:
            out.update(json.load(gf))
    if MAL_REV_GZ.exists():
        with gzip.open(MAL_REV_GZ, "rt", encoding="utf-8") as gf:
            mal = json.load(gf)
        for rid, m_revs in mal.items():
            if isinstance(m_revs, list) and m_revs:
                existing_al = out.get(rid) or []
                if not existing_al or len(m_revs) >= len(existing_al):
                    out[rid] = m_revs + [r for r in existing_al if isinstance(r, dict)][:3]
                else:
                    out[rid] = existing_al + [r for r in m_revs if isinstance(r, dict)][:3]
    return out


def _load_bgm_reviews() -> Dict[str, Any]:
    if not BGM_REV_GZ.exists():
        return {}
    with gzip.open(BGM_REV_GZ, "rt", encoding="utf-8") as gf:
        return json.load(gf)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    url, model, q_keys = _load_keys()
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    rc = json.loads(RC_PATH.read_text(encoding="utf-8"))
    by_id = {str(x["id"]): x for x in rc}
    cache: Dict[str, Any] = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    rev_cache = _load_reviews()
    bgm_revs = _load_bgm_reviews()

    need_q: List[str] = []
    need_g: List[str] = []
    for r in rc:
        if r.get("absa_active_models") != 1:
            continue
        rid = str(r["id"])
        ent = cache.get(rid) or {}
        if not _has_nums(ent.get("qwen")):
            need_q.append(rid)
        if not _has_nums(ent.get("gemini")):
            need_g.append(rid)

    print(f"Targeted 1M recovery: need_qwen={len(need_q)}, need_gemini={len(need_g)}", flush=True)

    def _section(rid: str, per_rev: int = 550, per_title: int = 2200) -> str:
        it = by_id[rid]
        ent = cache.get(rid) or {}
        if ent.get("review_source") == "bangumi_comments":
            b_ent = bgm_revs.get(rid) or bgm_revs.get(str(it.get("anilist_id") or "")) or {}
            cmts = [
                str(c.get("body") or c.get("comment") or "").strip()
                for c in (b_ent.get("comments") or [])[:12]
                if isinstance(c, dict) and (c.get("body") or c.get("comment"))
            ]
            txt = "\n---\n".join(cmts)[:per_title]
        else:
            txt = "\n---\n".join(select_balanced_reviews(rev_cache.get(rid) or [], max_chars=per_rev)[:6])[:per_title]
        return (
            f"=== ID: {rid} | Title: {it.get('en')} | Category: {it.get('reading_category')} "
            f"| Genres: {', '.join(it.get('genres') or [])} ===\n"
            f"NOTE: Score every axis actually mentioned or clearly implied by the reviews (plot/art/worldbuilding/characters/pacing); return null only if completely absent.\n{txt}"
        )

    def _apply(rid: str, side: str, item: Dict[str, Any]) -> bool:
        asp = _clean_asp(item.get("aspects"))
        if not _has_nums(asp):
            return False
        ent = dict(cache[rid])
        ent[side] = asp
        asp_out: Dict[str, Any] = {}
        for ax in AXES:
            vals = [float(ent[m][ax]) for m in ("qwen", "gemini") if _has_nums(ent.get(m)) and ent[m].get(ax) is not None]
            asp_out[ax] = round(sum(vals) / len(vals), 2) if vals else None
        ent["aspects"] = asp_out
        ent["models"] = sorted(set(ent.get("models") or []) | {side})
        cache[rid] = ent
        return True

    rec_q = 0
    if q_keys and need_q:
        bs = 3
        for i in range(0, len(need_q), bs):
            batch = need_q[i : i + bs]
            prompt = "\n\n".join(_section(rid, 450, 1750) for rid in batch)
            t0 = time.monotonic()
            try:
                res = _call_openai_batch(url, model, q_keys[(i // bs) % len(q_keys)], prompt, batch_len=len(batch))
                for rid in batch:
                    if isinstance(res.get(rid), dict) and _apply(rid, "qwen", res[rid]):
                        rec_q += 1
            except Exception as exc:
                print(f"  [WARN] Qwen batch {i // bs + 1}: {exc}", flush=True)
            print(f"  [Qwen] {min(i + bs, len(need_q))}/{len(need_q)} recovered_total={rec_q}", flush=True)
            el = time.monotonic() - t0
            if i + bs < len(need_q) and el < 61.0 / max(1, len(q_keys)):
                time.sleep(61.0 / max(1, len(q_keys)) - el)

    rec_g = 0
    if gem_key and need_g:
        bs = 8
        for i in range(0, len(need_g), bs):
            batch = need_g[i : i + bs]
            prompt = "\n\n".join(_section(rid, 550, 2200) for rid in batch)
            try:
                res = _call_gemini_batch(gem_key, prompt)
                for rid in batch:
                    if isinstance(res.get(rid), dict) and _apply(rid, "gemini", res[rid]):
                        rec_g += 1
            except Exception as exc:
                print(f"  [WARN] Gemini batch {i // bs + 1}: {exc}", flush=True)
                if "daily quota exhausted" in str(exc).lower():
                    break
            print(f"  [Gemini] {min(i + bs, len(need_g))}/{len(need_g)} recovered_total={rec_g}", flush=True)
            if i + bs < len(need_g):
                time.sleep(1.5)

    # Save minified
    tmp = CACHE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, CACHE_PATH)
    print(f"[DONE] 1M recovery: qwen=+{rec_q}/{len(need_q)}, gemini=+{rec_g}/{len(need_g)} (size={CACHE_PATH.stat().st_size} B)", flush=True)


if __name__ == "__main__":
    main()
