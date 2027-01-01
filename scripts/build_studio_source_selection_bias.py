"""
Studio Source-Selection Bias Audit (`public/data/studio_source_selection_bias.json`).

Decomposes paired Reading -> Anime adaptation outcomes (n ~ 314-332 unique anime) into:
  1. Source selection: mean `source_cqi` picked by each studio vs global mean.
  2. Raw adaptation delta: mean `anime_cqi - source_cqi`.
  3. Selection-adjusted lift (OLS residual): `delta_cqi - (alpha + beta * source_cqi)`
     removing mechanical regression-to-the-mean when strong/weak sources get adapted.

Uses strictly observed data from `public/data/studio_adaptation_index.json` or
recomputes pairs directly from `reading_catalog.json` + `catalog_index.json`.
Seeded 2,000x bootstrap CIs. Zero synthetic scores.
"""

from __future__ import annotations

import datetime
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "studio_source_selection_bias.json"


def _boot_ci(vals: List[float], seed: int = 42, n_boot: int = 2000) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return round(vals[0], 4), round(vals[0], 4)
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return round(means[int(0.025 * (n_boot - 1))], 4), round(means[int(0.975 * (n_boot - 1))], 4)


def _load_pairs() -> List[Dict[str, Any]]:
    sai = json.loads((PUB / "studio_adaptation_index.json").read_text(encoding="utf-8"))
    if isinstance(sai.get("pairs"), list) and sai["pairs"]:
        return list(sai["pairs"])
    # Fallback: build deduplicated pairs directly from reading_catalog + catalog_index
    reading = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))
    catalog = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    anime_by_mal = {str(a.get("mal_id") or a.get("id")): a for a in catalog}
    best: Dict[str, Dict[str, Any]] = {}
    for r in reading:
        ad = r.get("anime_adaptation")
        if not isinstance(ad, dict):
            continue
        mid = str(ad.get("mal_id") or "")
        a = anime_by_mal.get(mid)
        if not a:
            continue
        rc = float(r.get("cqi_rank") if r.get("cqi_rank") is not None else (r.get("cqi") or 0.0))
        ac = float(a.get("cqi_rank") if a.get("cqi_rank") is not None else (a.get("cqi") or 0.0))
        if rc <= 0 or ac <= 0:
            continue
        st = str(a.get("studio") or "").strip()
        if st.lower() in ("unknown", "unknown studio", ""):
            st = ""
        if st.lower() == "bones":
            st = "Bones"
        seq = a.get("sequel_info") or {}
        fid = str((seq.get("franchise_id") if isinstance(seq, dict) else "") or mid).lower()
        cand = {
            "anime_mal_id": mid,
            "franchise_id": fid,
            "studio": st,
            "source_cqi": rc,
            "anime_cqi": ac,
            "delta_cqi": ac - rc,
            "_pop": int(r.get("popularity") or 0),
        }
        prev = best.get(mid)
        if prev is None or cand["_pop"] > prev["_pop"]:
            best[mid] = cand
    return list(best.values())


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pairs = _load_pairs()
    # Deduplicate (studio, franchise_id) keeping first representative for clean IP independence
    valid = [p for p in pairs if p.get("studio") and float(p.get("source_cqi") or 0) > 0 and float(p.get("anime_cqi") or 0) > 0]
    seen_sf: set[Tuple[str, str]] = set()
    dedup_pairs: List[Dict[str, Any]] = []
    for p in valid:
        key = (str(p["studio"]), str(p.get("franchise_id") or p.get("anime_mal_id")))
        if key in seen_sf:
            continue
        seen_sf.add(key)
        dedup_pairs.append(p)

    xs = np.array([float(p["source_cqi"]) for p in dedup_pairs], dtype=float)
    ys = np.array([float(p["delta_cqi"]) for p in dedup_pairs], dtype=float)
    mean_src = float(xs.mean())
    mean_del = float(ys.mean())
    # OLS: delta = alpha + beta * source_cqi
    slope, intercept = np.polyfit(xs, ys, 1)
    preds = intercept + slope * xs
    ss_res = float(((ys - preds) ** 2).sum())
    ss_tot = float(((ys - mean_del) ** 2).sum())
    r2 = 1.0 - ss_res / max(1e-9, ss_tot)
    rho = float(spearmanr(xs, ys).statistic)
    rho_sa = float(spearmanr(xs, xs + ys).statistic)

    # Quartiles of source_cqi
    qs = np.quantile(xs, [0.0, 0.25, 0.5, 0.75, 1.0])
    quartiles = []
    for qi in range(4):
        lo, hi = float(qs[qi]), float(qs[qi + 1])
        mask = (xs >= lo) & (xs <= hi if qi == 3 else xs < hi)
        sub_y = ys[mask].tolist()
        sub_x = xs[mask].tolist()
        ci = _boot_ci(sub_y, seed=42 + qi)
        quartiles.append({
            "quartile": f"Q{qi + 1}",
            "n": len(sub_y),
            "source_range": [round(lo, 3), round(hi, 3)],
            "mean_source_cqi": round(float(np.mean(sub_x)), 3),
            "mean_delta_cqi": round(float(np.mean(sub_y)), 4),
            "delta_ci95": list(ci),
        })

    # Per-studio decomposition (n >= 4 dedup IP pairs)
    by_st: Dict[str, List[Tuple[float, float, float]]] = defaultdict(list)
    for p, x_val, y_val, pred_val in zip(dedup_pairs, xs.tolist(), ys.tolist(), preds.tolist(), strict=True):
        by_st[str(p["studio"])].append((x_val, y_val, y_val - pred_val))

    studios = []
    for st, vals in by_st.items():
        if len(vals) < 4:
            continue
        s_src = [v[0] for v in vals]
        s_del = [v[1] for v in vals]
        s_res = [v[2] for v in vals]
        sel_ci = _boot_ci([v - mean_src for v in s_src], seed=100 + len(st))
        res_ci = _boot_ci(s_res, seed=200 + len(st))
        studios.append({
            "studio": st,
            "n_franchises": len(vals),
            "mean_source_cqi": round(float(np.mean(s_src)), 3),
            "selection_bias": round(float(np.mean(s_src) - mean_src), 4),
            "selection_ci95": list(sel_ci),
            "raw_delta_cqi": round(float(np.mean(s_del)), 4),
            "selection_adjusted_lift": round(float(np.mean(s_res)), 4),
            "adjusted_lift_ci95": list(res_ci),
            "mean_anime_cqi": round(float(np.mean([a + b for a, b in zip(s_src, s_del, strict=True)])), 3),
        })
    studios.sort(key=lambda r: -r["selection_adjusted_lift"])

    sel_vals = np.array([s["selection_bias"] for s in studios], dtype=float)
    raw_vals = np.array([s["raw_delta_cqi"] for s in studios], dtype=float)
    adj_vals = np.array([s["selection_adjusted_lift"] for s in studios], dtype=float)
    st_rho_raw = float(spearmanr(sel_vals, raw_vals).statistic) if len(studios) >= 4 else 0.0
    st_rho_adj = float(spearmanr(sel_vals, adj_vals).statistic) if len(studios) >= 4 else 0.0

    payload = {
        "schema": "studio_source_selection_bias_v1",
        "generated_at": datetime.date.today().isoformat(),
        "bootstrap_iters": 2000,
        "total_unique_pairs": len(valid),
        "franchise_dedup_pairs": len(dedup_pairs),
        "global_mean_source_cqi": round(mean_src, 3),
        "global_mean_delta_cqi": round(mean_del, 4),
        "ols_delta_on_source": {
            "intercept": round(float(intercept), 4),
            "slope": round(float(slope), 4),
            "r2": round(r2, 4),
            "spearman_source_vs_delta": round(rho, 4),
            "spearman_source_vs_anime": round(rho_sa, 4),
        },
        "source_quartiles": quartiles,
        "studio_count_n_ge_4": len(studios),
        "studio_rho_selection_vs_raw_delta": round(st_rho_raw, 4),
        "studio_rho_selection_vs_adjusted_lift": round(st_rho_adj, 4),
        "studios": studios,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: dedup_n={len(dedup_pairs)}, "
        f"OLS slope={slope:.4f} (R2={r2:.4f}, rho(src,delta)={rho:.4f}, rho(src,anime)={rho_sa:.4f}), "
        f"studios(n>=4)={len(studios)}, top={studios[0]['studio']} ({studios[0]['selection_adjusted_lift']:+.4f})"
    )


if __name__ == "__main__":
    main()
