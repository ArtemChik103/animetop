"""
Build v1.83.0 rev_adj Source-Provenance Audit, compact per-title rev_source_map.json,
and Reading Edition apples-to-apples live-HTML review-sort audit:
  - public/data/rev_adj_provenance_audit.json
  - public/data/rev_source_map.json
"""

from __future__ import annotations

import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from scipy.stats import spearmanr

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


def _era(yr: int) -> str:
    if yr >= 2022:
        return "2022–2026"
    if yr >= 2015:
        return "2015–2021"
    if yr >= 2000:
        return "2000–2014"
    return "<2000"


def _review_stats(revs: List[Dict[str, Any]]) -> Dict[str, float]:
    scores = [float(r["score"]) for r in revs if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10]
    return {
        "mean": float(np.mean(scores)) if scores else 0.0,
        "std": float(np.std(scores)) if len(scores) >= 2 else 0.0,
        "low4_pct": float(np.mean([100.0 if s <= 4 else 0.0 for s in scores])) if scores else 0.0,
    }


def _year_of_review(r: Dict[str, Any]) -> int:
    d = str(r.get("date") or "")
    if len(d) >= 4 and d[:4].isdigit():
        return int(d[:4])
    return 0


def build_provenance(catalog: List[Dict[str, Any]], reading: List[Dict[str, Any]]) -> Dict[str, Any]:
    supp = _load_gz("data/jikan_reviews_supplement.json.gz")
    newc = _load_gz("data/mal_reviews_newest_cache.json.gz")
    sugc = _load_gz("data/mal_reviews_suggested_cache.json.gz")

    era_order = ["<2000", "2000–2014", "2015–2021", "2022–2026"]
    src_order = ["supp_only", "both_new_supp", "newest_only", "none"]
    era_counts: Dict[str, Counter[str]] = {e: Counter() for e in era_order}
    by_src: Dict[str, List[Dict[str, Any]]] = {s: [] for s in src_order}
    src_map: Dict[str, str] = {}

    for x in catalog:
        mid = str(x.get("mal_id") or x.get("id") or "")
        yr = int(x.get("year") or 0)
        era = _era(yr)
        in_s = mid in supp and isinstance(supp[mid], list) and len(supp[mid]) > 0
        in_n = mid in newc and isinstance(newc[mid], list) and len(newc[mid]) > 0
        if in_n and in_s:
            src = "both_new_supp"
            src_map[mid] = "B"
        elif in_n:
            src = "newest_only"
            src_map[mid] = "N"
        elif in_s:
            src = "supp_only"
            src_map[mid] = "S"
        else:
            src = "none"
        era_counts[era][src] += 1

        cult = x.get("cultural") if isinstance(x.get("cultural"), dict) else {}
        z_east = cult.get("z_east")
        mal = float(x.get("mal_score") or 0.0)
        rev_adj = float(x.get("rev_adj") or 0.0)
        cqi_no_rev = float(x.get("cqi_rank") or 0.0) - rev_adj
        cqi_on = float(x.get("cqi_rank") or 0.0)
        by_src[src].append({
            "mal_id": mid,
            "year": yr,
            "era": era,
            "rev_adj": rev_adj,
            "z_east": float(z_east) if z_east is not None else None,
            "cqi_on": cqi_on,
            "cqi_off": cqi_no_rev,
            "mal": mal,
        })

    # Write compact rev_source_map.json (~14 KB minified)
    dump_min(OUT_DIR / "rev_source_map.json", src_map)

    era_matrix = []
    for e in era_order:
        tot = sum(era_counts[e].values())
        row: Dict[str, Any] = {"era": e, "total": tot}
        for s in src_order:
            c = int(era_counts[e][s])
            row[s] = c
            row[f"{s}_pct"] = round(100.0 * c / max(1, tot), 1)
        era_matrix.append(row)

    src_summary = []
    for s in src_order:
        rows = by_src[s]
        rev_vals = np.array([r["rev_adj"] for r in rows], dtype=float)
        with_e = [r for r in rows if r["z_east"] is not None]
        delta_rho = None
        if len(with_e) >= 25:
            ze = np.array([r["z_east"] for r in with_e], dtype=float)
            rho_on = float(spearmanr(np.array([r["cqi_on"] for r in with_e]), ze).statistic)
            rho_off = float(spearmanr(np.array([r["cqi_off"] for r in with_e]), ze).statistic)
            delta_rho = round(rho_on - rho_off, 4)
        # Inspect review publication year distribution in supplement vs newest
        yrs_supp = [_year_of_review(r) for r in rows if r["mal_id"] in supp for r in supp[r["mal_id"]] if isinstance(r, dict)]
        yrs_supp_v = [y for y in yrs_supp if 2005 <= y <= 2027]
        src_summary.append({
            "source": s,
            "n_titles": len(rows),
            "mean_rev_adj": round(float(rev_vals.mean()), 4) if len(rev_vals) else 0.0,
            "ci95_rev_adj": boot_ci(rev_vals, iters=1200) if len(rev_vals) >= 10 else None,
            "pct_nonzero_rev_adj": round(100.0 * float(np.mean(np.abs(rev_vals) > 0.001)), 1) if len(rev_vals) else 0.0,
            "n_with_z_east": len(with_e),
            "delta_rho_rev_on_minus_off": delta_rho,
            "mean_supp_review_year": round(float(np.mean(yrs_supp_v)), 1) if yrs_supp_v else None,
        })

    # Reading Edition apples-to-apples live HTML check (if data/reading_mal_reviews_suggested_live.json.gz present)
    rm_new = _load_gz("data/reading_mal_reviews_newest.json.gz")
    rm_live = _load_gz("data/reading_mal_reviews_suggested_live.json.gz")
    rm_old = _load_gz("data/reading_mal_reviews.json.gz")
    rd_map: Dict[str, Dict[str, Any]] = {}
    for x in reading:
        rd_map[str(x.get("id"))] = x
        if x.get("mal_id"):
            rd_map[str(x["mal_id"])] = x

    rd_bks: Dict[str, List[Dict[str, float]]] = {"6–10y": [], "11–15y": [], "16+y": []}
    for rid, s_revs in rm_live.items():
        n_revs = rm_new.get(rid)
        it = rd_map.get(rid)
        if not it or not isinstance(s_revs, list) or not isinstance(n_revs, list):
            continue
        yr = int(it.get("year") or 0)
        if yr <= 0:
            continue
        age = max(0, REF_YEAR - yr)
        bk = "6–10y" if 6 <= age <= 10 else "11–15y" if 11 <= age <= 15 else "16+y" if age >= 16 else ""
        if not bk:
            continue
        n_users = {str(r.get("username") or "") for r in n_revs if isinstance(r, dict)}
        s_disj = [r for r in s_revs if isinstance(r, dict) and r.get("score") is not None and str(r.get("username") or "") not in n_users]
        n_val = [r for r in n_revs if isinstance(r, dict) and r.get("score") is not None]
        if len(n_val) < 3 or len(s_disj) < 3:
            continue
        ns = _review_stats(n_val)
        ss = _review_stats(s_disj)
        old_revs = rm_old.get(rid) or []
        old_disj = [r for r in old_revs if isinstance(r, dict) and r.get("score") is not None and str(r.get("username") or "") not in n_users]
        os_st = _review_stats(old_disj) if len(old_disj) >= 3 else None
        rd_bks[bk].append({
            "ns_live": ns["mean"] - ss["mean"],
            "n_low4": ns["low4_pct"],
            "s_low4": ss["low4_pct"],
            "n_std": ns["std"],
            "s_std": ss["std"],
            "ns_old": (ns["mean"] - os_st["mean"]) if os_st else float("nan"),
        })

    rd_live_buckets = []
    for bk in ("6–10y", "11–15y", "16+y"):
        sub = rd_bks[bk]
        if not sub:
            continue
        arr = np.array([r["ns_live"] for r in sub], dtype=float)
        old_arr = np.array([r["ns_old"] for r in sub if not np.isnan(r["ns_old"])], dtype=float)
        rd_live_buckets.append({
            "bucket": bk,
            "n_live_paired": len(sub),
            "newest_minus_suggested_live": round(float(arr.mean()), 4),
            "ci95": boot_ci(arr, iters=1200) if len(arr) >= 5 else None,
            "newest_low4_pct": round(float(np.mean([r["n_low4"] for r in sub])), 1),
            "suggested_low4_pct": round(float(np.mean([r["s_low4"] for r in sub])), 1),
            "newest_score_std": round(float(np.mean([r["n_std"] for r in sub])), 3),
            "suggested_score_std": round(float(np.mean([r["s_std"] for r in sub])), 3),
            "newest_minus_old_cache": round(float(old_arr.mean()), 4) if len(old_arr) else None,
        })

    rd_total_live = sum(b["n_live_paired"] for b in rd_live_buckets)
    # Also compute Anime supplement-vs-live-suggested mean shift across titles having all 3!
    triple_diffs = []
    for mid, sr in sugc.items():
        if mid in supp and mid in newc and isinstance(sr, list) and isinstance(supp[mid], list) and isinstance(newc[mid], list):
            s_sc = [float(r["score"]) for r in sr if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10]
            j_sc = [float(r["score"]) for r in supp[mid] if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10]
            n_sc = [float(r["score"]) for r in newc[mid] if isinstance(r, dict) and r.get("score") is not None and 1 <= float(r["score"]) <= 10]
            if len(s_sc) >= 3 and len(j_sc) >= 3 and len(n_sc) >= 3:
                triple_diffs.append((float(np.mean(n_sc)), float(np.mean(j_sc)), float(np.mean(s_sc))))
    triple_summary = None
    if triple_diffs:
        arr_t = np.array(triple_diffs, dtype=float)
        triple_summary = {
            "n_triple_cached": len(triple_diffs),
            "mean_newest": round(float(arr_t[:, 0].mean()), 3),
            "mean_jikan_supp": round(float(arr_t[:, 1].mean()), 3),
            "mean_live_suggested": round(float(arr_t[:, 2].mean()), 3),
            "newest_minus_jikan": round(float((arr_t[:, 0] - arr_t[:, 1]).mean()), 4),
            "newest_minus_live_suggested": round(float((arr_t[:, 0] - arr_t[:, 2]).mean()), 4),
            "jikan_minus_live_suggested": round(float((arr_t[:, 1] - arr_t[:, 2]).mean()), 4),
        }

    # Check how many 2022-26 anime now have newest cached (including v1.83 live expansion)
    none_2022 = era_counts["2022–2026"]["none"]
    tot_2022 = sum(era_counts["2022–2026"].values())

    return {
        "schema": "rev_adj_provenance_audit_v1",
        "generated_at": "2027-01-02",
        "catalog_total": len(catalog),
        "newest_cache_keys": len(newc),
        "suggested_cache_keys": len(sugc),
        "supplement_cache_keys": len(supp),
        "rev_source_map_keys": len(src_map),
        "era_provenance_matrix": era_matrix,
        "by_source_summary": src_summary,
        "anime_triple_source_comparison": triple_summary,
        "reading_live_apples_to_apples": {
            "total_live_paired": rd_total_live,
            "buckets": rd_live_buckets,
        },
        "none_2022_2026_count": none_2022,
        "none_2022_2026_pct": round(100.0 * none_2022 / max(1, tot_2022), 1),
        "verdict": (
            f"Strong era provenance skew in frozen v1.x: <2000 is {era_matrix[0]['supp_only_pct']}% legacy Jikan (supp_only) "
            f"vs {era_matrix[3]['none_pct']}% unreviewed in 2022–2026. "
            f"Across {triple_summary['n_triple_cached'] if triple_summary else 0} triple-cached anime, "
            f"legacy Jikan runs warmer than live HTML sort=suggested by "
            f"{triple_summary['jikan_minus_live_suggested']:+.3f}★ "
            f"(live Reading n={rd_total_live} apples-to-apples check included)."
            if triple_summary
            else f"Era provenance skew mapped across {len(catalog)} titles."
        ),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))
    res = build_provenance(catalog, reading)
    dump_min(OUT_DIR / "rev_adj_provenance_audit.json", res)
    print(f"[OK] rev_adj_provenance_audit.json (rev_source_map={res['rev_source_map_keys']} keys)")
    for row in res["era_provenance_matrix"]:
        print(f"  {row['era']:9s} tot={row['total']:4d} | supp={row['supp_only']:3d} ({row['supp_only_pct']:4.1f}%) both={row['both_new_supp']:3d} new={row['newest_only']:2d} none={row['none']:3d} ({row['none_pct']:4.1f}%)")
    if res["anime_triple_source_comparison"]:
        t = res["anime_triple_source_comparison"]
        print(f"  TRIPLE (n={t['n_triple_cached']}): newest={t['mean_newest']:.3f} jikan={t['mean_jikan_supp']:.3f} live_sug={t['mean_live_suggested']:.3f} | j−sug={t['jikan_minus_live_suggested']:+.3f} n−j={t['newest_minus_jikan']:+.3f} n−sug={t['newest_minus_live_suggested']:+.3f}")
    print(f"  Reading live paired={res['reading_live_apples_to_apples']['total_live_paired']}:", res["reading_live_apples_to_apples"]["buckets"])


if __name__ == "__main__":
    main()
