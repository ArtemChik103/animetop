"""Invariants for v1.77.0: shadow rev_adj age gate, studio/length controls, adaptation gap, obs_gain exp, 2026 decay, Chart 32, Ext v2.27.0 & refactors."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v177_scientific_audits_and_chart32() -> None:
    sh = json.loads((PUB / "rev_adj_v2_shadow_age_gate.json").read_text(encoding="utf-8"))
    assert sh["schema"] == "rev_adj_v2_shadow_age_gate_v1"
    assert sh["formula_changed"] is False
    assert len(sh["variants"]) >= 6
    assert any(v["key"] == sh["recommended_v2_candidate"] for v in sh["variants"])

    sl = json.loads((PUB / "studio_length_controlled.json").read_text(encoding="utf-8"))
    assert sl["schema"] == "studio_length_controlled_v1"
    assert sl["n_titles"] >= 3800
    assert len(sl["studios"]) >= 12
    assert len(sl["season_lengths"]) == 5

    ad = json.loads((PUB / "adaptation_gap_controlled.json").read_text(encoding="utf-8"))
    assert ad["schema"] == "adaptation_gap_controlled_v1"
    assert ad["n_pairs"] >= 300

    ob = json.loads((PUB / "obs_gain_natural_experiment.json").read_text(encoding="utf-8"))
    assert ob["schema"] == "obs_gain_natural_experiment_v1"
    assert ob["gained_obs_titles"] >= 400
    assert ob["top100_overlap_pct"] >= 90.0

    y26 = json.loads((PUB / "winter_2026_1yr_decay.json").read_text(encoding="utf-8"))
    assert y26["schema"] == "winter_2026_1yr_decay_v1"
    assert y26["n_2026_titles"] >= 100

    assert (ROOT / "docs" / "release_v140" / "32_v177_shadow_studio_adapt_and_obs_exp.png").exists()
    assert (ROOT / "docs" / "WINTER_2027_RUNBOOK.md").exists()


def test_v177_api_mirrors_extension_and_refactors() -> None:
    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert astro_only.count("\n") < 640
    for fn in (
        "rev_adj_v2_shadow_age_gate.json",
        "studio_length_controlled.json",
        "adaptation_gap_controlled.json",
        "obs_gain_natural_experiment.json",
        "winter_2026_1yr_decay.json",
    ):
        assert fn in astro

    mf = json.loads((ROOT / "extension" / "manifest.json").read_text(encoding="utf-8"))
    ver_parts = tuple(int(x) for x in mf["version"].split("."))
    assert ver_parts >= (2, 27, 0)
    content = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
    assert "REMAKE_INDEX" in content and "DEC_MEANS" in content
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML"):
        assert bad not in content
    us = (ROOT / "extension" / "animetop-honest-cqi.user.js").read_text(encoding="utf-8")
    assert f"@version      {mf['version']}" in us

    for p in ("src/utils/shelfAuditCard.js", "src/utils/malXmlExport.js", "src/utils/clientActionHelpers.js"):
        assert (ROOT / p).exists()

    a11y = (ROOT / "scripts" / "audit_a11y.py").read_text(encoding="utf-8")
    assert '"/story/"' in a11y and '"/anime/820/"' in a11y

    e2e = (ROOT / "tests" / "test_browser_e2e.py").read_text(encoding="utf-8")
    assert "request_queue_size = 64" in e2e
