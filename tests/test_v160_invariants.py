"""Invariants for v1.60.0: parallel collection build, hardened Reading Bangumi matcher,
API v1 v1.59 science endpoints, charts 17-18, and executed HF Parquet EDA notebook."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v160_charts_17_18_and_eda_notebook() -> None:
    for fn in ("17_lopo_ablation.png", "18_era_calibration_stability.png"):
        p = ROOT / "docs" / "release_v140" / fn
        assert p.exists() and p.stat().st_size > 15_000, f"Missing or tiny chart {fn}"

    nb_path = ROOT / "notebooks" / "animetop_honest_cqi_eda.ipynb"
    assert nb_path.exists()
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 4
    assert all(c.get("execution_count") is not None for c in code_cells), "All code cells must be executed"


def test_v160_api_v1_llms_and_parallel_builder() -> None:
    astro_cfg = (ROOT / "astro.config.mjs").read_text(encoding="utf-8") + "\n" + (ROOT / "scripts" / "api_v1_manifest.mjs").read_text(encoding="utf-8")
    for ep in ("lopo-ablation.json", "era-calibration-stability.json", "bootstrap-ci.json", "summer-2027-t0.json", "dataset-changelog.json"):
        assert ep in astro_cfg, f"Missing {ep} in astro.config.mjs API v1"

    llms_src = (ROOT / "src" / "pages" / "llms.txt.ts").read_text(encoding="utf-8")
    assert "lopo-ablation.json" in llms_src and "animetop_honest_cqi_eda.ipynb" in llms_src

    builder = (ROOT / "scripts" / "build_all_collections.py").read_text(encoding="utf-8")
    assert "ProcessPoolExecutor" in builder and 'pretty=False' in builder

    rd_fetch = (ROOT / "scripts" / "fetch_reading_catalog.py").read_text(encoding="utf-8")
    assert "SequenceMatcher" in rd_fetch and "0.90" in rd_fetch

    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    assert re.match(r"^1\.(6\d|[7-9]\d)\.\d+$", pkg["version"])
