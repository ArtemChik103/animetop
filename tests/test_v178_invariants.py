"""Invariants for v1.78.0: platform composition, OLM LOFO, v2.0 RFC shadow diff, Chart 33, ext table sync & MAL XML E2E."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"


def test_v178_audits_rfc_and_chart33() -> None:
    pc = json.loads((PUB / "platform_composition_audit.json").read_text(encoding="utf-8"))
    assert pc["schema"] == "platform_composition_audit_v1"
    assert pc["n_titles"] >= 3800
    assert pc["platform_presence_hc3"]["has_bangumi"]["sig"] is True
    assert pc["model_fit"]["with_platform_adj_r2"] > pc["model_fit"]["no_platform_adj_r2"]

    ol = json.loads((PUB / "studio_olm_lofo_audit.json").read_text(encoding="utf-8"))
    assert ol["schema"] == "studio_olm_lofo_audit_v1"
    olm = next(s for s in ol["studios"] if s["studio"] == "OLM")
    assert olm["winsorized_2p5_97p5"]["sig"] is True
    assert all(x["still_sig"] for x in olm["lofo_top_franchises"][:3])

    sh = json.loads((PUB / "v2_shadow_catalog_diff.json").read_text(encoding="utf-8"))
    assert sh["schema"] == "v2_shadow_catalog_diff_v1"
    assert sh["formula_changed"] is False
    assert sh["variants"]["half_under_6"]["top100_churn"] <= 5
    assert sh["variants"]["half_under_6"]["spearman_vs_v1"] >= 0.99

    assert (ROOT / "docs" / "V2_SPEC_RFC.md").exists()
    assert (ROOT / "docs" / "release_v140" / "33_v178_platform_composition_and_olm_lofo.png").exists()


def test_v178_extension_tables_synced_and_api_mirrors() -> None:
    res = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "sync_ext_offline_tables.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr or res.stdout

    astro_only = (ROOT / "astro.config.mjs").read_text(encoding="utf-8")
    astro = astro_only + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    assert astro_only.count("\n") < 640
    for fn in (
        "platform_composition_audit.json",
        "studio_olm_lofo_audit.json",
        "v2_shadow_catalog_diff.json",
    ):
        assert fn in astro

    e2e = (ROOT / "tests" / "test_browser_e2e.py").read_text(encoding="utf-8")
    assert "set_input_files" in e2e and "mal-shelf-audit" in e2e
