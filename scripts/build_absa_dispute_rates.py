"""Normalized Odds-Ratio dispute rate analysis across genres & decades for the 308 3M-arbitrated disputes."""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from typing import Any, Dict, List

from scipy.stats import fisher_exact

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
ARB_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_list.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "absa_dispute_rates.json")


def _odds_row(label: str, k_disp: int, n_tot: int, tot_disp: int, tot_n: int) -> Dict[str, Any]:
    a = k_disp
    b = max(0, n_tot - k_disp)
    c = max(0, tot_disp - k_disp)
    d = max(0, (tot_n - n_tot) - c)
    # Haldane-Anscombe 0.5 correction for CI stability when any cell is 0
    aa, bb, cc, dd = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    odds_ratio = (aa * dd) / (bb * cc)
    se = math.sqrt(1.0 / aa + 1.0 / bb + 1.0 / cc + 1.0 / dd)
    ci_lo = math.exp(math.log(odds_ratio) - 1.96 * se)
    ci_hi = math.exp(math.log(odds_ratio) + 1.96 * se)
    _, p_val = fisher_exact([[a, b], [c, d]])
    return {
        "bucket": label,
        "disputes": a,
        "total": n_tot,
        "rate_pct": round(100.0 * a / max(1, n_tot), 2),
        "odds_ratio": round(odds_ratio, 3),
        "ci95_low": round(ci_lo, 3),
        "ci95_high": round(ci_hi, 3),
        "p_value": round(float(p_val), 4),
    }


def main() -> None:
    cat: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    arb: List[Dict[str, Any]] = json.load(open(ARB_PATH, encoding="utf-8"))
    paired = [x for x in cat if x.get("absa_source") == "llm:ensemble(qwen+gemini_aligned)"]
    disp_ids = {str(r["id"]) for r in arb}
    tot_n = len(paired)
    tot_disp = sum(1 for x in paired if str(x.get("mal_id") or x.get("id")) in disp_ids)

    g_tot: Counter[str] = Counter()
    g_disp: Counter[str] = Counter()
    d_tot: Counter[str] = Counter()
    d_disp: Counter[str] = Counter()
    for x in paired:
        mid = str(x.get("mal_id") or x.get("id"))
        is_d = mid in disp_ids
        for g in x.get("genres") or []:
            g_tot[g] += 1
            if is_d:
                g_disp[g] += 1
        yr = x.get("year")
        if str(yr or "").isdigit():
            dec = f"{(int(yr) // 10) * 10}s"
            d_tot[dec] += 1
            if is_d:
                d_disp[dec] += 1

    by_genre = [
        _odds_row(g, g_disp[g], n, tot_disp, tot_n)
        for g, n in g_tot.items()
        if n >= 60
    ]
    by_genre.sort(key=lambda r: (-r["odds_ratio"], -r["disputes"]))

    by_decade = [
        _odds_row(dec, d_disp[dec], n, tot_disp, tot_n)
        for dec, n in sorted(d_tot.items())
        if n >= 30
    ]

    out = {
        "paired_titles": tot_n,
        "disputes_in_paired": tot_disp,
        "baseline_rate_pct": round(100.0 * tot_disp / max(1, tot_n), 2),
        "by_genre": by_genre,
        "by_decade": by_decade,
    }
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Dispute odds-ratio audit written ({tot_disp}/{tot_n} = {out['baseline_rate_pct']}%) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
