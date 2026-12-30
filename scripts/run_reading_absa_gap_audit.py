"""
Aspect-level Source vs Anime gap audit (Item 4):
Compares blind 2-model ABSA profiles of Reading Edition sources (manga/LN/manhwa/manhua/WN)
against their linked anime adaptations in catalog_index.json across shared axes
(plot, characters, pacing, plus art vs animation).

Also attaches available why_loved / why_loved_en / main_complaint / aspects into
public/data/reading_catalog.json and writes public/data/reading_absa_gap_report.json.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))
from animetop.core.enricher_helpers import is_review_funny_dominated  # noqa: E402

ANIME_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
READING_DATA_PATH = os.path.join(BASE_DIR, "data", "reading_catalog.json")
READING_ABSA_PATH = os.path.join(BASE_DIR, "data", "reading_absa_cache.json")
READING_WT_AUDIT_PATH = os.path.join(BASE_DIR, "public", "data", "reading_bangumi_within_title_audit.json")
READING_RAW_PATH = os.path.join(BASE_DIR, "data", "reading_raw_cache.json")
READING_MC_EN_PATH = os.path.join(BASE_DIR, "data", "reading_complaints_en_cache.json")
READING_MAL_REV_PATH = os.path.join(BASE_DIR, "data", "reading_mal_reviews.json")
READING_MAL_NEWEST_PATH = os.path.join(BASE_DIR, "data", "reading_mal_reviews_newest.json")
OUT_REPORT = os.path.join(BASE_DIR, "public", "data", "reading_absa_gap_report.json")
_RX_BUCKETS = ("nice", "love_it", "funny", "confusing", "informative", "well_written", "creative")


def _summarize_reactions(revs: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    totals = {b: 0 for b in _RX_BUCKETS}
    overall = 0
    meme_filtered = 0
    with_rx = 0
    for r in revs:
        if not isinstance(r, dict):
            continue
        if is_review_funny_dominated(r):
            meme_filtered += 1
        rx = r.get("reactions")
        if isinstance(rx, dict) and rx:
            with_rx += 1
            for b in _RX_BUCKETS:
                totals[b] += max(0, int(rx.get(b) or 0))
            overall += max(0, int(rx.get("overall") or 0))
    if with_rx == 0 or overall == 0:
        return None
    substantive = totals["nice"] + totals["love_it"] + totals["informative"] + totals["well_written"] + totals["creative"]
    return {
        "reviews_with_rx": with_rx,
        "overall": overall,
        "substantive": substantive,
        "meme_filtered": meme_filtered,
        "buckets": totals,
    }


def _compute_inter_model(r_absa: Dict[str, Any]) -> Dict[str, Any] | None:
    axes = ("plot", "art", "worldbuilding", "characters", "pacing")
    q_all: List[float] = []
    g_all: List[float] = []
    per_axis: Dict[str, Dict[str, Any]] = {}
    paired_titles = 0
    for ent in r_absa.values():
        if not isinstance(ent, dict):
            continue
        qm = ent.get("qwen")
        gm = ent.get("gemini")
        if isinstance(qm, dict) and isinstance(gm, dict):
            paired_titles += 1
    for ax in axes:
        qs: List[float] = []
        gs: List[float] = []
        for ent in r_absa.values():
            if not isinstance(ent, dict):
                continue
            qm = ent.get("qwen")
            gm = ent.get("gemini")
            if isinstance(qm, dict) and isinstance(gm, dict) and qm.get(ax) is not None and gm.get(ax) is not None:
                qs.append(float(qm[ax]))
                gs.append(float(gm[ax]))
        if len(qs) >= 10:
            mae = sum(abs(g - q) for q, g in zip(qs, gs, strict=True)) / len(qs)
            bias = sum(g - q for q, g in zip(qs, gs, strict=True)) / len(qs)
            per_axis[ax] = {"n": len(qs), "mae": round(mae, 3), "bias_gemini_minus_qwen": round(bias, 3)}
            q_all.extend(qs)
            g_all.extend(gs)
    if len(q_all) < 20:
        return None
    from scipy.stats import spearmanr

    rho = float(spearmanr(q_all, g_all).statistic)
    mae_all = sum(abs(g - q) for q, g in zip(q_all, g_all, strict=True)) / len(q_all)
    bias_all = sum(g - q for q, g in zip(q_all, g_all, strict=True)) / len(q_all)
    return {
        "n_paired_titles": paired_titles,
        "n_axis_pairs": len(q_all),
        "spearman_rho": round(rho, 4),
        "raw_mae": round(mae_all, 4),
        "bias_gemini_minus_qwen": round(bias_all, 4),
        "per_axis": per_axis,
    }


def _get_score(asp: Dict[str, Any], key: str) -> float | None:
    v = (asp or {}).get(key)
    if isinstance(v, dict):
        v = v.get("score")
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.exists(READING_ABSA_PATH):
        print(f"Missing {READING_ABSA_PATH}; run build_reading_absa_cache.py first.")
        return
    r_absa = json.load(open(READING_ABSA_PATH, encoding="utf-8"))
    r_mc_en: Dict[str, str] = json.load(open(READING_MC_EN_PATH, encoding="utf-8")) if os.path.exists(READING_MC_EN_PATH) else {}
    reading = json.load(open(READING_PATH, encoding="utf-8"))
    anime = json.load(open(ANIME_PATH, encoding="utf-8"))
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in anime}

    mal_rev_map: Dict[str, Any] = {}
    if os.path.exists(READING_MAL_REV_PATH):
        mal_rev_map = json.load(open(READING_MAL_REV_PATH, encoding="utf-8"))
    elif os.path.exists(READING_MAL_REV_PATH + ".gz"):
        with gzip.open(READING_MAL_REV_PATH + ".gz", "rt", encoding="utf-8") as gf:
            mal_rev_map = json.load(gf)
    # Prefer unbiased chronological sort=newest for capped (==20) titles when available
    if os.path.exists(READING_MAL_NEWEST_PATH + ".gz"):
        with gzip.open(READING_MAL_NEWEST_PATH + ".gz", "rt", encoding="utf-8") as gf:
            newest_map = json.load(gf)
        for rid_k, n_revs in newest_map.items():
            if isinstance(n_revs, list) and n_revs:
                mal_rev_map[str(rid_k)] = n_revs
    elif os.path.exists(READING_MAL_NEWEST_PATH):
        newest_map = json.load(open(READING_MAL_NEWEST_PATH, encoding="utf-8"))
        for rid_k, n_revs in newest_map.items():
            if isinstance(n_revs, list) and n_revs:
                mal_rev_map[str(rid_k)] = n_revs

    attached = 0
    rx_attached = 0
    dis_attached = 0
    aligned_count = 0
    _axes_r = ("plot", "art", "worldbuilding", "characters", "pacing")
    wt_shift = 0.0
    if os.path.exists(READING_WT_AUDIT_PATH):
        try:
            wt_doc = json.load(open(READING_WT_AUDIT_PATH, encoding="utf-8"))
            if wt_doc.get("recommendation") == "APPLY_SHIFT_ALIGNMENT" and wt_doc.get("within_title_shift_bgm_minus_mal_al") is not None:
                # Positive additive offset applied to raw Bangumi ZH scores to match MAL/AniList ABSA scale
                wt_shift = -float(wt_doc["within_title_shift_bgm_minus_mal_al"])
        except Exception:
            wt_shift = 0.0
    raw_bgm: Dict[str, Any] = {}
    if os.path.exists(READING_RAW_PATH):
        try:
            raw_bgm = (json.load(open(READING_RAW_PATH, encoding="utf-8")).get("bangumi")) or {}
        except Exception:
            raw_bgm = {}
    for it in reading:
        rid_s = str(it["id"])
        ent = r_absa.get(rid_s)
        if isinstance(ent, dict) and ent.get("aspects"):
            it["aspects"] = ent["aspects"]
            if ent.get("review_source") == "bangumi_comments" and wt_shift != 0.0:
                it["aspects_aligned"] = {
                    ax: (round(max(1.0, min(10.0, float(ent["aspects"][ax]) + wt_shift)), 2) if ent["aspects"].get(ax) is not None else None)
                    for ax in _axes_r
                }
                it["bangumi_shift_applied"] = round(wt_shift, 3)
                aligned_count += 1
            else:
                it.pop("aspects_aligned", None)
                it.pop("bangumi_shift_applied", None)
            it["absa_models"] = ent.get("models") or []
            qm = ent.get("qwen")
            gm = ent.get("gemini")
            q_has = isinstance(qm, dict) and any(qm.get(a) is not None for a in _axes_r)
            g_has = isinstance(gm, dict) and any(gm.get(a) is not None for a in _axes_r)
            it["absa_active_models"] = int(q_has) + int(g_has)
            if isinstance(qm, dict) and isinstance(gm, dict):
                diffs = [abs(float(gm[a]) - float(qm[a])) for a in _axes_r if qm.get(a) is not None and gm.get(a) is not None]
                if diffs:
                    it["absa_disagreement"] = round(sum(diffs) / len(diffs), 3)
                    dis_attached += 1
            if ent.get("why_loved"):
                it["why_loved"] = ent["why_loved"]
            if ent.get("why_loved_en"):
                it["why_loved_en"] = ent["why_loved_en"]
            if ent.get("main_complaint"):
                it["main_complaint"] = ent["main_complaint"]
            if ent.get("review_source"):
                it["absa_review_source"] = ent["review_source"]
            if r_mc_en.get(rid_s):
                it["main_complaint_en"] = r_mc_en[rid_s]
            attached += 1
        m_revs = mal_rev_map.get(rid_s)
        if isinstance(m_revs, list) and m_revs:
            rx_sum = _summarize_reactions(m_revs)
            if rx_sum:
                it["mal_reactions"] = rx_sum
                rx_attached += 1

    for path in (READING_PATH, READING_DATA_PATH):
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(reading, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)

    axis_pairs = [("plot", "plot"), ("characters", "characters"), ("pacing", "pacing"), ("art", "animation")]
    axis_stats: List[Dict[str, Any]] = []
    worst_losses: List[Dict[str, Any]] = []
    biggest_upgrades: List[Dict[str, Any]] = []
    paired_rows = []

    # Compute within-corpus z-scored scores across the entire reading & anime pools to isolate true adaptation loss
    import math as _math
    corpus_stats: Dict[str, Dict[str, tuple[float, float]]] = {"src": {}, "an": {}}
    for rk, ak in axis_pairs:
        sv = [v for it in reading if (v := _get_score(it.get("aspects") or {}, rk)) is not None]
        av = [v for an in anime if (v := _get_score(an.get("aspects") or {}, ak)) is not None]
        if len(sv) >= 5:
            sm = sum(sv) / len(sv)
            ss = _math.sqrt(sum((x - sm) ** 2 for x in sv) / len(sv)) or 1.0
            corpus_stats["src"][rk] = (sm, ss)
        if len(av) >= 5:
            am = sum(av) / len(av)
            as_ = _math.sqrt(sum((x - am) ** 2 for x in av) / len(av)) or 1.0
            corpus_stats["an"][ak] = (am, as_)

    for it in reading:
        adapt = it.get("anime_adaptation")
        if not isinstance(adapt, dict) or not it.get("aspects"):
            continue
        an = anime_by_mal.get(str(adapt.get("mal_id") or ""))
        if not an or not an.get("aspects"):
            continue
        deltas: Dict[str, float] = {}
        z_deltas: Dict[str, float] = {}
        for rk, ak in axis_pairs:
            rv_s = _get_score(it["aspects"], rk)
            av_s = _get_score(an["aspects"], ak)
            if rv_s is not None and av_s is not None:
                k = f"{ak}_vs_{rk}"
                deltas[k] = round(av_s - rv_s, 3)
                if rk in corpus_stats["src"] and ak in corpus_stats["an"]:
                    sm, ss = corpus_stats["src"][rk]
                    am, as_ = corpus_stats["an"][ak]
                    z_deltas[k] = round(((av_s - am) / as_) - ((rv_s - sm) / ss), 3)
        if deltas:
            paired_rows.append({"id": it["id"], "en": it["en"], "cat": it["reading_category"], "anime_mal_id": an["mal_id"], "deltas": deltas, "z_deltas": z_deltas})

    # Compute relative (mean-centered across all axes) delta to separate cross-corpus positivity shift from axis-level adaptation differences
    all_raw_deltas = [v for r in paired_rows for v in r["deltas"].values()]
    global_shift = sum(all_raw_deltas) / len(all_raw_deltas) if all_raw_deltas else 0.0
    for rk, ak in axis_pairs:
        k = f"{ak}_vs_{rk}"
        vals = [r["deltas"][k] for r in paired_rows if k in r["deltas"]]
        z_vals = [r["z_deltas"][k] for r in paired_rows if k in (r.get("z_deltas") or {})]
        if not vals:
            continue
        mean_raw = sum(vals) / len(vals)
        mean_z = (sum(z_vals) / len(z_vals)) if z_vals else None
        anime_wins = sum(1 for v in vals if v > 0.05)
        source_wins = sum(1 for v in vals if v < -0.05)
        z_anime_wins = sum(1 for v in z_vals if v > 0.1)
        z_source_wins = sum(1 for v in z_vals if v < -0.1)
        axis_stats.append({
            "pair": k,
            "source_axis": rk,
            "anime_axis": ak,
            "n_pairs": len(vals),
            "mean_anime_minus_source": round(mean_raw, 3),
            "relative_vs_corpus_shift": round(mean_raw - global_shift, 3),
            "mean_z_anime_minus_source": round(mean_z, 3) if mean_z is not None else None,
            "z_anime_wins": z_anime_wins,
            "z_source_wins": z_source_wins,
            "anime_wins": anime_wins,
            "source_wins": source_wins,
        })

    # Rank overall mean axis delta
    scored_rows = [
        {**r, "mean_delta": round(sum(r["deltas"].values()) / len(r["deltas"]), 3), "mean_z_delta": round(sum(r["z_deltas"].values()) / len(r["z_deltas"]), 3) if r.get("z_deltas") else None}
        for r in paired_rows
    ]
    worst_losses = sorted(scored_rows, key=lambda x: x["mean_delta"])[:6]
    biggest_upgrades = sorted(scored_rows, key=lambda x: -x["mean_delta"])[:6]

    # Non-destructive alignment audit: compare raw vs shift-aligned Bangumi ZH means
    align_audit: Dict[str, Any] | None = None
    if wt_shift != 0.0 and aligned_count > 0:
        from scipy.stats import spearmanr as _spr

        raw_all_means: List[float] = []
        aln_all_means: List[float] = []
        bgm_sc_y: List[float] = []
        ref_sc_y: List[float] = []
        raw_ref_x: List[float] = []
        aln_ref_x: List[float] = []
        for it in reading:
            src_asp = it.get("aspects") or {}
            aln_asp = it.get("aspects_aligned") or src_asp
            rv_l = [float(src_asp[a]) for a in _axes_r if src_asp.get(a) is not None]
            av_l = [float(aln_asp[a]) for a in _axes_r if aln_asp.get(a) is not None]
            if not rv_l or not av_l:
                continue
            rm, am = sum(rv_l) / len(rv_l), sum(av_l) / len(av_l)
            if it.get("ref_score") is not None:
                raw_ref_x.append(rm)
                aln_ref_x.append(am)
                ref_sc_y.append(float(it["ref_score"]))
            if it.get("absa_review_source") == "bangumi_comments":
                aid = str(it.get("anilist_id") or it["id"])
                bsc = (raw_bgm.get(aid) or raw_bgm.get(str(it["id"])) or {}).get("score")
                if bsc:
                    raw_all_means.append(rm)
                    aln_all_means.append(am)
                    bgm_sc_y.append(float(bsc))
        align_audit = {
            "shift_added_to_bangumi_zh": round(wt_shift, 3),
            "n_aligned_titles": aligned_count,
            "raw_spearman_vs_ref_all": round(float(_spr(raw_ref_x, ref_sc_y).statistic), 4) if len(raw_ref_x) >= 20 else None,
            "aligned_spearman_vs_ref_all": round(float(_spr(aln_ref_x, ref_sc_y).statistic), 4) if len(aln_ref_x) >= 20 else None,
            "bgm_subset_rho_vs_bgm_score": round(float(_spr(raw_all_means, bgm_sc_y).statistic), 4) if len(bgm_sc_y) >= 10 else None,
            "note": f"Raw blind aspects are preserved untouched; aspects_aligned applies the validated within-title shift (+{wt_shift:.3f}) strictly to Bangumi ZH entries.",
        }

    inter_model = _compute_inter_model(r_absa)
    report = {
        "reading_titles_with_absa": attached,
        "reading_titles_with_mal_reactions": rx_attached,
        "paired_source_vs_anime_absa": len(paired_rows),
        "global_cross_corpus_shift": round(global_shift, 3),
        "bangumi_alignment_audit": align_audit,
        "scale_note": "AniList manga/LN reviews and the Reading ABSA prompt carry a positive offset vs anime reviews (raw mean anime−source vs CQI Δ = −0.301). Use relative_vs_corpus_shift or mean_z_anime_minus_source (within-corpus z-scored) to isolate true axis-level adaptation differences.",
        "inter_model_agreement": inter_model,
        "axis_comparison": axis_stats,
        "biggest_source_wins": worst_losses,
        "biggest_anime_upgrades": biggest_upgrades,
    }
    with open(OUT_REPORT + ".tmp", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(OUT_REPORT + ".tmp", OUT_REPORT)
    print(f"[OK] Attached Reading ABSA to {attached} titles (MAE={dis_attached}, MAL reactions={rx_attached}); paired={len(paired_rows)} -> {OUT_REPORT}", flush=True)
    if inter_model:
        print(f"  Reading Qwen vs Gemini: n_titles={inter_model['n_paired_titles']}, rho={inter_model['spearman_rho']}, MAE={inter_model['raw_mae']}, bias={inter_model['bias_gemini_minus_qwen']:+.3f}", flush=True)
    for st in axis_stats:
        print(f"  {st['pair']:20s}: n={st['n_pairs']:3d} mean(anime-src)={st['mean_anime_minus_source']:+.3f} (src wins={st['source_wins']}, anime wins={st['anime_wins']})", flush=True)


if __name__ == "__main__":
    main()
