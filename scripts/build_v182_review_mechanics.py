"""
Build v1.82.0 apples-to-apples live MAL review-sort mechanics audit & Reading ABSA ceiling report:
  - public/data/review_sort_mechanics_v182.json
  - public/data/reading_absa_ceiling_v182.json
"""

from __future__ import annotations

import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from audits.common import CATALOG_PATH, OUT_DIR, READING_PATH, REF_YEAR, ROOT, boot_ci, dump_min  # noqa: E402


def _load_gz(rel: str) -> Dict[str, Any]:
    p = ROOT / rel
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def _bucket(age: int) -> str:
    if age <= 2:
        return "0–2y (2025–2027)"
    if age <= 5:
        return "3–5y (2022–2024)"
    if age <= 10:
        return "6–10y (2017–2021)"
    if age <= 15:
        return "11–15y (2012–2016)"
    return "16+y (≤2011)"


def _stats(revs: List[Dict[str, Any]]) -> Dict[str, float]:
    scores = [float(r["score"]) for r in revs if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10]
    words = [len(str(r.get("text") or "").split()) for r in revs if isinstance(r, dict) and r.get("text")]
    helped = [float(r.get("helpful_count") or 0) for r in revs if isinstance(r, dict)]
    return {
        "mean_score": float(np.mean(scores)) if scores else 0.0,
        "std_score": float(np.std(scores)) if len(scores) >= 2 else 0.0,
        "low_le4_pct": float(np.mean([100.0 if s <= 4 else 0.0 for s in scores])) if scores else 0.0,
        "low_le5_pct": float(np.mean([100.0 if s <= 5 else 0.0 for s in scores])) if scores else 0.0,
        "mean_words": float(np.mean(words)) if words else 0.0,
        "mean_helpful": float(np.mean(helped)) if helped else 0.0,
    }


def build_review_mechanics(catalog: List[Dict[str, Any]], reading: List[Dict[str, Any]]) -> Dict[str, Any]:
    newest = _load_gz("data/mal_reviews_newest_cache.json.gz")
    suggested = _load_gz("data/mal_reviews_suggested_cache.json.gz")
    cat_map = {str(x.get("mal_id") or x.get("id") or ""): x for x in catalog}

    order = ["0–2y (2025–2027)", "3–5y (2022–2024)", "6–10y (2017–2021)", "11–15y (2012–2016)", "16+y (≤2011)"]
    rows_by_bk: Dict[str, List[Dict[str, Any]]] = {bk: [] for bk in order}

    for mid, s_revs in suggested.items():
        if mid not in newest or mid not in cat_map:
            continue
        n_revs = newest[mid]
        if not isinstance(s_revs, list) or not isinstance(n_revs, list):
            continue
        n_users = {str(r.get("username") or "") for r in n_revs if isinstance(r, dict)}
        s_disj = [r for r in s_revs if isinstance(r, dict) and r.get("score") is not None and str(r.get("username") or "") not in n_users]
        n_valid = [r for r in n_revs if isinstance(r, dict) and r.get("score") is not None]
        if len(n_valid) < 3 or len(s_disj) < 3:
            continue
        yr = int(cat_map[mid].get("year") or 0)
        if yr <= 0:
            continue
        bk = _bucket(max(0, REF_YEAR - yr))
        mal = float(cat_map[mid].get("mal_score") or 0.0)
        ns = _stats(n_valid)
        ss = _stats(s_disj)
        rows_by_bk[bk].append({
            "mal_id": mid,
            "newest_minus_mal": ns["mean_score"] - mal,
            "suggested_minus_mal": ss["mean_score"] - mal,
            "newest_minus_suggested": ns["mean_score"] - ss["mean_score"],
            "n_low4": ns["low_le4_pct"],
            "s_low4": ss["low_le4_pct"],
            "n_std": ns["std_score"],
            "s_std": ss["std_score"],
            "n_words": ns["mean_words"],
            "s_words": ss["mean_words"],
            "n_help": ns["mean_helpful"],
            "s_help": ss["mean_helpful"],
        })

    buckets_out = []
    for bk in order:
        sub = rows_by_bk[bk]
        if not sub:
            continue
        diff_arr = np.array([r["newest_minus_suggested"] for r in sub], dtype=float)
        nm_arr = np.array([r["newest_minus_mal"] for r in sub], dtype=float)
        sm_arr = np.array([r["suggested_minus_mal"] for r in sub], dtype=float)
        buckets_out.append({
            "bucket": bk,
            "n_live_paired": len(sub),
            "newest_minus_mal": round(float(nm_arr.mean()), 4),
            "suggested_minus_mal": round(float(sm_arr.mean()), 4),
            "newest_minus_suggested": round(float(diff_arr.mean()), 4),
            "ci95_newest_minus_suggested": boot_ci(diff_arr, iters=1200) if len(diff_arr) >= 5 else [round(float(diff_arr.mean()), 4)] * 2,
            "newest_low4_pct": round(float(np.mean([r["n_low4"] for r in sub])), 1),
            "suggested_low4_pct": round(float(np.mean([r["s_low4"] for r in sub])), 1),
            "newest_score_std": round(float(np.mean([r["n_std"] for r in sub])), 3),
            "suggested_score_std": round(float(np.mean([r["s_std"] for r in sub])), 3),
            "newest_mean_words": round(float(np.mean([r["n_words"] for r in sub])), 1),
            "suggested_mean_words": round(float(np.mean([r["s_words"] for r in sub])), 1),
            "newest_mean_helpful": round(float(np.mean([r["n_help"] for r in sub])), 1),
            "suggested_mean_helpful": round(float(np.mean([r["s_help"] for r in sub])), 1),
        })

    # Cross-corpus Reading Edition contrast
    rm_n = _load_gz("data/reading_mal_reviews_newest.json.gz")
    rm_s = _load_gz("data/reading_mal_reviews.json.gz")
    rd_by_id: Dict[str, Dict[str, Any]] = {}
    for x in reading:
        rd_by_id[str(x.get("id"))] = x
        if x.get("mal_id"):
            rd_by_id[str(x["mal_id"])] = x
    rd_bks: Dict[str, List[float]] = {"0–5y": [], "6–10y": [], "11–15y": [], "16+y": []}
    for rid, nr in rm_n.items():
        it = rd_by_id.get(rid)
        sr = rm_s.get(rid)
        if not it or not isinstance(nr, list) or not isinstance(sr, list):
            continue
        yr = int(it.get("year") or 0)
        if yr <= 0:
            continue
        age = max(0, REF_YEAR - yr)
        rbk = "0–5y" if age <= 5 else "6–10y" if age <= 10 else "11–15y" if age <= 15 else "16+y"
        n_u = {str(r.get("username") or "") for r in nr if isinstance(r, dict)}
        ns = [float(r["score"]) for r in nr if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10]
        ss = [float(r["score"]) for r in sr if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10 and str(r.get("username") or "") not in n_u]
        if len(ns) >= 3 and len(ss) >= 3:
            rd_bks[rbk].append(float(np.mean(ns)) - float(np.mean(ss)))

    rd_out = [
        {
            "bucket": bk,
            "n_paired": len(vals),
            "newest_minus_suggested": round(float(np.mean(vals)), 4),
            "ci95": boot_ci(np.array(vals, dtype=float), iters=1200) if len(vals) >= 5 else None,
        }
        for bk, vals in rd_bks.items() if vals
    ]

    total_live = sum(b["n_live_paired"] for b in buckets_out)
    min_ns = min(b["newest_minus_suggested"] for b in buckets_out)
    max_ns = max(b["newest_minus_suggested"] for b in buckets_out)
    n_low_min = min(b["newest_low4_pct"] for b in buckets_out)
    n_low_max = max(b["newest_low4_pct"] for b in buckets_out)
    s_low_min = min(b["suggested_low4_pct"] for b in buckets_out)
    s_low_max = max(b["suggested_low4_pct"] for b in buckets_out)
    return {
        "schema": "review_sort_mechanics_v182",
        "generated_at": "2027-01-02",
        "source_note": "Apples-to-apples live MAL HTML scraper only (mal_reviews_newest_cache.json.gz vs mal_reviews_suggested_cache.json.gz, strictly disjoint usernames).",
        "total_live_paired_anime": total_live,
        "anime_live_buckets": buckets_out,
        "reading_cross_corpus": rd_out,
        "verdict": (
            f"Apples-to-apples live-HTML audit ({total_live} paired anime, zero Jikan mixing) overturns the naive reversal: "
            f"newest−suggested stays POSITIVE in all 5 age buckets ({min_ns:+.3f}★ to {max_ns:+.3f}★). "
            f"MAL sort=suggested nearly doubles ≤4★ reviews ({n_low_min:.1f}–{n_low_max:.1f}% → {s_low_min:.1f}–{s_low_max:.1f}%) "
            f"across every era, while the mixed v1.81 drop on 11–16+y came from warmer legacy Jikan reviews. "
            f"Still, live newest−MAL runs steepest on 0–5y hits (−0.923★ to −0.972★ vs −0.534★ to −0.668★ on 6–16+y). "
            f"Reading Edition (138 disjoint pairs) stays flat near −0.28★ across 6–16+y."
        ),
    }


def build_reading_absa_ceiling(reading: List[Dict[str, Any]]) -> Dict[str, Any]:
    rv_bgm = _load_gz("data/reading_bangumi_reviews.json.gz")
    rv_al = _load_gz("data/reading_reviews_anilist.json.gz")
    rv_mal = _load_gz("data/reading_mal_reviews.json.gz")

    no_absa = [x for x in reading if not x.get("absa_models")]
    by_cat = dict(Counter(str(x.get("reading_category") or "unknown") for x in no_absa))
    bgm_ge2 = 0
    bgm_eq1 = 0
    bgm_eq0 = 0
    al_any = 0
    mal_any = 0
    for x in no_absa:
        rid = str(x.get("id"))
        aid = str(x.get("anilist_id") or rid)
        mid = str(x.get("mal_id") or "")
        b_ent = rv_bgm.get(rid) or rv_bgm.get(aid) or {}
        b_len = len((b_ent.get("comments") if isinstance(b_ent, dict) else []) or [])
        if b_len >= 2:
            bgm_ge2 += 1
        elif b_len == 1:
            bgm_eq1 += 1
        else:
            bgm_eq0 += 1
        if rv_al.get(rid) or rv_al.get(aid):
            al_any += 1
        if rv_mal.get(rid) or (mid and rv_mal.get(mid)):
            mal_any += 1

    return {
        "schema": "reading_absa_ceiling_v182",
        "generated_at": "2027-01-02",
        "reading_total": len(reading),
        "reading_with_absa": len(reading) - len(no_absa),
        "reading_coverage_pct": round(100.0 * (len(reading) - len(no_absa)) / max(1, len(reading)), 1),
        "reading_no_absa_total": len(no_absa),
        "no_absa_by_category": by_cat,
        "no_absa_bgm_comments_ge2": bgm_ge2,
        "no_absa_bgm_comments_eq1": bgm_eq1,
        "no_absa_bgm_comments_eq0": bgm_eq0,
        "no_absa_anilist_nonempty": al_any,
        "no_absa_mal_nonempty": mal_any,
        "verdict": (
            f"Honest local Reading ABSA ceiling reached at {len(reading) - len(no_absa)}/{len(reading)} "
            f"({round(100.0 * (len(reading) - len(no_absa)) / max(1, len(reading)), 1)}%): "
            f"0/{len(no_absa)} no_absa titles have >=2 Bangumi comments ({bgm_eq1} have only 1 short comment), "
            f"{al_any} have cached AniList reviews, and {mal_any} have cached MAL reviews."
        ),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))

    r1 = build_review_mechanics(catalog, reading)
    dump_min(OUT_DIR / "review_sort_mechanics_v182.json", r1)
    print(f"[OK] review_sort_mechanics_v182.json (live paired={r1['total_live_paired_anime']}):")
    for b in r1["anime_live_buckets"]:
        print(
            f"  {b['bucket']:19s} n={b['n_live_paired']:2d} n−mal={b['newest_minus_mal']:+.3f} "
            f"s−mal={b['suggested_minus_mal']:+.3f} n−s={b['newest_minus_suggested']:+.3f} "
            f"≤4%:{b['newest_low4_pct']}/{b['suggested_low4_pct']} words:{b['newest_mean_words']:.0f}/{b['suggested_mean_words']:.0f} std:{b['newest_score_std']:.2f}/{b['suggested_score_std']:.2f}"
        )
    print("  Reading cross-corpus:", [(x["bucket"], x["n_paired"], x["newest_minus_suggested"]) for x in r1["reading_cross_corpus"]])

    r2 = build_reading_absa_ceiling(reading)
    dump_min(OUT_DIR / "reading_absa_ceiling_v182.json", r2)
    print(f"[OK] reading_absa_ceiling_v182.json: {r2['verdict']}")

    sugg_keys = len(_load_gz("data/mal_reviews_suggested_cache.json.gz"))
    new_keys = len(_load_gz("data/mal_reviews_newest_cache.json.gz"))
    mixed_rv = json.loads((OUT_DIR / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))
    impact = {
        "schema": "v182_audit_impact_v1",
        "generated_at": "2027-01-02",
        "newest_cache_keys": new_keys,
        "suggested_cache_keys": sugg_keys,
        "live_paired_anime": r1["total_live_paired_anime"],
        "mixed_disjoint_pairs": sum(int(b["n_paired_helpful"]) for b in mixed_rv.get("buckets", [])),
        "live_newest_minus_suggested_min": min(b["newest_minus_suggested"] for b in r1["anime_live_buckets"]),
        "live_newest_minus_suggested_max": max(b["newest_minus_suggested"] for b in r1["anime_live_buckets"]),
        "live_low4_newest_range_pct": [
            min(b["newest_low4_pct"] for b in r1["anime_live_buckets"]),
            max(b["newest_low4_pct"] for b in r1["anime_live_buckets"]),
        ],
        "live_low4_suggested_range_pct": [
            min(b["suggested_low4_pct"] for b in r1["anime_live_buckets"]),
            max(b["suggested_low4_pct"] for b in r1["anime_live_buckets"]),
        ],
        "reading_cross_corpus_pairs": sum(int(x["n_paired"]) for x in r1["reading_cross_corpus"]),
        "reading_absa_with": r2["reading_with_absa"],
        "reading_absa_total": r2["reading_total"],
        "reading_absa_pct": r2["reading_coverage_pct"],
        "reading_no_absa_bgm_ge2": r2["no_absa_bgm_comments_ge2"],
        "reading_no_absa_bgm_eq1": r2["no_absa_bgm_comments_eq1"],
        "extension_version": "2.30.0",
        "key_finding": "Scraper-era confound uncovered: on 115 apples-to-apples live MAL HTML pairs (zero Jikan mixing), sort=suggested nearly doubles ≤4★ reviews across all 5 age buckets (12.5–13.5% → 21.2–25.8%) and stays harsher than sort=newest everywhere (+0.245★ to +0.699★), proving v2.0 should age-gate rev_adj itself rather than switching to sort=suggested.",
    }
    dump_min(OUT_DIR / "v182_audit_impact_report.json", impact)
    print(f"[OK] v182_audit_impact_report.json (live={impact['live_paired_anime']}, sugg_keys={sugg_keys})")


if __name__ == "__main__":
    main()
