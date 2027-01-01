"""
Build v1.78.0 pre-season RFC audits (100% local, zero mutation of frozen v1.x):
  - public/data/platform_composition_audit.json
  - public/data/studio_olm_lofo_audit.json
  - public/data/v2_shadow_catalog_diff.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from audits.common import CATALOG_PATH, OUT_DIR, dump_min  # noqa: E402
from audits.platform_composition import build_platform_composition_audit  # noqa: E402
from audits.studio_olm_lofo import build_studio_olm_lofo_audit  # noqa: E402
from audits.v2_shadow_diff import build_v2_shadow_catalog_diff  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    r1 = build_platform_composition_audit(catalog)
    dump_min(OUT_DIR / "platform_composition_audit.json", r1)
    pe = r1["platform_presence_hc3"]
    print(
        f"[OK] platform_composition_audit.json (n={r1['n_titles']}): "
        f"BGM={pe['has_bangumi']['coef']:+.4f} FM={pe['has_filmarks']['coef']:+.4f} "
        f"ADB={pe['has_anidb']['coef']:+.4f} | adj_r2 {r1['model_fit']['no_platform_adj_r2']} -> {r1['model_fit']['with_platform_adj_r2']}"
    )

    r2 = build_studio_olm_lofo_audit(catalog)
    dump_min(OUT_DIR / "studio_olm_lofo_audit.json", r2)
    print(f"[OK] studio_olm_lofo_audit.json: {r2['verdict']}")

    r3 = build_v2_shadow_catalog_diff(catalog)
    dump_min(OUT_DIR / "v2_shadow_catalog_diff.json", r3)
    for k, v in r3["variants"].items():
        print(
            f"[OK] v2_shadow[{k:15s}]: rho={v['spearman_vs_v1']:.5f} churn={v['top100_churn']} "
            f"dρ_ov={v['delta_rho_east_overall']:+.4f} dρ_35={v['delta_rho_east_3_5y']:+.4f}"
        )


if __name__ == "__main__":
    main()
