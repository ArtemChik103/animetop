"""
Build v1.79.0 audits (100% local caches, zero scraping, zero AniDB, zero formula mutation):
  - public/data/bangumi_missingness_taxonomy.json
  - public/data/reading_platform_composition.json
  - public/data/rev_adj_newest_vs_suggested.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from audits.bangumi_taxonomy import build_bangumi_missingness_taxonomy  # noqa: E402
from audits.common import CATALOG_PATH, OUT_DIR, READING_PATH, dump_min  # noqa: E402
from audits.reading_platform_comp import build_reading_platform_composition  # noqa: E402
from audits.rev_newest_cause import build_rev_newest_vs_suggested  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))

    r1 = build_bangumi_missingness_taxonomy(catalog)
    dump_min(OUT_DIR / "bangumi_missingness_taxonomy.json", r1)
    print(
        f"[OK] bangumi_missingness_taxonomy.json: missing={r1['missing_bangumi_total']}, "
        f"structural={r1['structural_or_merged_count']} ({r1['structural_share_pct']}%), reasons={r1['by_reason']}"
    )

    r2 = build_reading_platform_composition(reading)
    dump_min(OUT_DIR / "reading_platform_composition.json", r2)
    pe = r2["platform_presence_hc3"]
    print(
        f"[OK] reading_platform_composition.json (n={r2['n_titles']}): "
        f"BGM={pe['has_bangumi']['coef']:+.4f} SH={pe['has_shikimori']['coef']:+.4f} "
        f"MDX={pe['has_mangadex']['coef']:+.4f} | adj_r2 {r2['model_fit']['no_platform_adj_r2']} -> {r2['model_fit']['with_platform_adj_r2']}"
    )

    r3 = build_rev_newest_vs_suggested(catalog)
    dump_min(OUT_DIR / "rev_adj_newest_vs_suggested.json", r3)
    print(f"[OK] rev_adj_newest_vs_suggested.json (matched={r3['matched_catalog_titles']}): worst={r3['worst_newest_gap_bucket']} ({r3['worst_newest_gap_value']:+.3f})")
    for b in r3["buckets"]:
        print(f"  {b['bucket']:19s} n={b['n_newest_vs_mal']:3d} n−mal={b['mean_newest_minus_mal']:+.3f} ≤5*={b['mean_low_review_pct_le5']}% h_n={b['n_paired_helpful']} n−h={b['mean_newest_minus_helpful']}")


if __name__ == "__main__":
    main()
