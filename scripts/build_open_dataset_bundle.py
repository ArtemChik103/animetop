"""
Prepare an Open Dataset release bundle (`dist_dataset/`) ready for 1-click upload
to Hugging Face Datasets or Zenodo (with Frictionless `datapackage.json` and SHA-256 checksums).
Never uploads externally and writes only to `dist_dataset/` (gitignored).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
PUB = BASE_DIR / "public" / "data"
PKG_JSON = BASE_DIR / "package.json"
OUT_DIR = BASE_DIR / "dist_dataset"

ARTIFACTS = [
    ("catalog.parquet", "Honest CQI Anime catalog (1960-2026) — Parquet (Snappy)"),
    ("catalog.csv", "Honest CQI Anime catalog (1960-2026) — UTF-8 CSV"),
    ("reading_catalog.json", "Honest CQI Reading Edition (Manga/LN/Manhwa/Manhua/Web Novel)"),
    ("decade_inflation_report.json", "Cross-platform score inflation by decade (1960-2026)"),
    ("studio_adaptation_index.json", "Paired Reading->Anime studio & director adaptation index"),
    ("rating_decay_report.json", "OOT-validated 2-year rating aging / hype decay model"),
    ("retro_2026_report.json", "2026 Year in Review aggregate report"),
    ("oot_ablation_report.json", "Out-of-time zero-leakage validation & bootstrap CIs"),
    ("absa_disagreement_report.json", "Blind Qwen vs Gemini 5D ABSA disagreement audit"),
    ("conformal_calibration_report.json", "Conformal prediction interval calibration"),
    ("adaptation_2027_predictions_t0.json", "SHA-256 frozen Winter/Spring 2027 adaptation forecast"),
    ("reading_bangumi_absa_audit.json", "Blind 2-model ABSA audit of Bangumi ZH Reading comments"),
    ("reading_bangumi_within_title_audit.json", "Stratified within-title shift calibration & Kruskal-Wallis format audit"),
    ("reading_bangumi_impact_report.json", "Paired before-vs-after impact of +271 Bangumi scores in Reading Edition"),
    ("retro_2026_final_snapshot.json", "SHA-256 frozen End-of-Year 2026 Final Snapshot"),
    ("reading_vs_anime_inflation_report.json", "Cross-era score trend contrast: Reading Edition vs Anime (1990s-2020s)"),
    ("studio_genre_specialization.json", "Empirical Bayes Studio x Genre specialization matrix (77 studios, 721 pairs)"),
    ("most_divisive_report.json", "Most divisive and culturally polarizing notable anime (1960-2026)"),
    ("length_format_report.json", "Episode length, format, and sequel bias audit across 3,835 anime (1960-2026)"),
    ("franchise_sequel_decay_report.json", "Within-franchise paired sequel decay audit (216 franchises, 560 sequels vs own S1 root)"),
    ("absa_impact_report.json", "Standardized Ridge + bootstrap 5D ABSA impact decomposition on E-W gap & MAL bias"),
    ("lopo_ablation_report.json", "Leave-one-platform-out ablation across Anime (5 platforms) and Reading Edition (4 platforms)"),
    ("era_calibration_stability_report.json", "Cross-era calibration stability audit (<2001, 2001-2009, 2010-2019, 2020-2026) with 95% CIs"),
    ("bootstrap_ci_report.json", "Consolidated seeded percentile bootstrap 95% CIs for headline Honest CQI claims"),
    ("summer_2027_predictions_t0.json", "SHA-256 frozen Summer 2027 pre-season t0 forecast"),
    ("dataset_changelog.json", "Structured dataset version delta metrics for Hugging Face & Zenodo releases"),
    ("rating_decay_oot_2022_2023.json", "Strict OOT extension of clean 2006-2019 Rating Decay Ridge weights on 2020-2023 cohorts"),
    ("reading_format_calibration_report.json", "Cross-format calibration & 2,000x bootstrap 95% CIs across 5 Reading Edition formats (JP/KR/CN)"),
    ("bangumi_jp_impact_report.json", "Paired before-vs-after impact of v1.63.0 mega-hit Bangumi JP/CN and Filmarks movie recovery"),
    ("anime_bangumi_dedup_report.json", "Deduplication audit of shared bangumi_id collisions in data/bangumi_cache.json (v1.64.0)"),
    ("v164_audit_impact_report.json", "Paired before-vs-after impact of v1.64.0 dedup + Bangumi/Filmarks/AniDB backfill"),
    ("v165_audit_impact_report.json", "Paired before-vs-after impact of v1.65.0 obs=4 Bangumi/Filmarks/AniDB backfill"),
    ("v166_audit_impact_report.json", "Paired before-vs-after impact of v1.66.0 AniDB obs=4 priority & Bangumi/Filmarks/pros_cons_en backfill"),
    ("year_2026_post_audit_diff.json", "Read-only Top-10 diff of audited year_2026 vs immutable retro_2026_final_snapshot.json"),
    ("v167_audit_impact_report.json", "Paired before-vs-after impact of v1.67.0 blind 2M ABSA gap recovery & 2020-2026 Filmarks pass"),
    ("missing_platform_bias_report.json", "2000x seeded bootstrap missing-platform observation bias audit (obs=2..5 & per-platform impact)"),
    ("v168_audit_impact_report.json", "Paired before-vs-after impact of v1.68.0 Filmarks tail, Reading refresh, 0M ABSA, and bias audit"),
    ("rev_sensitivity_and_classic_gaps.json", "Review-retention (rev_adj) ON vs OFF sensitivity & Top-50 pre-2000 classics missing East platforms"),
    ("v169_audit_impact_report.json", "Paired before-vs-after impact of v1.69.0 Filmarks 2000-2019 obs=4, Bangumi JP, and classic ABSA"),
    ("studio_source_selection_bias.json", "2000x bootstrap studio source-selection bias vs execution lift audit across deduplicated IP pairs"),
    ("v170_audit_impact_report.json", "Paired before-vs-after impact of v1.70.0 1M->2M ABSA closure, pre-2000 East obs=4, and source-selection audit"),
    ("genre_adaptation_matrix.json", "2000x bootstrap Reading->Anime adaptation delta matrix by anime genre and source medium"),
    ("v171_audit_impact_report.json", "Paired before-vs-after impact of v1.71.0 Bangumi mismatch repairs, blockbuster recovery, and 0M ABSA sweep"),
    ("east_west_decade_shift.json", "60-year East-West cultural Z-gap reversal audit (1960s-2020s) with standalone, sequel, obs=5, and genre controls"),
    ("v172_audit_impact_report.json", "Paired before-vs-after impact of v1.72.0 Bangumi blockbuster wave, 1M ABSA closure, and East-West decade shift audit"),
    ("east_west_absa_drivers.json", "Blind 5D ABSA Ridge drivers of the East-West cultural Z-gap across eras (1960s-2020s, 2000x bootstrap CIs)"),
    ("v173_audit_impact_report.json", "Paired before-vs-after impact of v1.73.0 Filmarks/Bangumi/ABSA backfills and East-West ABSA drivers audit"),
    ("reading_status_and_decade_shift.json", "Reading Edition East-West decade shift and completion status bias audit (FINISHED vs RELEASING vs CANCELLED, 2000x bootstrap)"),
    ("v174_audit_impact_report.json", "Paired before-vs-after impact of v1.74.0 Bangumi non-OVA wave, Ext v2.25.0, and Reading status/EW audit"),
    ("east_west_absa_controlled.json", "Controlled multivariate OLS audit of blind 5D ABSA drivers (HC3 SE, cluster bootstrap, Freedman-Lane permutation)"),
    ("reading_status_controlled.json", "Reading Edition Simpson paradox and right-censoring decomposition (RELEASING vs FINISHED & EW decade shift)"),
    ("mnar_sensitivity_bounds.json", "IPW propensity weighting and MNAR +/-0.50 SD sensitivity bounds for missing Bangumi, Filmarks, and AniDB scores"),
    ("rev_adj_oot_validation.json", "East-blind holdout evaluation of rev_adj ON/OFF/0.5x/era-centered across eras"),
    ("rev_adj_2020s_ablation.json", "Six-variant ablation of rev_adj policies in 2020s vs pre-2020 with paired bootstrap 95% CIs"),
    ("adaptation_2027_predictions_v3_shadow.json", "Shadow v3 empirical-Bayes genre adaptation forecast (frozen t0 untouched)"),
    ("platform_pilot_report.json", "Cross-ID Wikidata P4086->P5732 adoption, AOD 2026-27 audit, and candidate platform pilot decisions"),
    ("absa_ceiling_report.json", "Remaining real-data ceilings across Anime ABSA 0M, platform gaps, and Reading web_novel"),
    ("v175_audit_impact_report.json", "Paired before-vs-after impact of v1.75.0 Wikidata Bangumi backfill, controlled audits, and Story Essay"),
    ("franchise_sequel_controlled.json", "Controlled within-franchise sequel decay OLS with HC3 SE and franchise-cluster bootstrap (n=563, 216 IPs)"),
    ("remake_comparison_audit.json", "Paired Remake vs Original audit across 16 iconic anime pairs on MAL, Honest CQI, and East-West Z-gap"),
    ("rev_adj_age_curve.json", "East-blind rev_adj age-bucket evaluation (0-2y..26+y) pinpointing 3-5y sort=newest drift"),
    ("reading_web_novel_ceiling.json", "Reading Edition web_novel (n=84) and no_absa (n=147) local coverage ceiling report"),
    ("rev_adj_v2_shadow_age_gate.json", "v2.0 shadow ablation of age-gated rev_adj variants vs held-out z_east (v1.x frozen)"),
    ("studio_length_controlled.json", "Controlled studio premium and season-length OLS HC3 with franchise-cluster bootstrap"),
    ("adaptation_gap_controlled.json", "Controlled Anime-minus-Source adaptation gap decomposition across 330 matched pairs"),
    ("obs_gain_natural_experiment.json", "Quasi-experimental obs_count gain audit comparing v1.64.0 vs current catalog"),
    ("winter_2026_1yr_decay.json", "Read-only 2026 cohort 1-year recency and score decay audit"),
    ("platform_composition_audit.json", "Platform presence HC3 decomposition (Bangumi vs Filmarks vs AniDB) and era attenuation check"),
    ("studio_olm_lofo_audit.json", "Leave-one-franchise-out (LOFO) and winsorized robustness audit for OLM, TMS, Toei, bones"),
    ("v2_shadow_catalog_diff.json", "Full catalog v1.x vs v2.0-shadow diff (half_under_6, ramp_4_7, half_plus_plat)"),
    ("bangumi_missingness_taxonomy.json", "Taxonomy of all missing Bangumi scores (merged/structural vs OVA/special vs tail)"),
    ("reading_platform_composition.json", "Reading Edition platform-presence HC3 decomposition across 1,024 titles"),
    ("rev_adj_newest_vs_suggested.json", "Causal sort=newest vs helpful/suggested MAL review score audit by release age"),
    ("v180_audit_impact_report.json", "v1.80.0 pre-Winter-2027 powered newest-review check, verified Bangumi closure, and v1.x arc wrap-up"),
    ("bangumi_ceiling_v181.json", "Final Bangumi coverage ceiling audit across remaining anime and Reading Edition gaps"),
    ("v181_audit_impact_report.json", "v1.81.0 powered disjoint newest-vs-suggested audit (n=869), final Bangumi sweep, and v2-shadow UI/Ext v2.29.0"),
    ("review_sort_mechanics_v182.json", "Apples-to-apples live HTML MAL review-sort mechanics across 5 age buckets and cross-corpus Reading Edition"),
    ("reading_absa_ceiling_v182.json", "Honest local Reading Edition ABSA coverage ceiling audit (877/1,024)"),
    ("v182_audit_impact_report.json", "v1.82.0 review-sort mechanics, Reading ABSA ceiling, Story Ch.06, Promotion Gate Scorecard & Ext v2.30.0"),
    ("rev_adj_provenance_audit.json", "Era-by-era rev_adj source-provenance audit, triple-source comparison & Reading live HTML check"),
    ("rev_source_map.json", "Compact per-title MAL review-source map (S=legacy Jikan, B=both, N=live newest only)"),
    ("v183_audit_impact_report.json", "v1.83.0 source-provenance audit, Reading live HTML check, 2022-26 fetch, ReviewSortExplorer & Ext v2.31.0"),
]


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    pkg = json.loads(PKG_JSON.read_text(encoding="utf-8"))
    ver = str(pkg.get("version") or "1.45.0")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    resources: List[Dict[str, Any]] = []
    checksum_lines: List[str] = []

    for fname, desc in ARTIFACTS:
        src = PUB / fname
        if not src.exists():
            continue
        dst = OUT_DIR / fname
        shutil.copy2(src, dst)
        digest = _sha256(dst)
        resources.append({
            "name": fname.replace(".", "_"),
            "path": fname,
            "description": desc,
            "bytes": dst.stat().st_size,
            "sha256": digest,
        })
        checksum_lines.append(f"{digest}  {fname}")

    for extra_name, extra_src in (("CITATION.cff", BASE_DIR / "CITATION.cff"), (".zenodo.json", BASE_DIR / ".zenodo.json")):
        if extra_src.exists():
            dst = OUT_DIR / extra_name
            shutil.copy2(extra_src, dst)
            digest = _sha256(dst)
            checksum_lines.append(f"{digest}  {extra_name}")

    card_src = BASE_DIR / "docs" / "DATASET_CARD.md"
    if card_src.exists():
        hf_header = (
            "---\n"
            "license: cc-by-4.0\n"
            "language:\n  - en\n  - ru\n"
            "task_categories:\n  - tabular-regression\n  - feature-extraction\n"
            "tags:\n  - anime\n  - manga\n  - debiasing\n  - empirical-bayes\n  - llm-absa\n"
            "configs:\n"
            "  - config_name: anime_catalog\n"
            "    data_files:\n      - split: train\n        path: catalog.parquet\n"
            "  - config_name: reading_catalog\n"
            "    data_files:\n      - split: train\n        path: reading.parquet\n"
            "---\n\n"
        )
        readme_dst = OUT_DIR / "README.md"
        body = card_src.read_text(encoding="utf-8")
        readme_dst.write_text(body if body.startswith("---") else hf_header + body, encoding="utf-8")
        checksum_lines.append(f"{_sha256(readme_dst)}  README.md")

    # Include Reading Edition flat Parquet/CSV tables when available
    for r_flat in ("reading.parquet", "reading.csv"):
        src_rf = PUB / r_flat
        if src_rf.exists():
            dst_rf = OUT_DIR / r_flat
            shutil.copy2(src_rf, dst_rf)
            digest = _sha256(dst_rf)
            resources.append({
                "name": r_flat.replace(".", "_"),
                "path": r_flat,
                "description": f"Honest CQI Reading Edition flat table ({r_flat})",
                "bytes": dst_rf.stat().st_size,
                "sha256": digest,
            })
            checksum_lines.append(f"{digest}  {r_flat}")

    datapackage = {
        "name": "animetop-honest-cqi",
        "title": "AnimeTop — Honest CQI Cross-Platform Audit Dataset",
        "version": ver,
        "created": datetime.date.today().isoformat(),
        "homepage": "https://artemchik103.github.io/animetop/",
        "repository": "https://github.com/ArtemChik103/animetop",
        "license": [{"name": "CC-BY-4.0", "title": "Creative Commons Attribution 4.0"}],
        "resources": resources,
    }
    (OUT_DIR / "datapackage.json").write_text(json.dumps(datapackage, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    tot_mb = sum(p.stat().st_size for p in OUT_DIR.iterdir() if p.is_file()) / (1024 * 1024)
    print(f"[OK] Open dataset bundle ready at {OUT_DIR.relative_to(BASE_DIR)}/ ({len(resources)} resources, {tot_mb:.2f} MB)")


if __name__ == "__main__":
    main()
