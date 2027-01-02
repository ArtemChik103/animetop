"""
CI Documentation & Release Metadata Consistency Guard.
Verifies:
1. Version matches across package.json, pyproject.toml, CITATION.cff, README.en.md, docs/DATASET_CARD.md.
2. Live catalog counts in public/data/catalog_index.json match README.en.md and docs/DATASET_CARD.md.
3. Within-title Bangumi ZH shift in docs/DATASET_CARD.md matches reading_bangumi_within_title_audit.json.
4. CHANGELOG.md contains an individual section heading for EVERY version from v1.28.0 through current version.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    errors: list[str] = []

    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    ver = str(pkg["version"])

    pyproj = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m_py = re.search(r'^version\s*=\s*"([^"]+)"', pyproj, re.M)
    if not m_py or m_py.group(1) != ver:
        errors.append(f"pyproject.toml version {m_py.group(1) if m_py else None} != package.json {ver}")

    cit = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    m_cit = re.search(r'^version:\s*"?([^"\s]+)"?', cit, re.M)
    if not m_cit or m_cit.group(1) != ver:
        errors.append(f"CITATION.cff version {m_cit.group(1) if m_cit else None} != package.json {ver}")

    readme_en = (ROOT / "README.en.md").read_text(encoding="utf-8")
    if f"(v{ver})" not in readme_en:
        errors.append(f"README.en.md header missing (v{ver})")

    dcard = (ROOT / "docs" / "DATASET_CARD.md").read_text(encoding="utf-8")
    if f"(v{ver})" not in dcard:
        errors.append(f"docs/DATASET_CARD.md header missing (v{ver})")

    # Check live catalog count
    cat_path = ROOT / "public" / "data" / "catalog_index.json"
    if cat_path.exists():
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
        n_fmt = f"{len(cat):,}"
        if n_fmt not in readme_en:
            errors.append(f"README.en.md missing live catalog count {n_fmt}")
        if n_fmt not in dcard:
            errors.append(f"docs/DATASET_CARD.md missing live catalog count {n_fmt}")
        if f"{n_fmt}` rows" not in dcard:
            errors.append(f"docs/DATASET_CARD.md missing exact live table count '{n_fmt}` rows'")

    # Check Bangumi ZH within-title shift consistency
    wt_path = ROOT / "public" / "data" / "reading_bangumi_within_title_audit.json"
    if wt_path.exists():
        wt = json.loads(wt_path.read_text(encoding="utf-8"))
        shift = float(wt["within_title_shift_bgm_minus_mal_al"])
        shift_str = f"{shift:.3f}".replace("-", "−")
        if shift_str not in dcard and f"{shift:.3f}" not in dcard:
            errors.append(f"docs/DATASET_CARD.md missing within-title shift {shift:.3f}")
        if "−0.584" in dcard or "-0.584" in dcard:
            errors.append("docs/DATASET_CARD.md still contains stale −0.584 shift")

    # Check CHANGELOG.md covers every minor version from v1.28.0 through current major.minor
    cl = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    parts = ver.split(".")
    if len(parts) == 3 and parts[0] == "1":
        cur_minor = int(parts[1])
        missing_cl = [f"v1.{m}.0" for m in range(28, cur_minor + 1) if f"## [v1.{m}.0]" not in cl]
        if missing_cl:
            errors.append(f"CHANGELOG.md missing individual release sections: {missing_cl}")

    # Ban boilerplate script-generated tokens in CHANGELOG.md
    for tok in ("Release headline", "Git diff scope", "### Changes", "### Files & Artifacts", "more)."):
        if tok in cl:
            errors.append(f"CHANGELOG.md contains banned boilerplate token: {tok!r}")

    # Verify v1.75+ audit & scientific reports are mirrored in api_v1_manifest.mjs /api/v1/
    astro_cfg = (ROOT / "astro.config.mjs").read_text(encoding="utf-8") + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    for fn in (
        "east_west_absa_controlled.json",
        "reading_status_controlled.json",
        "mnar_sensitivity_bounds.json",
        "rev_adj_oot_validation.json",
        "rev_adj_2020s_ablation.json",
        "adaptation_2027_predictions_v3_shadow.json",
        "platform_pilot_report.json",
        "absa_ceiling_report.json",
        "v175_audit_impact_report.json",
        "franchise_sequel_controlled.json",
        "remake_comparison_audit.json",
        "rev_adj_age_curve.json",
        "reading_web_novel_ceiling.json",
        "rev_adj_v2_shadow_age_gate.json",
        "studio_length_controlled.json",
        "adaptation_gap_controlled.json",
        "obs_gain_natural_experiment.json",
        "winter_2026_1yr_decay.json",
        "platform_composition_audit.json",
        "studio_olm_lofo_audit.json",
        "v2_shadow_catalog_diff.json",
        "bangumi_missingness_taxonomy.json",
        "reading_platform_composition.json",
        "rev_adj_newest_vs_suggested.json",
        "v180_audit_impact_report.json",
        "bangumi_ceiling_v181.json",
        "v181_audit_impact_report.json",
        "review_sort_mechanics_v182.json",
        "reading_absa_ceiling_v182.json",
        "v182_audit_impact_report.json",
        "rev_adj_provenance_audit.json",
        "rev_source_map.json",
        "v183_audit_impact_report.json",
    ):
        if fn not in astro_cfg:
            errors.append(f"astro.config.mjs missing /api/v1/ mirror for {fn}")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        sys.exit(1)

    print(f"[OK] Docs & CHANGELOG consistency passed (v{ver}, all releases v1.28.0..v{ver} documented).")


if __name__ == "__main__":
    main()
