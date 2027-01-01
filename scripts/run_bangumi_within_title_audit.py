"""
True WITHIN-TITLE calibration audit: Bangumi ZH comments ABSA vs MAL/AniList ABSA
on the exact same Reading Edition titles (stratified across manga, light_novel,
manhwa, manhua, web_novel).

Separates true Bangumi reviewer harshness from catalog-composition differences
(the -0.881 raw cross-set gap seen in v1.48). Strictly blind (zero rating anchoring)
and does NOT overwrite `data/reading_absa_cache.json`.

Outputs:
- `data/reading_bangumi_overlap_reviews.json.gz`
- `public/data/reading_bangumi_within_title_audit.json`
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_absa_llm_cache import _load_dotenv, _load_keys  # noqa: E402
from run_reading_bangumi_absa import AXES, _call_gemini, _call_groq, _clean_asp, _mean_asp, _spearman  # noqa: E402

RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
ABSA_CACHE = ROOT / "data" / "reading_absa_cache.json"
OV_REV_GZ = ROOT / "data" / "reading_bangumi_overlap_reviews.json.gz"
OV_ABSA_CACHE = ROOT / "data" / "reading_bangumi_overlap_absa.json"
OUT_PATH = ROOT / "public" / "data" / "reading_bangumi_within_title_audit.json"

UA = "AnimeTop/1.49 (+https://github.com/ArtemChik103/animetop)"


def _get_html(url: str) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Accept": "text/html", "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.7"},
    )
    for att in range(3):
        try:
            with urllib.request.urlopen(req, timeout=22) as r:
                return r.status, r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as he:
            if he.code in (403, 429):
                return he.code, ""
            if he.code >= 500 and att < 2:
                time.sleep(2.0)
                continue
            return he.code, ""
        except Exception:
            if att < 2:
                time.sleep(2.0)
                continue
            return 0, ""
    return 0, ""


def _parse_comments(html: str, limit: int = 16) -> List[Dict[str, Any]]:
    if not html or "comment_box" not in html:
        return []
    body = html[html.find('id="comment_box"'):]
    out: List[Dict[str, Any]] = []
    for block in body.split('<div class="item clearit"')[1:]:
        sm = re.search(r'class="starlight stars(\d+)"', block)
        tm = re.search(r'<p class="comment"[^>]*>(.*?)</p>', block, re.S)
        if not tm:
            continue
        txt = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", tm.group(1)))).strip()
        if len(txt) < 12:
            continue
        out.append({"score": int(sm.group(1)) if sm else None, "body": txt[:500]})
        if len(out) >= limit:
            break
    return out


def _bootstrap_mean_ci(diffs: List[float], n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    if not diffs:
        return 0.0, 0.0
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n for _ in range(n_boot))
    return round(means[int(0.025 * n_boot)], 3), round(means[int(0.975 * n_boot)], 3)


def _select_stratified(rc: List[Dict[str, Any]], raw_bgm: Dict[str, Any], per_cat: int = 8) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for cat in ("manga", "light_novel", "manhwa", "manhua", "web_novel"):
        pool = []
        for r in rc:
            if r.get("reading_category") != cat:
                continue
            if (r.get("absa_review_source") or "mal_anilist") == "bangumi_comments":
                continue
            if not r.get("aspects"):
                continue
            aid = str(r.get("anilist_id") or r["id"])
            ent = raw_bgm.get(aid) or raw_bgm.get(str(r["id"]))
            if isinstance(ent, dict) and ent.get("bgm_id") and int(ent.get("votes") or 0) >= 30:
                pool.append((int(ent.get("votes") or 0), r, int(ent["bgm_id"])))
        pool.sort(key=lambda x: x[0], reverse=True)
        for _, r, bid in pool[:per_cat]:
            out.append({"id": str(r["id"]), "cat": cat, "en": str(r.get("en") or "")[:60], "bgm_id": bid})
    return out


def _fit_affine(xs: List[float], ys: List[float]) -> tuple[float, float]:
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    var = sum((x - mx) ** 2 for x in xs)
    if var < 1e-8:
        return my - mx, 1.0
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / var
    slope = max(0.3, min(1.8, slope))
    return my - slope * mx, slope


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cat", type=int, default=8)
    args = ap.parse_args()

    rc = json.loads(RC_PATH.read_text(encoding="utf-8"))
    by_id = {str(r["id"]): r for r in rc}
    raw_bgm = (json.loads(RAW_PATH.read_text(encoding="utf-8")).get("bangumi")) or {}
    targets = _select_stratified(rc, raw_bgm, per_cat=args.per_cat)
    print(f"Within-title overlap sample: {len(targets)} titles", flush=True)

    rev_cache: Dict[str, Any] = {}
    if OV_REV_GZ.exists():
        with gzip.open(OV_REV_GZ, "rt", encoding="utf-8") as gf:
            rev_cache = json.load(gf)

    stopped = ""
    for idx, t in enumerate(targets):
        if t["id"] in rev_cache:
            continue
        st, html = _get_html(f"https://bgm.tv/subject/{t['bgm_id']}/comments")
        if st in (403, 429):
            stopped = f"http_{st}_at_{idx}"
            print(f"[STOP] {stopped}", flush=True)
            break
        if "cf-challenge" in html.lower() or "turnstile" in html.lower():
            stopped = f"challenge_at_{idx}"
            break
        cs = _parse_comments(html) if st == 200 else []
        rev_cache[t["id"]] = {"bgm_id": t["bgm_id"], "cat": t["cat"], "status": st, "comments": cs}
        print(f"  [fetch {idx+1}/{len(targets)}] {t['id']} ({t['cat']}) bgm={t['bgm_id']}: {len(cs)} comments", flush=True)
        time.sleep(0.95 + random.uniform(0.1, 0.35))

    tmp_gz = Path(str(OV_REV_GZ) + ".tmp")
    with gzip.open(tmp_gz, "wt", encoding="utf-8") as gf:
        json.dump(rev_cache, gf, ensure_ascii=False, separators=(",", ":"))
    tmp_gz.replace(OV_REV_GZ)

    ov_absa: Dict[str, Any] = json.loads(OV_ABSA_CACHE.read_text(encoding="utf-8")) if OV_ABSA_CACHE.exists() else {}
    url, q_model, q_keys = _load_keys()
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()

    todo = [t for t in targets if len((rev_cache.get(t["id"]) or {}).get("comments") or []) >= 3 and (t["id"] not in ov_absa or "qwen" not in ov_absa[t["id"]] or "gemini" not in ov_absa[t["id"]])]
    print(f"Scoring {len(todo)} overlap titles blindly (Qwen + Gemini)...", flush=True)

    def _sec(tid: str) -> str:
        it = by_id[tid]
        cs = rev_cache[tid]["comments"][:12]
        body = "\n".join(f"- {c['body'][:240]}" for c in cs)
        return f"=== ID: {tid} | Title: {it.get('en')} | Category: {it.get('reading_category')} ===\n{body[:1600]}"

    q_todo = [t["id"] for t in todo if "qwen" not in (ov_absa.get(t["id"]) or {})]
    for i in range(0, len(q_todo), 2):
        t0 = time.monotonic()
        batch = q_todo[i : i + 2]
        prompt = "\n\n".join(_sec(tid) for tid in batch)
        res = _call_groq(url, q_model, q_keys[(i // 2) % len(q_keys)], prompt, max_tok=920) if q_keys else {}
        for tid in batch:
            if isinstance(res.get(tid), dict):
                ent = dict(ov_absa.get(tid) or {})
                ent["qwen"] = _clean_asp(res[tid].get("aspects"))
                ov_absa[tid] = ent
        OV_ABSA_CACHE.write_text(json.dumps(ov_absa, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"  [Qwen] {i//2+1}/{(len(q_todo)+1)//2}: +{sum(1 for tid in batch if tid in res)}/{len(batch)}", flush=True)
        elapsed = time.monotonic() - t0
        if i + 2 < len(q_todo) and elapsed < 12.0:
            time.sleep(12.0 - elapsed)

    g_todo = [t["id"] for t in todo if "gemini" not in (ov_absa.get(t["id"]) or {})]
    for i in range(0, len(g_todo), 8):
        batch = g_todo[i : i + 8]
        prompt = "\n\n".join(_sec(tid) for tid in batch)
        res = _call_gemini(gem_key, prompt) if gem_key else {}
        for tid in batch:
            if isinstance(res.get(tid), dict):
                ent = dict(ov_absa.get(tid) or {})
                ent["gemini"] = _clean_asp(res[tid].get("aspects"))
                ov_absa[tid] = ent
        OV_ABSA_CACHE.write_text(json.dumps(ov_absa, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"  [Gemini] {i//8+1}/{(len(g_todo)+7)//8}: +{sum(1 for tid in batch if tid in res)}/{len(batch)}", flush=True)
        time.sleep(1.5)

    # Compare within-title BGM_ABSA vs MAL/AL_ABSA
    base_absa = json.loads(ABSA_CACHE.read_text(encoding="utf-8"))
    pairs: List[Dict[str, Any]] = []
    axis_diffs: Dict[str, List[float]] = {k: [] for k in AXES}
    for t in targets:
        tid = t["id"]
        b_ent = ov_absa.get(tid) or {}
        m_ent = base_absa.get(tid) or {}
        b_asp = {}
        for ax in AXES:
            vs = [float(b_ent[m][ax]) for m in ("qwen", "gemini") if isinstance(b_ent.get(m), dict) and b_ent[m].get(ax) is not None]
            b_asp[ax] = sum(vs) / len(vs) if vs else None
        bm = _mean_asp(b_asp)
        mm = _mean_asp(m_ent.get("aspects"))
        if bm is None or mm is None:
            continue
        aid = str(by_id[tid].get("anilist_id") or tid)
        bgm_sc = (raw_bgm.get(aid) or raw_bgm.get(tid) or {}).get("score")
        pairs.append(
            {
                "id": tid,
                "cat": t["cat"],
                "en": t["en"],
                "bgm_absa": round(bm, 3),
                "mal_al_absa": round(mm, 3),
                "diff_bgm_minus_mal": round(bm - mm, 3),
                "bgm_score": float(bgm_sc) if bgm_sc else None,
            }
        )
        m_asp = m_ent.get("aspects") or {}
        for ax in AXES:
            if b_asp.get(ax) is not None and m_asp.get(ax) is not None:
                axis_diffs[ax].append(float(b_asp[ax]) - float(m_asp[ax]))

    diffs = [p["diff_bgm_minus_mal"] for p in pairs]
    xs = [p["bgm_absa"] for p in pairs]
    ys = [p["mal_al_absa"] for p in pairs]
    ci_lo, ci_hi = _bootstrap_mean_ci(diffs)
    mean_shift = round(statistics.mean(diffs), 3) if diffs else None

    # 5-fold CV comparing raw vs mean-shift vs affine alignment
    raw_err, shift_err, aff_err = [], [], []
    if len(pairs) >= 10:
        for idx_p in range(len(pairs)):
            fold = idx_p % 5
            tr_x = [xs[j] for j in range(len(pairs)) if j % 5 != fold]
            tr_y = [ys[j] for j in range(len(pairs)) if j % 5 != fold]
            mu_d = statistics.mean(y - x for x, y in zip(tr_x, tr_y, strict=True))
            icpt, slp = _fit_affine(tr_x, tr_y)
            x, y = xs[idx_p], ys[idx_p]
            raw_err.append(abs(x - y))
            shift_err.append(abs((x + mu_d) - y))
            aff_err.append(abs((icpt + slp * x) - y))

    bgm_pairs = [(p["bgm_absa"], p["bgm_score"]) for p in pairs if p["bgm_score"] is not None]
    # Format heterogeneity test: Kruskal-Wallis across the 5 categories + pairwise bootstrap CI
    cat_order = ("manga", "light_novel", "manhwa", "manhua", "web_novel")
    cat_groups = {
        c: [p["diff_bgm_minus_mal"] for p in pairs if p["cat"] == c]
        for c in cat_order
        if any(p["cat"] == c for p in pairs)
    }
    kw_result: Dict[str, Any] = {}
    if len(cat_groups) >= 2 and all(len(v) >= 2 for v in cat_groups.values()):
        from scipy.stats import kruskal as _kruskal

        stat, pval = _kruskal(*cat_groups.values())
        rng_p = random.Random(42)
        pair_diffs: List[Dict[str, Any]] = []
        keys = list(cat_groups.keys())
        for i_c in range(len(keys)):
            for j_c in range(i_c + 1, len(keys)):
                a_k, b_k = keys[i_c], keys[j_c]
                ga, gb = cat_groups[a_k], cat_groups[b_k]
                obs_d = statistics.mean(ga) - statistics.mean(gb)
                boots = sorted(
                    statistics.mean(rng_p.choice(ga) for _ in range(len(ga)))
                    - statistics.mean(rng_p.choice(gb) for _ in range(len(gb)))
                    for _ in range(1000)
                )
                lo_d, hi_d = round(boots[25], 3), round(boots[975], 3)
                pair_diffs.append(
                    {
                        "pair": f"{a_k}_minus_{b_k}",
                        "diff": round(obs_d, 3),
                        "ci95": [lo_d, hi_d],
                        "excludes_zero": bool(lo_d > 0.0 or hi_d < 0.0),
                    }
                )
        kw_result = {
            "h_statistic": round(float(stat), 4),
            "p_value": round(float(pval), 4),
            "significant_p05": bool(float(pval) < 0.05),
            "verdict": "FORMAT_SPECIFIC_SHIFT" if float(pval) < 0.05 else "GLOBAL_SHIFT_CONSISTENT",
            "pairwise_bootstrap_ci95": pair_diffs,
        }

    report = {
        "schema": "reading_bangumi_within_title_audit_v1",
        "n_pairs": len(pairs),
        "stopped_reason": stopped or "completed",
        "within_title_shift_bgm_minus_mal_al": mean_shift,
        "ci95_shift": [ci_lo, ci_hi],
        "spearman_bgm_vs_mal_al_absa": _spearman(xs, ys),
        "spearman_bgm_absa_vs_bgm_score": _spearman([a for a, _ in bgm_pairs], [b for _, b in bgm_pairs]),
        "oof_mae": {
            "raw": round(statistics.mean(raw_err), 3) if raw_err else None,
            "mean_shift": round(statistics.mean(shift_err), 3) if shift_err else None,
            "affine": round(statistics.mean(aff_err), 3) if aff_err else None,
        },
        "by_axis_shift": {
            ax: {"n": len(vs), "mean_shift": round(statistics.mean(vs), 3)}
            for ax, vs in axis_diffs.items() if vs
        },
        "by_category_shift": {
            c: {
                "n": sum(1 for p in pairs if p["cat"] == c),
                "mean_shift": round(statistics.mean(p["diff_bgm_minus_mal"] for p in pairs if p["cat"] == c), 3),
            }
            for c in cat_order
            if any(p["cat"] == c for p in pairs)
        },
        "kruskal_wallis_by_category": kw_result,
        "recommendation": (
            "APPLY_SHIFT_ALIGNMENT"
            if (shift_err and raw_err and statistics.mean(shift_err) < statistics.mean(raw_err) - 0.08)
            else "KEEP_SEPARATE_DOMAIN_TAG"
        ),
        "pairs": pairs,
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[DONE] within-title n={len(pairs)}, shift={mean_shift} {report['ci95_shift']}, rho_vs_mal={report['spearman_bgm_vs_mal_al_absa']}, rho_vs_bgm={report['spearman_bgm_absa_vs_bgm_score']}, oof_mae={report['oof_mae']}, rec={report['recommendation']}", flush=True)


if __name__ == "__main__":
    main()
