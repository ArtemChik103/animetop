"""
Generate v1.27.0 scientific & analytics datasets:
  1. public/data/eb_diff_explorer.json       (Flat rev_adj vs 2D EB-Shrink top movers + drivers)
  2. public/data/review_bombing_stress.json  (Student-t IRLS vs Mean vs Median under 0-25% attack)
  3. public/data/cohort_aging_report.json    (Rating aging curves 2010-2024 from real timelines)
  4. public/data/reading_adaptation_cohorts.json (Adaptation delta by format, era, category, genre)
"""

from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

from animetop.core.io_utils import load_json_or_gz  # noqa: E402
from animetop.core.student_bayes import estimate_weighted_student_t  # noqa: E402

CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
READING_PATH = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
REVIEWS_PATH = os.path.join(BASE_DIR, "data", "full_aggregated_reviews.json")
PUB_DIR = os.path.join(BASE_DIR, "public", "data")


def _write_json(name: str, payload: Any) -> None:
    out_p = os.path.join(PUB_DIR, name)
    tmp = out_p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, out_p)


def build_eb_diff_explorer(catalog: List[Dict[str, Any]], k: float = 3.0) -> None:
    rows: List[Dict[str, Any]] = []
    for it in catalog:
        cqi_cur = float(it.get("cqi_rank") if it.get("cqi_rank") is not None else (it.get("cqi") or 0.0))
        rev_cur = float(it.get("rev_adj") or 0.0)
        rev_raw = float(it["rev_adj_raw"]) if it.get("rev_adj_raw") is not None else rev_cur
        seq = it.get("sequel_info") or {}
        mem = max(1000.0, float(seq.get("members_root") or it.get("members") or 0.0))
        if it.get("rev_shrink_w") is not None:
            w_eb = float(it["rev_shrink_w"])
        else:
            base = max(0.0, min(1.0, (math.log10(mem) - 4.0) / 1.6))
            w_eb = math.pow(base, k)
        # Reconstruct pre-shrinkage v1.27 Flat score from live v1.28+ production score
        cqi_flat = max(1.0, min(10.0, cqi_cur - rev_cur + rev_raw))
        shift = cqi_cur - cqi_flat
        tl = it.get("rating_timeline") or []
        tl_cnt = sum(int(pt.get("count") or 0) for pt in tl if isinstance(pt, dict))
        n_raw = int(it.get("n_revs") or tl_cnt or 0)
        yr = int(it.get("year") or 0) if str(it.get("year") or "").isdigit() else 0
        rows.append({
            "mal_id": str(it.get("mal_id") or it.get("id")),
            "en": str(it.get("en") or ""),
            "ru": str(it.get("ru") or ""),
            "year": yr,
            "members_root": int(mem),
            "n_revs": n_raw,
            "conf": str(it.get("confidence_tier") or "medium"),
            "cqi_flat": round(cqi_flat, 4),
            "cqi_eb": round(cqi_cur, 4),
            "rev_adj": round(rev_raw, 4),
            "rev_adj_eb": round(rev_cur, 4),
            "w_eb": round(w_eb, 3),
            "shift": round(shift, 4),
            "reason": (
                "low_audience" if w_eb < 0.30
                else ("thin_reviews" if n_raw < 8
                      else ("fresh_release" if yr >= 2025 else "balanced"))
            ),
        })

    rank_flat = {r["mal_id"]: i + 1 for i, r in enumerate(sorted(rows, key=lambda x: -x["cqi_flat"]))}
    rank_eb = {r["mal_id"]: i + 1 for i, r in enumerate(sorted(rows, key=lambda x: -x["cqi_eb"]))}
    for r in rows:
        r["rank_flat"] = rank_flat[r["mal_id"]]
        r["rank_eb"] = rank_eb[r["mal_id"]]
        r["rank_delta"] = r["rank_flat"] - r["rank_eb"]

    promoted = sorted(rows, key=lambda x: -x["shift"])[:25]
    demoted = sorted(rows, key=lambda x: x["shift"])[:25]
    top100_changed = [
        r for r in rows
        if (r["rank_flat"] <= 100 or r["rank_eb"] <= 100) and abs(r["rank_delta"]) >= 1
    ]
    top100_changed.sort(key=lambda x: (-abs(x["rank_delta"]), -abs(x["shift"])))

    # Precompute live k sweep across East holdout & 5-Year Survival slices for interactive /lab/ slider
    k_sweep: List[Dict[str, Any]] = []
    tl_path = os.path.join(BASE_DIR, "data", "rating_timeline_cache.json")
    tl_cache = json.load(open(tl_path, encoding="utf-8")) if os.path.exists(tl_path) else {}
    from scipy.stats import spearmanr as _spr

    hold_rows = []
    surv_rows = []
    for it in catalog:
        c = it.get("cultural") or {}
        zs = c.get("z_scores") or {}
        ev = [float(zs[p]) for p in ("bangumi", "anidb", "filmarks") if zs.get(p) is not None]
        mem = max(1000.0, float((it.get("sequel_info") or {}).get("members_root") or it.get("members") or 0.0))
        r_raw = float(it["rev_adj_raw"]) if it.get("rev_adj_raw") is not None else float(it.get("rev_adj") or 0.0)
        b_mem = max(0.0, min(1.0, (math.log10(mem) - 4.0) / 1.6))
        if ev and c.get("mal") is not None and c.get("anilist") is not None:
            hold_rows.append((0.5 * float(c["mal"]) + 0.5 * float(c["anilist"]), sum(ev) / len(ev), r_raw, b_mem, len(ev), mem))
        mid = str(it.get("mal_id") or it.get("id") or "")
        s = tl_cache.get(mid) or []
        if len(s) >= 2 and (s[-1]["year"] - s[0]["year"]) >= 5 and sum(int(p.get("count") or 0) for p in s) >= 10:
            y0, y1 = int(s[0]["year"]), int(s[-1]["year"])
            ep = [p for p in s if int(p["year"]) <= y0 + 1]
            lp = [p for p in s if int(p["year"]) >= y1 - 1]
            ec, lc = sum(int(p["count"]) for p in ep), sum(int(p["count"]) for p in lp)
            if ec >= 2 and lc >= 2:
                lm = sum(float(p["mean"]) * int(p["count"]) for p in lp) / lc
                surv_rows.append((float(it.get("mal_score") or 0.0), lm, r_raw, b_mem, mem))

    if hold_rows and surv_rows:
        for kv in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
            hw = [r[0] for r in hold_rows]
            he = [r[1] for r in hold_rows]
            hwr = [r[0] + (1.0 if kv == 0.0 else math.pow(r[3], kv)) * r[2] for r in hold_rows]
            rho_all = float(_spr(hwr, he).statistic) - float(_spr(hw, he).statistic)
            sub_e3 = [(r[0], r[1], r[0] + (1.0 if kv == 0.0 else math.pow(r[3], kv)) * r[2]) for r in hold_rows if r[4] == 3]
            rho_e3 = float(_spr([x[2] for x in sub_e3], [x[1] for x in sub_e3]).statistic) - float(_spr([x[0] for x in sub_e3], [x[1] for x in sub_e3]).statistic)
            sub_lt = [(r[0], r[1], r[0] + (1.0 if kv == 0.0 else math.pow(r[3], kv)) * r[2]) for r in hold_rows if r[5] < 150_000]
            rho_lt = float(_spr([x[2] for x in sub_lt], [x[1] for x in sub_lt]).statistic) - float(_spr([x[0] for x in sub_lt], [x[1] for x in sub_lt]).statistic)
            s_ws = [1.0 if kv == 0.0 else math.pow(r[3], kv) for r in surv_rows]
            s_mr = [r[0] + w * r[2] for r, w in zip(surv_rows, s_ws, strict=True)]
            s_150 = [(w * r[2], r[1]) for r, w in zip(surv_rows, s_ws, strict=True) if r[4] >= 150_000]
            k_sweep.append({
                "k": kv,
                "east_delta_all": round(rho_all, 4),
                "east_delta_e3": round(rho_e3, 4),
                "east_delta_lt150k": round(rho_lt, 4),
                "surv_mal_plus_rev": round(float(_spr(s_mr, [r[1] for r in surv_rows]).statistic), 4),
                "surv_ge150k": round(float(_spr([x[0] for x in s_150], [x[1] for x in s_150]).statistic), 4) if len(s_150) >= 20 else None,
                "zero_clamped_pct": round(100.0 * sum(1 for w in s_ws if w < 0.01) / len(s_ws), 1),
            })

    _write_json("eb_diff_explorer.json", {
        "model": "eb_log_members",
        "eb_k": k,
        "total_titles": len(rows),
        "zero_clamped_count": sum(1 for r in rows if r["w_eb"] < 0.01),
        "mean_abs_shift": round(sum(abs(r["shift"]) for r in rows) / max(1, len(rows)), 4),
        "k_sweep": k_sweep,
        "promoted": promoted,
        "demoted": demoted,
        "top100_movers": top100_changed[:25],
    })
    print(f"[OK] eb_diff_explorer.json ({len(rows)} titles, eb_log_members k={k}, top100 movers={len(top100_changed)})")


def build_review_bombing_stress() -> None:
    """Measure real bias & RMSE of Mean vs Median vs Student-t IRLS (nu=4) under 0-25% attack injection."""
    real_cohorts: List[List[float]] = []
    raw = load_json_or_gz(REVIEWS_PATH)
    if isinstance(raw, list):
        for entry in raw:
            scs = [
                float(r.get("score") if r.get("score") is not None else r.get("rating"))
                for r in (entry.get("reviews") or [])
                if (r.get("score") is not None or r.get("rating") is not None)
            ]
            scs = [s for s in scs if 1.0 <= s <= 10.0]
            if len(scs) >= 20:
                real_cohorts.append(scs[:40])
            if len(real_cohorts) >= 80:
                break
    if not real_cohorts:
        return

    rng = random.Random(42)
    fracs = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]

    def _run_attack(attack_score: float) -> List[Dict[str, Any]]:
        curve: List[Dict[str, Any]] = []
        for frac in fracs:
            err_mean: List[float] = []
            err_med: List[float] = []
            err_st: List[float] = []
            for base in real_cohorts:
                base_mu, _, _, _ = estimate_weighted_student_t(base, nu=4.0)
                base_raw = sum(base) / len(base)
                base_med = statistics.median(base)
                n_atk = int(round(len(base) * frac))
                if n_atk > 0:
                    atk = base + [attack_score] * n_atk
                    rng.shuffle(atk)
                else:
                    atk = list(base)
                atk_mu, _, _, _ = estimate_weighted_student_t(atk, nu=4.0)
                err_mean.append(abs((sum(atk) / len(atk)) - base_raw))
                err_med.append(abs(statistics.median(atk) - base_med))
                err_st.append(abs(atk_mu - base_mu))
            curve.append({
                "attack_pct": int(round(frac * 100)),
                "mean_mae": round(sum(err_mean) / len(err_mean), 4),
                "median_mae": round(sum(err_med) / len(err_med), 4),
                "student_t_mae": round(sum(err_st) / len(err_st), 4),
                "mean_max": round(max(err_mean), 4),
                "student_t_max": round(max(err_st), 4),
            })
        return curve

    _write_json("review_bombing_stress.json", {
        "n_real_titles": len(real_cohorts),
        "method": "Real MAL review cohorts (20-40 reviews each) injected with adversarial 1.0 (bombing) or 10.0 (astroturf) scores",
        "nu": 4.0,
        "bombing_1_0": _run_attack(1.0),
        "astroturf_10_0": _run_attack(10.0),
    })
    print(f"[OK] review_bombing_stress.json (n={len(real_cohorts)} real cohorts)")


def build_cohort_aging(catalog: List[Dict[str, Any]]) -> None:
    cohorts = [
        ("2010–2014", 2010, 2014),
        ("2015–2019", 2015, 2019),
        ("2020–2022", 2020, 2022),
        ("2023–2024", 2023, 2024),
    ]
    cohort_rows: List[Dict[str, Any]] = []
    title_drifts: List[Dict[str, Any]] = []

    for label, y0, y1 in cohorts:
        # Collect mean(score(age) - score(age=0)) across titles with launch year review
        by_age: Dict[int, List[float]] = {a: [] for a in (0, 1, 2, 3, 4, 5)}
        cnt = 0
        for it in catalog:
            yr = int(it.get("year") or 0) if str(it.get("year") or "").isdigit() else 0
            if not (y0 <= yr <= y1):
                continue
            tl = [pt for pt in (it.get("rating_timeline") or []) if isinstance(pt, dict) and pt.get("year") and pt.get("mean") is not None]
            if len(tl) < 2:
                continue
            tl.sort(key=lambda p: int(p["year"]))
            p0 = next((p for p in tl if int(p["year"]) in (yr, yr + 1) and int(p.get("count") or 0) >= 2), tl[0])
            base_yr = int(p0["year"])
            base_m = float(p0["mean"])
            cnt += 1
            for pt in tl:
                age = int(pt["year"]) - base_yr
                if age < 0:
                    continue
                bucket = 5 if age >= 5 else age
                if int(pt.get("count") or 0) >= 2:
                    by_age[bucket].append(float(pt["mean"]) - base_m)
            last_pt = tl[-1]
            span = int(last_pt["year"]) - base_yr
            if span >= 3 and int(p0.get("count") or 0) >= 3 and int(last_pt.get("count") or 0) >= 3:
                title_drifts.append({
                    "mal_id": str(it.get("mal_id") or it.get("id")),
                    "en": str(it.get("en") or ""),
                    "ru": str(it.get("ru") or ""),
                    "year": yr,
                    "start_year": base_yr,
                    "end_year": int(last_pt["year"]),
                    "start_mean": round(base_m, 2),
                    "end_mean": round(float(last_pt["mean"]), 2),
                    "drift": round(float(last_pt["mean"]) - base_m, 2),
                    "cqi_rank": round(float(it.get("cqi_rank") or it.get("cqi") or 0.0), 2),
                })

        points = []
        for a in (0, 1, 2, 3, 4, 5):
            vals = by_age[a]
            if len(vals) >= 10:
                points.append({
                    "age": a,
                    "label": "5+" if a == 5 else f"+{a}y",
                    "mean_delta": round(sum(vals) / len(vals), 4),
                    "n": len(vals),
                })
        cohort_rows.append({"cohort": label, "n_titles": cnt, "points": points})

    aged_well = sorted(title_drifts, key=lambda x: -x["drift"])[:12]
    faded = sorted(title_drifts, key=lambda x: x["drift"])[:12]
    _write_json("cohort_aging_report.json", {
        "cohorts": cohort_rows,
        "aged_like_wine": aged_well,
        "post_hype_fade": faded,
    })
    print(f"[OK] cohort_aging_report.json (drifts n={len(title_drifts)})")


def build_reading_adaptation_cohorts(reading: List[Dict[str, Any]], catalog: List[Dict[str, Any]]) -> None:
    anime_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in catalog}
    pairs: List[Dict[str, Any]] = []
    for r in reading:
        ad = r.get("anime_adaptation")
        if not isinstance(ad, dict) or not ad.get("mal_id") or r.get("adaptation_delta") is None:
            continue
        an = anime_by_mal.get(str(ad["mal_id"])) or {}
        yr = int(r.get("year") or 0) if str(r.get("year") or "").isdigit() else 0
        ft = str(an.get("format_type") or "tv_series").lower()
        fmt_grp = "Movie / Special" if "movie" in ft else ("Long-Running" if "long" in ft else "TV / ONA")
        era_grp = "<2000" if (0 < yr < 2000) else ("2000–2009" if 2000 <= yr <= 2009 else ("2010–2019" if 2010 <= yr <= 2019 else "2020+"))
        pairs.append({
            "cat": str(r.get("reading_category") or "manga"),
            "era": era_grp,
            "fmt": fmt_grp,
            "genres": list(r.get("genres") or []),
            "delta": float(r["adaptation_delta"]),
        })

    def _agg(key_fn: Any) -> List[Dict[str, Any]]:
        buckets: Dict[str, List[float]] = {}
        for p in pairs:
            ks = key_fn(p)
            for k in (ks if isinstance(ks, list) else [ks]):
                if k:
                    buckets.setdefault(str(k), []).append(p["delta"])
        out = []
        for k, vals in buckets.items():
            if len(vals) < 6:
                continue
            wins = sum(1 for v in vals if v > 0)
            out.append({
                "label": k,
                "n": len(vals),
                "mean_delta": round(sum(vals) / len(vals), 3),
                "anime_win_pct": round(100.0 * wins / len(vals), 1),
            })
        return sorted(out, key=lambda x: -x["mean_delta"])

    _write_json("reading_adaptation_cohorts.json", {
        "total_pairs": len(pairs),
        "by_category": _agg(lambda p: p["cat"]),
        "by_era": _agg(lambda p: p["era"]),
        "by_format": _agg(lambda p: p["fmt"]),
        "by_genre": _agg(lambda p: p["genres"])[:12],
    })
    print(f"[OK] reading_adaptation_cohorts.json (pairs={len(pairs)})")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
    reading = json.load(open(READING_PATH, encoding="utf-8")) if os.path.exists(READING_PATH) else []
    build_eb_diff_explorer(catalog)
    build_review_bombing_stress()
    build_cohort_aging(catalog)
    build_reading_adaptation_cohorts(reading, catalog)


if __name__ == "__main__":
    main()
