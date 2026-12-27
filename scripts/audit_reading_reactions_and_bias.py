"""
Empirical audit of MAL 7-bucket reaction weighting schemes on Reading Edition
(manga, light_novel, manhwa, manhua, web_novel) using real cached MAL reviews
(`data/reading_mal_reviews.json.gz`) vs held-out Eastern consensus (`bangumi` / `mangadex`).

Also evaluates `sort=suggested` vs `sort=newest` front-page selection bias when
`data/reading_mal_reviews_newest.json.gz` (or `.json`) is present.
Writes `public/data/reading_reaction_weights_report.json` and (when paired data exists)
`public/data/reading_mal_sort_bias_report.json`.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import statistics
import sys
from typing import Any, Callable, Dict, List

from scipy.stats import spearmanr

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.enricher_helpers import is_review_funny_dominated  # noqa: E402
from animetop.core.student_bayes import estimate_weighted_student_t  # noqa: E402

READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
REV_PATH = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json")
NEWEST_PATH = os.path.join(BASE_DIR, "data", "reading_mal_reviews_newest.json")
OUT_RX = os.path.join(BASE_DIR, "public", "data", "reading_reaction_weights_report.json")
OUT_BIAS = os.path.join(BASE_DIR, "public", "data", "reading_mal_sort_bias_report.json")


def _load_opt(path: str) -> Dict[str, Any]:
    if os.path.exists(path + ".gz"):
        with gzip.open(path + ".gz", "rt", encoding="utf-8") as gf:
            return dict(json.load(gf))
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return dict(json.load(f))
    return {}


def _w_uniform(r: Dict[str, Any]) -> float:
    return 1.0


def _w_overall(r: Dict[str, Any]) -> float:
    return 1.0 + 0.20 * math.log1p(max(0, int(r.get("helpful_count") or 0)))


def _w_substantive(r: Dict[str, Any]) -> float:
    if is_review_funny_dominated(r):
        return 0.25
    rx = r.get("reactions") or {}
    if isinstance(rx, dict) and rx:
        sub = sum(
            max(0, int(rx.get(k) or 0))
            for k in ("nice", "love_it", "informative", "well_written", "creative")
        )
        return 1.0 + 0.20 * math.log1p(sub)
    return _w_overall(r)


def _w_analysis_2x(r: Dict[str, Any]) -> float:
    if is_review_funny_dominated(r):
        return 0.25
    rx = r.get("reactions") or {}
    if isinstance(rx, dict) and rx:
        val = (
            max(0, int(rx.get("nice") or 0))
            + max(0, int(rx.get("love_it") or 0))
            + 2
            * (
                max(0, int(rx.get("informative") or 0))
                + max(0, int(rx.get("well_written") or 0))
                + max(0, int(rx.get("creative") or 0))
            )
        )
        return 1.0 + 0.20 * math.log1p(val)
    return _w_overall(r)


def _w_funny_only(r: Dict[str, Any]) -> float:
    rx = r.get("reactions") or {}
    if isinstance(rx, dict) and rx:
        return 1.0 + 0.35 * math.log1p(max(0, int(rx.get("funny") or 0)))
    return 1.0


def _zscore_map(items: List[Dict[str, Any]], plat: str) -> Dict[str, float]:
    vals: List[tuple[str, float]] = []
    for it in items:
        sc = ((it.get("platforms") or {}).get(plat) or {}).get("score")
        if sc is not None and float(sc) > 0:
            vals.append((str(it["id"]), float(sc)))
    if len(vals) < 10:
        return {}
    xs = [v for _, v in vals]
    mu = sum(xs) / len(xs)
    sd = statistics.pstdev(xs) or 1.0
    return {rid: (v - mu) / sd for rid, v in vals}


def _mean_score(revs: List[Dict[str, Any]]) -> float | None:
    vals = [
        float(r["score"])
        for r in revs
        if isinstance(r, dict) and r.get("score") is not None and 1.0 <= float(r["score"]) <= 10.0
    ]
    return (sum(vals) / len(vals)) if len(vals) >= 5 else None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    items: List[Dict[str, Any]] = json.load(open(READING_PATH, encoding="utf-8"))
    by_id = {str(x["id"]): x for x in items}
    sug = _load_opt(REV_PATH)
    newest = _load_opt(NEWEST_PATH)

    # Prefer newest for capped titles when available; fall back to suggested
    rev_pool: Dict[str, List[Dict[str, Any]]] = {str(k): v for k, v in sug.items() if isinstance(v, list)}
    for k, v in newest.items():
        if isinstance(v, list) and v:
            rev_pool[str(k)] = v

    z_bgm = _zscore_map(items, "bangumi")
    z_mdx = _zscore_map(items, "mangadex")

    rows: List[Dict[str, Any]] = []
    rx_reviews = 0
    meme_reviews = 0
    for rid, it in by_id.items():
        revs = [
            r for r in (rev_pool.get(rid) or [])
            if isinstance(r, dict) and r.get("score") is not None and 1.0 <= float(r["score"]) <= 10.0
        ]
        if len(revs) < 5:
            continue
        shiki = ((it.get("platforms") or {}).get("shikimori") or {}).get("score")
        ezs = [z for z in (z_bgm.get(rid), z_mdx.get(rid)) if z is not None]
        if shiki is None or not ezs:
            continue
        for r in revs:
            if r.get("reactions"):
                rx_reviews += 1
            if is_review_funny_dominated(r):
                meme_reviews += 1
        rows.append({
            "rid": rid,
            "revs": revs,
            "mal": float(shiki),
            "east_z": sum(ezs) / len(ezs),
            "has_bgm": rid in z_bgm,
        })

    schemes: Dict[str, Callable[[Dict[str, Any]], float]] = {
        "uniform": _w_uniform,
        "overall_helpful": _w_overall,
        "substantive_no_meme": _w_substantive,
        "analysis_2x_no_meme": _w_analysis_2x,
        "funny_only": _w_funny_only,
    }
    results: List[Dict[str, Any]] = []
    for name, fn in schemes.items():
        mus: List[float] = []
        ezs_all: List[float] = []
        mals: List[float] = []
        diffs: List[float] = []
        for row in rows:
            sc = [float(r["score"]) for r in row["revs"]]
            ws = [fn(r) for r in row["revs"]]
            mu, _sig, _kn, _ew = estimate_weighted_student_t(sc, exogenous_weights=ws, nu=4.0)
            mus.append(mu)
            ezs_all.append(row["east_z"])
            mals.append(row["mal"])
            diffs.append(abs(mu - row["mal"]))
        rho_east = float(spearmanr(mus, ezs_all).statistic) if len(mus) >= 10 else 0.0
        rho_mal = float(spearmanr(mus, mals).statistic) if len(mus) >= 10 else 0.0
        results.append({
            "id": name,
            "n_titles": len(rows),
            "spearman_vs_east_z": round(rho_east, 4),
            "spearman_vs_mal": round(rho_mal, 4),
            "mae_vs_mal": round(sum(diffs) / max(1, len(diffs)), 4),
        })

    best_east = max(results, key=lambda r: r["spearman_vs_east_z"]) if results else {}
    rx_report = {
        "corpus": "reading_edition",
        "source_mode": "newest_when_available_else_suggested" if newest else "suggested_only",
        "n_titles_evaluated": len(rows),
        "n_reviews_with_reactions": rx_reviews,
        "n_funny_dominated_reviews": meme_reviews,
        "best_scheme_east": best_east.get("id"),
        "schemes": results,
    }
    with open(OUT_RX + ".tmp", "w", encoding="utf-8") as f:
        json.dump(rx_report, f, ensure_ascii=False, indent=2)
    os.replace(OUT_RX + ".tmp", OUT_RX)
    print(
        f"[OK] Reading reaction weights (n={len(rows)}, source={rx_report['source_mode']}, "
        f"rx_revs={rx_reviews}, funny_dom={meme_reviews}) -> {OUT_RX}",
        flush=True,
    )
    for r in results:
        print(f"  {r['id']:22s} rho_east={r['spearman_vs_east_z']:.4f}  rho_mal={r['spearman_vs_mal']:.4f}  mae={r['mae_vs_mal']:.4f}", flush=True)

    # Sort=suggested vs sort=newest bias audit (when newest cache is present)
    paired: List[Dict[str, Any]] = []
    for rid, s_revs in sug.items():
        if rid not in newest or not isinstance(s_revs, list) or len(s_revs) != 20:
            continue
        it = by_id.get(str(rid))
        if not it:
            continue
        shiki = ((it.get("platforms") or {}).get("shikimori") or {}).get("score")
        if shiki is None:
            continue
        m_sug = _mean_score(s_revs)
        m_new = _mean_score(newest[rid])
        if m_sug is None or m_new is None:
            continue
        mal = float(shiki)
        paired.append({
            "id": str(rid),
            "en": str(it.get("en") or rid),
            "reading_category": str(it.get("reading_category") or ""),
            "mal_score": round(mal, 2),
            "suggested_mean": round(m_sug, 2),
            "newest_mean": round(m_new, 2),
            "diff_suggested": round(m_sug - mal, 3),
            "diff_newest": round(m_new - mal, 3),
            "gap_newest_minus_suggested": round(m_new - m_sug, 3),
        })

    if len(paired) >= 10:
        ds = [r["diff_suggested"] for r in paired]
        dn = [r["diff_newest"] for r in paired]
        std_sug = statistics.pstdev(ds)
        std_new = statistics.pstdev(dn)
        rmse_sug = math.sqrt(sum(v * v for v in ds) / len(ds))
        rmse_new = math.sqrt(sum(v * v for v in dn) / len(dn))
        gt1_sug = sum(1 for v in ds if abs(v) > 1.0)
        gt1_new = sum(1 for v in dn if abs(v) > 1.0)
        worst = sorted(paired, key=lambda r: abs(r["diff_suggested"]) - abs(r["diff_newest"]), reverse=True)[:8]
        bias_report = {
            "corpus": "reading_edition",
            "n_paired_capped_titles": len(paired),
            "suggested": {
                "mean_bias_vs_mal": round(sum(ds) / len(ds), 4),
                "std_vs_mal": round(std_sug, 4),
                "rmse_vs_mal": round(rmse_sug, 4),
                "gt_1_count": gt1_sug,
                "gt_1_pct": round(100.0 * gt1_sug / len(paired), 1),
            },
            "newest": {
                "mean_bias_vs_mal": round(sum(dn) / len(dn), 4),
                "std_vs_mal": round(std_new, 4),
                "rmse_vs_mal": round(rmse_new, 4),
                "gt_1_count": gt1_new,
                "gt_1_pct": round(100.0 * gt1_new / len(paired), 1),
            },
            "std_reduction_pct": round(((std_new - std_sug) / max(1e-9, std_sug)) * 100.0, 1),
            "rmse_reduction_pct": round(((rmse_new - rmse_sug) / max(1e-9, rmse_sug)) * 100.0, 1),
            "largest_bias_corrections": worst,
        }
        with open(OUT_BIAS + ".tmp", "w", encoding="utf-8") as f:
            json.dump(bias_report, f, ensure_ascii=False, indent=2)
        os.replace(OUT_BIAS + ".tmp", OUT_BIAS)
        print(
            f"[OK] Reading sort bias (n={len(paired)}): suggested std={std_sug:.4f} -> newest std={std_new:.4f} "
            f"({bias_report['std_reduction_pct']}%), |d|>1: {gt1_sug} -> {gt1_new} -> {OUT_BIAS}",
            flush=True,
        )
    else:
        print(f"[INFO] Reading sort bias skipped (paired={len(paired)} < 10; newest cache len={len(newest)}).", flush=True)


if __name__ == "__main__":
    main()
