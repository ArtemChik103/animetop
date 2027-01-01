"""
Controlled scientific audits runner (modularized into scripts/audits/).
Generates:
  - public/data/east_west_absa_controlled.json
  - public/data/reading_status_controlled.json
  - public/data/mnar_sensitivity_bounds.json
  - public/data/rev_adj_oot_validation.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from audits.common import CATALOG_PATH, OUT_DIR, READING_PATH, dump_min  # noqa: E402
from audits.ew_absa import build_east_west_absa_controlled  # noqa: E402
from audits.mnar import build_mnar_sensitivity_bounds  # noqa: E402
from audits.reading_status import build_reading_status_controlled  # noqa: E402
from audits.rev_adj import build_rev_adj_oot_validation  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    reading = json.loads(READING_PATH.read_text(encoding="utf-8"))

    r1 = build_east_west_absa_controlled(catalog)
    dump_min(OUT_DIR / "east_west_absa_controlled.json", r1)
    print(f"[OK] east_west_absa_controlled.json (n={r1['n']}, verdict={r1['verdict']})")

    r2 = build_reading_status_controlled(reading)
    dump_min(OUT_DIR / "reading_status_controlled.json", r2)
    print(f"[OK] reading_status_controlled.json (n={r2['n_dated_fin_rel']}, cqi_full={r2['targets']['cqi_rank']['full']['releasing_coef']}, p={r2['targets']['cqi_rank']['full']['p_hc3']})")

    r3 = build_mnar_sensitivity_bounds(catalog)
    dump_min(OUT_DIR / "mnar_sensitivity_bounds.json", r3)
    print(f"[OK] mnar_sensitivity_bounds.json (bounds={[(b['mnar_shift_sd'], b['top100_churn'], b['spearman_rho_vs_base']) for b in r3['mnar_bounds']]})")

    r4 = build_rev_adj_oot_validation(catalog)
    dump_min(OUT_DIR / "rev_adj_oot_validation.json", r4)
    print(f"[OK] rev_adj_oot_validation.json (overall Δρ ON={r4['overall']['delta_rho_on_vs_off']} CI={r4['overall']['delta_rho_on_ci95']}, 2020s Δρ={r4['by_era'][-1]['delta_rho_on_vs_off']})")


if __name__ == "__main__":
    main()
