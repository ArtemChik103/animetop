"""
Build v1.77.0 controlled scientific audits (100% local/git-history, zero formula mutation):
  - public/data/rev_adj_v2_shadow_age_gate.json
  - public/data/studio_length_controlled.json
  - public/data/adaptation_gap_controlled.json
  - public/data/obs_gain_natural_experiment.json
  - public/data/winter_2026_1yr_decay.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from audits.adaptation_gap import build_adaptation_gap_controlled  # noqa: E402
from audits.common import CATALOG_PATH, OUT_DIR, READING_PATH, dump_min  # noqa: E402
from audits.obs_natural_exp import build_obs_gain_natural_experiment  # noqa: E402
from audits.rev_v2_shadow import build_rev_adj_v2_shadow  # noqa: E402
from audits.studio_length import build_studio_length_controlled  # noqa: E402
from audits.year_2026_decay import build_year_2026_1yr_decay  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))

    r1 = build_rev_adj_v2_shadow(catalog)
    dump_min(OUT_DIR / "rev_adj_v2_shadow_age_gate.json", r1)
    print(f"[OK] rev_adj_v2_shadow_age_gate.json (rec={r1['recommended_v2_candidate']}):")
    for v in r1["variants"]:
        print(
            f"  {v['key']:20s} ov={v['slices']['overall']['delta_vs_v1']:+.4f} "
            f"3-5y={v['slices']['age_3_5y']['delta_vs_v1']:+.4f} "
            f"2020s={v['slices']['era_2020s']['delta_vs_v1']:+.4f} churn={v['top100_churn']}"
        )

    r2 = build_studio_length_controlled(catalog)
    dump_min(OUT_DIR / "studio_length_controlled.json", r2)
    print(
        f"[OK] studio_length_controlled.json (n={r2['n_titles']}, adj_r2={r2['model_fit']['full_adj_r2']}, "
        f"surv_studios={len(r2['studios_surviving_controls'])}): {r2['studios_surviving_controls'][:6]}"
    )

    r3 = build_adaptation_gap_controlled(catalog, reading)
    dump_min(OUT_DIR / "adaptation_gap_controlled.json", r3)
    print(
        f"[OK] adaptation_gap_controlled.json (n={r3['n_pairs']}): "
        f"raw={r3['raw_mean_gap']:+.4f} obs_eq={r3['obs_equalized_mean_gap']:+.4f} adj_r2={r3['model_fit']['adj_r2']}"
    )

    r4 = build_obs_gain_natural_experiment(catalog, baseline_tag="v1.64.0")
    dump_min(OUT_DIR / "obs_gain_natural_experiment.json", r4)
    print(
        f"[OK] obs_gain_natural_experiment.json (gained={r4['gained_obs_titles']}, "
        f"top100_overlap={r4['top100_overlap_pct']}%): "
        + ", ".join(f"{k}:{v['mean_d_cqi']:+.3f}(n={v['n']})" for k, v in r4["by_transition"].items())
    )

    r5 = build_year_2026_1yr_decay(catalog)
    dump_min(OUT_DIR / "winter_2026_1yr_decay.json", r5)
    print(
        f"[OK] winter_2026_1yr_decay.json (n={r5['n_2026_titles']}, delta={r5['mean_delta_cqi_minus_mal']:+.4f}, "
        f"ew={r5['mean_ew_gap']}, trends={r5['timeline_trends']})"
    )


if __name__ == "__main__":
    main()
