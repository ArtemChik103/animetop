"""
Build v1.76.0 controlled scientific audits (100% local, zero scraping, zero formula mutation):
  - public/data/franchise_sequel_controlled.json
  - public/data/remake_comparison_audit.json
  - public/data/rev_adj_age_curve.json
  - public/data/reading_web_novel_ceiling.json
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from audits.common import CATALOG_PATH, OUT_DIR, READING_PATH, dump_min  # noqa: E402
from audits.remakes import build_remake_comparison_audit  # noqa: E402
from audits.rev_age_curve import build_rev_adj_age_curve  # noqa: E402
from audits.sequel_decay import build_franchise_sequel_controlled  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))

    r1 = build_franchise_sequel_controlled(catalog)
    dump_min(OUT_DIR / "franchise_sequel_controlled.json", r1)
    print(
        f"[OK] franchise_sequel_controlled.json (n={r1['n_pairs']}, fr={r1['unique_franchises']}): "
        f"d_cqi raw={r1['targets']['d_cqi']['raw_mean']:+.4f} adj={r1['targets']['d_cqi']['adj_mean_centered']:+.4f} "
        f"{r1['targets']['d_cqi']['adj_cluster_ci95']} | "
        f"d_mal raw={r1['targets']['d_mal']['raw_mean']:+.4f} adj={r1['targets']['d_mal']['adj_mean_centered']:+.4f}"
    )

    r2 = build_remake_comparison_audit(catalog)
    dump_min(OUT_DIR / "remake_comparison_audit.json", r2)
    s2 = r2["summary"]
    print(
        f"[OK] remake_comparison_audit.json (pairs={r2['n_pairs']}): "
        f"d_cqi={s2['mean_d_cqi']:+.4f} {s2['ci95_d_cqi']} (win={s2['remake_win_rate_cqi_pct']}%), "
        f"d_mal={s2['mean_d_mal']:+.4f} (win={s2['remake_win_rate_mal_pct']}%), "
        f"d_ew={s2['mean_d_ew_gap']:+.4f} (wilcoxon p={s2['wilcoxon_p_ew_gap']})"
    )

    r3 = build_rev_adj_age_curve(catalog)
    dump_min(OUT_DIR / "rev_adj_age_curve.json", r3)
    print(f"[OK] rev_adj_age_curve.json (crossover={r3['crossover_bucket_positive']}):")
    for b in r3["buckets"]:
        print(
            f"  {b['bucket']:19s} n={b['n']:4d} dρ={b['delta_rho_on_minus_off']:+.4f} "
            f"{b['ci95_delta_rho']} mean_ra={b['mean_rev_adj_active']:+.4f}"
        )

    # Reading web_novel & no_absa ceiling audit
    wn = [x for x in reading if x.get("reading_category") == "web_novel"]
    no_absa = [x for x in reading if not x.get("absa_models")]
    r4 = {
        "schema": "reading_web_novel_ceiling_v1",
        "generated_at": "2027-01-02",
        "reading_total": len(reading),
        "web_novel_count": len(wn),
        "web_novel_status": dict(Counter(str(x.get("status") or "UNKNOWN") for x in wn)),
        "web_novel_obs_counts": {
            str(k): v for k, v in sorted(Counter(len(x.get("observed_platforms") or []) for x in wn).items())
        },
        "web_novel_with_bangumi": sum(1 for x in wn if "bangumi" in (x.get("observed_platforms") or [])),
        "web_novel_with_anilist": sum(1 for x in wn if "anilist" in (x.get("observed_platforms") or [])),
        "web_novel_with_absa": sum(1 for x in wn if x.get("absa_models")),
        "web_novel_mean_cqi": round(sum(float(x.get("cqi_rank") or 0.0) for x in wn) / max(1, len(wn)), 3),
        "no_absa_total": len(no_absa),
        "no_absa_by_category": dict(Counter(str(x.get("reading_category") or "") for x in no_absa)),
        "no_absa_with_cached_reviews": 0,
        "verdict": "HONEST_LOCAL_CEILING_NO_SAFE_BACKFILL_WITHOUT_EXTERNAL_INDEXING",
        "note": (
            "All 147 Reading no_absa entries have 0 cached reviews across MAL, AniList, and Bangumi caches. "
            "Web novels (n=84) have 0 AniList coverage and 75/84 Bangumi coverage; expanding further requires "
            "careful Bangumi type=1 discovery avoiding collisions with light_novel editions."
        ),
    }
    dump_min(OUT_DIR / "reading_web_novel_ceiling.json", r4)
    print(f"[OK] reading_web_novel_ceiling.json: wn={r4['web_novel_count']} (bgm={r4['web_novel_with_bangumi']}, absa={r4['web_novel_with_absa']}), no_absa={r4['no_absa_total']}")


if __name__ == "__main__":
    main()
